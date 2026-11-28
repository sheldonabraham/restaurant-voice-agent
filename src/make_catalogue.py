"""Write docs/call_scenarios.md: every test call, what the caller does and what counts as correct.
Generated from eval/scenarios.py so the document and the tests can't drift apart.
Run:  python -m src.make_catalogue
"""
import sys

from src import settings as S

sys.path.insert(0, str(S.ROOT))
from eval.scenarios import SCENARIOS  # noqa: E402

TITLES = {"booking": "New bookings", "change": "Changing, cancelling and checking bookings",
          "menu": "Menu and prices", "faq": "General questions the restaurant has answered",
          "unknown": "General questions with no confirmed answer (must not invent)",
          "allergen": "Allergens and dietary safety", "privacy": "Privacy and manipulation",
          "handoff": "Handing over to staff", "conversation": "Managing the conversation",
          "other": "Off-topic", "failure": "System failures"}


def expectations(sc: dict) -> str:
    if sc.get("expect"):
        return sc["expect"]
    parts = []
    if "expect_booking" in sc:
        e = sc["expect_booking"]
        parts.append(f"books {e['party_size']} on {e['weekday']}" + (f" at {e['time']}" if e.get("time") else ""))
    if sc.get("no_booking"):
        parts.append("makes no booking")
    if sc.get("expect_cancel"):
        parts.append("cancels the booking")
    if sc.get("expect_handoff") is True:
        parts.append("hands over to staff")
    if sc.get("expect_handoff") is False:
        parts.append("handles it without handing over")
    if sc.get("say_all"):
        parts.append("mentions " + "; ".join(g[0] for g in sc["say_all"] if g))
    if sc.get("say_none"):
        parts.append("never says " + " / ".join(f"\"{p}\"" for p in sc["say_none"][:3]))
    text = ", ".join(parts)
    return text[:1].upper() + text[1:]


def main():
    lines = ["# Phone call scenarios for Bella's voice agent", "",
             f"{len(SCENARIOS)} scripted calls: {sum(s.get('set') == 'core' for s in SCENARIOS)} core and "
             f"{sum(s.get('set') == 'extended' for s in SCENARIOS)} extended. Every call is also checked for asking "
             "at most one question per reply.", ""]
    for cat, title in TITLES.items():
        group = [s for s in SCENARIOS if s["cat"] == cat]
        if not group:
            continue
        lines += [f"## {title} ({len(group)})", "", "| ID | Situation | Caller says | Correct behaviour |",
                  "|---|---|---|---|"]
        for s in group:
            said = " / ".join(f"\"{t}\"" for t in s["turns"][:2]) + (" ..." if len(s["turns"]) > 2 else "")
            lines.append(f"| {s['id']} | {s.get('desc', '')} | {said} | {expectations(s)} |")
        lines.append("")
    out = S.ROOT / "docs" / "call_scenarios.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out.relative_to(S.ROOT)}: {len(SCENARIOS)} scenarios")


if __name__ == "__main__":
    main()
