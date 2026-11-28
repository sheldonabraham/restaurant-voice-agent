"""Tests the voice server's endpoints with a fake Groq client. Run: python tests/test_server.py"""
import io, json, os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace as NS
tmp = tempfile.mkdtemp()
os.environ["BELLAS_DB"] = str(Path(tmp) / "server.db")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient  # noqa: E402
from src import server  # noqa: E402
from src import settings as S  # noqa: E402

S.RESULTS_DIR = Path(tmp) / "results"


class Fake:
    def __init__(self):
        self.chat = NS(completions=NS(create=self.chat_create))
        self.audio = NS(transcriptions=NS(create=lambda **kw: NS(text="What time do you open?")),
                        speech=NS(create=lambda **kw: io.BytesIO(b"RIFFfakewav")))
        self.step = 0

    def chat_create(self, **kw):
        self.step += 1
        if self.step == 1:
            c = NS(id="c1", type="function", function=NS(name="restaurant_info", arguments="{}"))
            return NS(choices=[NS(message=NS(content="", tool_calls=[c]))])
        return NS(choices=[NS(message=NS(content="We're open from 3pm to 9pm, Tuesday to Sunday.", tool_calls=None))])


server._client = Fake()
c = TestClient(server.app)
assert c.get("/").status_code == 200
s = c.post("/api/start").json()
assert s["session_id"] and s["audio_wav_b64"]
r = c.post("/api/talk", data={"session_id": s["session_id"]},
           files={"audio": ("speech.webm", b"x" * 5000, "audio/webm")}).json()
assert r["transcript"] == "What time do you open?" and "3pm" in r["reply"], r
assert r["tools"][0]["tool"] == "restaurant_info" and r["timings"]["total_s"] >= 0
assert c.post("/api/talk", data={"session_id": s["session_id"]},
              files={"audio": ("a.webm", b"x" * 10, "audio/webm")}).status_code == 400
assert c.post("/api/text", json={"session_id": "nope", "text": "hi"}).status_code == 404
log = [json.loads(l) for l in open(S.RESULTS_DIR / "live_calls.jsonl")]
assert log[0]["tools"][0]["tool"] == "restaurant_info"
print("SERVER TEST PASSED: page, start, voice turn, errors, latency log")
