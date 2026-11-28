"""Checks the agent's tool-calling loop with a scripted fake LLM (no key, no network).
Run:  python tests/test_agent_loop.py"""
import json
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import tools as T  # noqa: E402
from src.agent import Agent, guard_reply, system_prompt  # noqa: E402


def call(name, args, i=0):
    return NS(id=f"c{i}", type="function", function=NS(name=name, arguments=json.dumps(args)))


def msg(content="", calls=None):
    return NS(choices=[NS(message=NS(content=content, tool_calls=calls))])


class FakeLLM:
    def __init__(self, script):
        self.script = list(script)
        self.seen = []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, **kw):
        self.seen.append(kw)
        return self.script.pop(0)


def main():
    d = date.today() + timedelta(days=1)
    while d.weekday() != 5:
        d += timedelta(days=1)
    sat = d.isoformat()
    con = T.connect(Path(tempfile.mkdtemp()) / "t.db")

    llm = FakeLLM([
        msg(calls=[call("check_availability", {"date": sat, "time": "19:30", "party_size": 4})]),
        msg("Yes, 7:30 on Saturday is free for four. Can I take a name?"),
        msg(calls=[call("create_booking", {"name": "Patel", "date": sat, "time": "19:30", "party_size": 4,
                                           "notes": "nut allergy"})]),
        msg("Booked, Mr Patel. Your reference is 1."),
        msg(calls=[call("get_allergens", {"dish": "Tortellini Verde"}, 1),
                   call("get_allergens", {"dish": "Tartufo di Cioccolato"}, 2)]),
        msg("The Tortellini Verde contains cashew nuts in the pesto..."),
    ])
    a = Agent(con, client=llm, min_gap_s=0)
    r1 = a.reply("Can I book a table for four at half seven on Saturday?")
    assert "free" in r1 and a.trace[-1]["tool"] == "check_availability" and a.trace[-1]["result"]["available"]
    a.reply("Patel, and one of us has a nut allergy. Yes please, book it.")
    b = a.trace[-1]
    assert b["tool"] == "create_booking" and b["result"]["ok"] and b["result"]["notes"] == "nut allergy"
    a.reply("Which dishes have nuts? The tortellini verde and the chocolate tartufo?")
    v, u = a.trace[-2]["result"], a.trace[-1]["result"]
    assert v["verified"] and "tree_nuts" in v["contains"], v
    assert not u["verified"] and u["contains"] == [], "unverified dessert must return no facts"
    assert [m["role"] for m in a.messages].count("tool") == 4
    assert llm.seen[0]["tools"] and llm.seen[0]["tool_choice"] == "auto"
    sp = system_prompt(date(2026, 11, 27))
    assert "Friday 27 November 2026 = 2026-11-27" in sp and "Saturday 28 November 2026 = 2026-11-28" in sp

    # Said "I'll transfer you" without calling the tool: the code must do the handover itself
    llm = FakeLLM([msg("I'm sorry, we can't take parties larger than eight. I'll transfer you to a colleague.")])
    a = Agent(con, client=llm, min_gap_s=0)
    r = a.reply("I would like to book a table for 12.")
    assert a.handed_off and a.trace[-1]["tool"] == "transfer_to_human" and a.trace[-1]["auto"], a.trace
    assert a.trace[-1]["args"]["reason"] == "large_party" and "ciao" not in r.lower()
    # An offer is not a claim: no handover
    llm = FakeLLM([msg("I'm not sure about that. Would you like me to pass you to a colleague?")])
    a = Agent(con, client=llm, min_gap_s=0)
    a.reply("Do you take deposits?")
    assert not a.handed_off

    # "Grazie, ciao!" only when the caller is ending the call
    g = guard_reply("We're open from three to nine. Grazie, ciao!", "What time does the restaurant close?", False)
    assert "ciao" not in g.lower() and g.endswith("anything else I can help with?"), g
    g = guard_reply("You're welcome. Grazie, ciao!", "Great, thanks, that's all. Bye!", False)
    assert g.endswith("ciao!"), g
    g = guard_reply("I'm passing you to a colleague now. Grazie, ciao!", "Can I speak to the manager?", True)
    assert g == "I'm passing you to a colleague now.", g
    print("AGENT LOOP TEST PASSED: tools called, results returned to the model, trace recorded")


if __name__ == "__main__":
    main()
