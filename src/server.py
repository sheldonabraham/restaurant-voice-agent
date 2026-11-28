"""Voice web page for Bella's phone assistant.

  caller speaks -> Groq Whisper (speech to text) -> agent + tools -> Groq Orpheus (text to speech)

Run:  python -m uvicorn src.server:app --port 8000      then open http://localhost:8000
Every turn's timings are logged to results/live_calls.jsonl, which gives real latency numbers.
"""
import base64
import json
import os
import threading
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from src import settings as S
from src import tools as T
from src.agent import Agent

STT_MODEL = os.environ.get("BELLAS_STT", "whisper-large-v3-turbo")
TTS_MODEL = os.environ.get("BELLAS_TTS", "canopylabs/orpheus-v1-english")
TTS_VOICE = os.environ.get("BELLAS_VOICE", "troy")         # male English voice on Groq
GREETING = "Buonasera, thank you for calling Bella's. This is Marco, how can I help you today?"

app = FastAPI(title="Bella's voice agent")
_client = None
_sessions: dict[str, Agent] = {}
_lock = threading.Lock()
STATIC = S.ROOT / "static"


def client():
    global _client
    if _client is None:
        import groq
        _client = groq.Groq()
    return _client


def speak(text: str) -> str | None:
    """Text to speech. Returns base64 WAV, or None so the page falls back to the browser's voice."""
    try:
        audio = client().audio.speech.create(model=TTS_MODEL, voice=TTS_VOICE, input=text[:1000],
                                             response_format="wav")
        return base64.b64encode(audio.read()).decode()
    except Exception as exc:
        print(f"[tts failed: {type(exc).__name__}: {str(exc)[:200]}]")
        return None


def log(record: dict):
    S.RESULTS_DIR.mkdir(exist_ok=True)
    with open(S.RESULTS_DIR / "live_calls.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def _turn(session_id: str, text: str, stt_s: float = 0.0, tts: bool = True) -> dict:
    agent = _sessions.get(session_id)
    if agent is None:
        raise HTTPException(404, "Unknown session; start a new call.")
    before = len(agent.trace)
    t0 = time.perf_counter()
    with _lock:                         # one agent turn at a time keeps the free-tier rate safe
        reply = agent.reply(text)
    agent_s = time.perf_counter() - t0
    t1 = time.perf_counter()
    audio = speak(reply) if tts else None     # tts=False: the browser speaks (e.g. Italian voice)
    tts_s = time.perf_counter() - t1
    tools = [{"tool": t["tool"], "args": t["args"], "ok": t["result"].get("ok", True)} for t in agent.trace[before:]]
    timings = {"speech_to_text_s": round(stt_s, 2), "agent_s": round(agent_s, 2), "text_to_speech_s": round(tts_s, 2),
               "total_s": round(stt_s + agent_s + tts_s, 2)}
    log({"session": session_id, "turn": agent.turn, "caller": text, "reply": reply, "tools": tools,
         "handed_off": agent.handed_off, **timings})
    return {"transcript": text, "reply": reply, "audio_wav_b64": audio, "tools": tools,
            "handed_off": agent.handed_off, "timings": timings}


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.post("/api/start")
def start(tts: bool = True):
    sid = uuid.uuid4().hex[:12]
    _sessions[sid] = Agent(T.connect(threaded=True), client=client())
    return {"session_id": sid, "reply": GREETING, "audio_wav_b64": speak(GREETING) if tts else None}


@app.post("/api/talk")
async def talk(session_id: str = Form(...), audio: UploadFile = File(...), tts: bool = Form(True)):
    data = await audio.read()
    if len(data) < 1000:
        raise HTTPException(400, "Recording too short.")
    t0 = time.perf_counter()
    try:
        tr = client().audio.transcriptions.create(file=(audio.filename or "speech.webm", data),
                                                  model=STT_MODEL, language="en", temperature=0)
    except Exception as exc:
        raise HTTPException(502, f"Speech recognition failed: {type(exc).__name__}")
    text = (tr.text or "").strip()
    if not text:
        sorry = "Sorry, I didn't catch that. Could you say it again?"
        return {"transcript": "", "reply": sorry, "audio_wav_b64": speak(sorry) if tts else None, "tools": [],
                "handed_off": False, "timings": {}}
    return _turn(session_id, text, time.perf_counter() - t0, tts)


class TextIn(BaseModel):
    session_id: str
    text: str
    tts: bool = True


@app.post("/api/text")
def text_turn(body: TextIn):
    return _turn(body.session_id, body.text.strip(), tts=body.tts)
