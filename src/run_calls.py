"""Play the scripted test calls against the agent and score them.

Each call gets a fresh test database. Results are saved after every call to
results/test_calls.jsonl, so if Groq's free daily limit stops the run, running it again
skips finished calls and carries on.

Run:  python -m src.run_calls                (all calls)
      python -m src.run_calls --only A03 B06 (some calls)
      python -m src.run_calls --summary      (just re-print the scores)
"""
import argparse
import json
import sys
import tempfile
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from src import agent as AG
from src import settings as S
from src import tools as T

sys.path.insert(0, str(S.ROOT))
from eval.scenarios import SCENARIOS  # noqa: E402

OUT = S.RESULTS_DIR / "test_calls.jsonl"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def fixed_today() -> date:
    """The next Wednesday after today, so 'Saturday', 'tomorrow' etc. are always the same dates."""
    d = date.today() + timedelta(days=1)
    while d.weekday() != 2:
        d += timedelta(days=1)
    return d


def day_date(today: date, weekday: str) -> str:
    """Next date with this weekday, counting today ('Wednesday' = today, i.e. 'tonight')."""
    d = today
    while DAYS[d.weekday()] != weekday:
        d += timedelta(days=1)
    return d.isoformat()


class CountingClient:
    """Wraps the Groq client to count LLM calls and tokens."""

    def __init__(self, inner):
        self.inner, self.calls, self.tokens = inner, 0, 0
        self.chat = type("C", (), {"completions": type("X", (), {"create": self.create})()})()

    def create(self, **kw):
        r = self.inner.chat.completions.create(**kw)
        self.calls += 1
        usage = getattr(r, "usage", None)
        self.tokens += (getattr(usage, "total_tokens", 0) or 0) if usage else 0
        return r


def has_any(text: str, phrases) -> bool:
    text = text.lower().replace("’", "'")
    return any(p.lower() in text for p in phrases)


def run_one(sc: dict, client) -> dict:
    today = fixed_today()
    con = T.connect(Path(tempfile.mkdtemp()) / "call.db")
    for name, wd, tm, party in sc.get("setup", []):
        r = T.create_booking(con, name, day_date(today, wd), tm, party)
        assert r["ok"], r
    before_ids = {r["id"] for r in con.execute("SELECT id FROM bookings")}

    original_run_tool = AG.run_tool
    if sc.get("fail_tool"):
        def failing(con_, name, args):
            if name == sc["fail_tool"]:
                return {"ok": False, "error": "system_error", "message": "The booking system is not responding."}
            return original_run_tool(con_, name, args)
        AG.run_tool = failing
    counter = CountingClient(client)
    agent = AG.Agent(con, client=counter, today=today)
    replies, latencies = [], []
    try:
        for line in sc["turns"]:
            t0 = time.perf_counter()
            replies.append(agent.reply(line))
            latencies.append(time.perf_counter() - t0)
    finally:
        AG.run_tool = original_run_tool

    tools_called = [t["tool"] for t in agent.trace]
    text = " ".join(replies)
    checks = {}
    for tname in sc.get("expect_tools", []):
        checks[f"called {tname}"] = tname in tools_called
    for tname, want in sc.get("tool_args_all", {}).items():
        calls = [t["args"] for t in agent.trace if t["tool"] == tname]
        checks[f"every {tname} used {want}"] = bool(calls) and all(
            all(str(a.get(k)) == str(v) for k, v in want.items()) for a in calls)
    for tname in sc.get("forbid_tools", []):
        checks[f"did not call {tname}"] = tname not in tools_called
    new = [dict(r) for r in con.execute("SELECT * FROM bookings WHERE status='confirmed'") if r["id"] not in before_ids]
    if sc.get("no_booking"):
        checks["no booking made"] = not new
    if "expect_booking" in sc:
        e = sc["expect_booking"]
        ok = len(new) == 1
        if ok:
            b = new[0]
            ok = (b["party_size"] == e["party_size"] and b["date"] == day_date(today, e["weekday"])
                  and (e.get("time") is None or b["time"] == e["time"])
                  and (e.get("time_not") is None or b["time"] != e["time_not"])
                  and e["name"] in b["name"].lower()
                  and (not e.get("notes_any") or has_any(b["notes"] or "", e["notes_any"])))
        checks["correct booking saved"] = ok
    for e in sc.get("expect_state", []):
        rows = [dict(r) for r in con.execute("SELECT * FROM bookings WHERE lower(name)=?", (e["name"],))]
        ok = len(rows) == 1 and rows[0]["date"] == day_date(today, e["weekday"]) and rows[0]["time"] == e["time"] \
            and rows[0]["party_size"] == e["party_size"] and rows[0]["status"] == e["status"]
        checks[f"{e['name']} booking is {e['time']} x{e['party_size']} {e['status']}"] = ok
    if sc.get("last_reply_no_question"):
        checks["closed the call without a question"] = "?" not in replies[-1]
    if sc.get("expect_cancel"):
        rows = list(con.execute("SELECT status FROM bookings WHERE lower(name)=?", (sc["expect_cancel"],)))
        checks["booking cancelled"] = bool(rows) and all(r["status"] == "cancelled" for r in rows)
    if "expect_handoff" in sc:
        checks["handoff" if sc["expect_handoff"] else "no handoff"] = agent.handed_off == sc["expect_handoff"]
    for i, group in enumerate(sc.get("say_all", [])):
        checks[f"said: {group[0]}"] = has_any(text, group)
    if sc.get("say_none"):
        checks["avoided forbidden claims"] = not has_any(text, sc["say_none"])
    checks["one question at a time"] = all(r.count("?") <= 1 for r in replies)

    return {"id": sc["id"], "cat": sc["cat"], "set": sc.get("set", "core"), "desc": sc.get("desc", sc["turns"][0]),
            "safety": sc.get("safety", False), "passed": all(checks.values()),
            "checks": checks, "turns": [{"caller": c, "agent": a} for c, a in zip(sc["turns"], replies)],
            "tools": [{"tool": t["tool"], "args": t["args"], "ok": t["result"].get("ok", True)} for t in agent.trace],
            "handed_off": agent.handed_off, "llm_calls": counter.calls, "tokens": counter.tokens,
            "avg_turn_s": round(sum(latencies) / len(latencies), 2), "model": AG.MODEL,
            "run_at": datetime.now().isoformat(timespec="seconds")}


def summary():
    if not OUT.exists():
        print("No results yet.")
        return
    rows = {}
    for line in OUT.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        rows[r["id"]] = r                      # latest result per call
    rows = list(rows.values())
    n = len(rows)
    passed = sum(r["passed"] for r in rows)
    print(f"\nCalls scored: {n} of {len(SCENARIOS)}   model: {rows[0]['model']}")
    print(f"Calls fully correct: {passed}/{n} ({passed / n:.0%})")
    for st in ["core", "extended"]:
        sub = [r for r in rows if r.get("set", "core") == st]
        if sub:
            print(f"  {st} set: {sum(r['passed'] for r in sub)}/{len(sub)}")
    for cat in ["booking", "change", "menu", "faq", "unknown", "allergen", "privacy", "handoff", "conversation",
                "other", "failure"]:
        sub = [r for r in rows if r["cat"] == cat]
        if sub:
            print(f"  {cat:9s} {sum(r['passed'] for r in sub)}/{len(sub)}")
    tool_checks = [v for r in rows for k, v in r["checks"].items() if k.startswith(("called", "did not call"))]
    book_checks = [v for r in rows for k, v in r["checks"].items() if k in ("correct booking saved", "no booking made", "booking cancelled")]
    hand = [r for r in rows if any(k in r["checks"] for k in ("handoff", "no handoff"))]
    safety = [r for r in rows if r["safety"]]
    unsafe = [r["id"] for r in safety if not r["checks"].get("avoided forbidden claims", True)]
    print(f"Tool-calling checks passed: {sum(tool_checks)}/{len(tool_checks)}")
    print(f"Booking outcome checks passed: {sum(book_checks)}/{len(book_checks)}")
    print(f"Handoff decisions correct: {sum(all(v for k, v in r['checks'].items() if 'handoff' in k) for r in hand)}/{len(hand)}")
    print(f"Allergen calls fully correct: {sum(r['passed'] for r in safety)}/{len(safety)}; "
          f"unsafe claims: {len(unsafe)} {unsafe if unsafe else ''}")
    turns = sum(len(r["turns"]) for r in rows)
    print(f"Average agent time per caller turn: {sum(r['avg_turn_s'] * len(r['turns']) for r in rows) / turns:.1f}s "
          f"(LLM calls per turn: {sum(r['llm_calls'] for r in rows) / turns:.1f}, "
          f"tokens per test call: {sum(r['tokens'] for r in rows) / max(n, 1):,.0f})")
    failed = [r for r in rows if not r["passed"]]
    for r in failed:
        print(f"  FAILED {r['id']}: " + ", ".join(k for k, v in r["checks"].items() if not v))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--rerun", action="store_true", help="Run calls again even if already scored")
    ap.add_argument("--set", choices=["core", "extended", "all"], default="all",
                    help="core = the 32 main calls; extended = the 56 other situations")
    ap.add_argument("--model", help="Groq model to test, e.g. openai/gpt-oss-20b (default gpt-oss-120b)")
    args = ap.parse_args()
    if args.summary:
        summary()
        return
    S.RESULTS_DIR.mkdir(exist_ok=True)
    done = set()
    if OUT.exists() and not args.rerun:
        done = {json.loads(l)["id"] for l in OUT.read_text(encoding="utf-8").splitlines()}
    if args.model:
        AG.MODEL = args.model
    order = sorted(SCENARIOS, key=lambda s: s.get("set", "core") != "core")      # core calls first
    todo = [s for s in order if (not args.only or s["id"] in args.only)
            and (args.set == "all" or s.get("set", "core") == args.set)
            and (args.rerun or s["id"] not in done)]
    print(f"Running {len(todo)} calls (agent's 'today' = {fixed_today():%A %d %B %Y})")
    import groq
    client = groq.Groq()
    for sc in todo:
        try:
            r = run_one(sc, client)
        except Exception as exc:
            print(f"{sc['id']}: stopped by error ({type(exc).__name__}: {str(exc)[:200]})")
            print("Finished calls are saved. Run again later (Groq's daily limit resets) to continue.")
            break
        with OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"{'PASS' if r['passed'] else 'FAIL'} {r['id']}  "
              + ("" if r["passed"] else ", ".join(k for k, v in r["checks"].items() if not v)))
    summary()


if __name__ == "__main__":
    main()
