"""Unit tests for the agent's tools. Run:  python tests/test_tools.py"""
import csv
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import settings as S  # noqa: E402
from src import tools as T  # noqa: E402


def next_weekday(wd: int) -> str:
    d = date.today() + timedelta(days=1)
    while d.weekday() != wd:
        d += timedelta(days=1)
    return d.isoformat()


def main():
    tmp = Path(tempfile.mkdtemp())
    con = T.connect(tmp / "test.db")
    sat, mon = next_weekday(5), next_weekday(0)
    passed = 0

    def check(name, cond):
        nonlocal passed
        assert cond, f"FAILED: {name}"
        passed += 1
        print(f"ok  {name}")

    check("closed on Monday", T.check_availability(con, mon, "18:00", 2)["error"] == "closed")
    r = T.check_availability(con, sat, "18:00", 9)
    check("party of 9 needs a person", r["error"] == "large_party" and r["handoff_required"])
    check("before opening refused", T.check_availability(con, sat, "14:30", 2)["error"] == "outside_hours")
    check("too late to book refused", T.check_availability(con, sat, "20:30", 2)["error"] == "outside_hours")
    check("odd minutes refused", T.check_availability(con, sat, "18:10", 2)["error"] == "bad_slot")
    check("past date refused", T.check_availability(con, "2020-01-04", "18:00", 2)["error"] == "past_date")
    check("free table found", T.check_availability(con, sat, "18:00", 4)["available"])

    # Fill every table that seats 8 at 18:00 (only T14), then a party of 8 at 18:30 must be refused
    b = T.create_booking(con, "Smith", sat, "18:00", 8, notes="birthday")
    check("booking created", b["ok"] and b["booking_id"])
    r = T.check_availability(con, sat, "18:30", 8)
    check("overlapping 8-top refused with alternatives", not r["available"] and r["alternatives"])
    check("no double booking", not T.create_booking(con, "Jones", sat, "19:00", 8)["ok"])
    check("19:30 free again after 90 minutes", T.check_availability(con, sat, "19:30", 8)["available"])

    found = T.find_booking(con, "smith", sat)["bookings"]
    check("find booking by name, any case", len(found) == 1)
    check("cancel booking", T.cancel_booking(con, found[0]["id"])["ok"])
    check("slot free after cancelling", T.check_availability(con, sat, "18:30", 8)["available"])
    check("cancel twice refused", not T.cancel_booking(con, found[0]["id"])["ok"])

    # Allergens: write a verified sheet with one verified and one unverified dish
    original = S.ALLERGENS_CSV
    S.ALLERGENS_CSV = tmp / "allergens.csv"
    fields = ["id", "name", *S.ALLERGENS, "notes", "verified"]
    with open(S.ALLERGENS_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerow({"id": "de_tartufo_cioccolato", "name": "Tartufo Di Cioccolato",
                    **{a: "no" for a in S.ALLERGENS}, "milk": "yes", "tree_nuts": "yes",
                    "notes": "Hazelnut", "verified": "yes"})
        w.writerow({"id": "pa_tortellini_verde", "name": "Tortellini Verde",
                    **{a: "unknown" for a in S.ALLERGENS}, "tree_nuts": "yes", "notes": "", "verified": "no"})
    a = T.get_allergens("tartufo di cioccolato")
    check("verified dish returns facts", a["verified"] and a["contains"] == ["milk", "tree_nuts"])
    check("cross-contamination warning always included", "traces" in a["always_say"])
    a = T.get_allergens("Tortellini Verde")
    check("unverified dish returns NO facts", not a["verified"] and a["contains"] == [])
    check("dish with no sheet row is unverified", not T.get_allergens("Pizza Margherita")["verified"])
    check("fuzzy dish name", T.get_allergens("tartufo cioccolato")["dish"] == "Tartufo Di Cioccolato")
    check("unknown dish", T.get_allergens("beef wellington")["error"] == "dish_not_found")
    S.ALLERGENS_CSV = original

    # Changing bookings
    b = T.create_booking(con, "Khan", sat, "17:00", 4)
    check("modify: change time", T.modify_booking(con, b["booking_id"], time="18:30")["time"] == "18:30")
    check("modify: change party size", T.modify_booking(con, b["booking_id"], party_size=6)["party_size"] == 6)
    check("modify: keeps own table (no clash with itself)", T.modify_booking(con, b["booking_id"], time="18:45")["ok"])
    check("modify: Monday refused", T.modify_booking(con, b["booking_id"], date=mon)["error"] == "closed")
    check("modify: party of 10 needs a person",
          T.modify_booking(con, b["booking_id"], party_size=10).get("handoff_required"))
    T.create_booking(con, "Blocker", sat, "17:00", 8)
    r = T.modify_booking(con, b["booking_id"], time="17:00", party_size=8)
    check("modify: clash refused with alternatives", not r["ok"] and r["error"] == "unavailable")
    check("modify: unknown reference", T.modify_booking(con, 9999, time="18:00")["error"] == "not_found")
    check("find: other names never returned", T.find_booking(con, "Kha")["bookings"] == [])

    # General questions
    check("faq: known answer", T.faq("Can we split the bill?")["answers"][0]["topic"] == "split_bill")
    check("faq: unknown topic flagged", "deposit" in T.faq("Do you take a deposit for bookings?")["unknown_topics"])
    check("faq: 'card' is payment, not parking",
          [a["topic"] for a in T.faq("Can I pay by card?")["answers"]] == ["payment"])
    check("faq: restaurant's own answer (no own car park)", "car park" in T.faq("Is there parking?")["answers"][0]["answer"])
    xmas = f"{date.today().year + (date.today() >= date(date.today().year, 12, 25))}-12-25"
    check("Christmas Day closed for bookings", T.check_availability(con, xmas, "18:00", 2)["error"] == "closed")
    cd = T.check_date(xmas)
    check("check_date: Christmas Day closed (any distance ahead)", not cd["open"] and cd["reason"] == "christmas_day")
    check("check_date: Monday closed", T.check_date(mon)["reason"] == "monday")
    check("check_date: Saturday open", T.check_date(sat)["open"] and T.check_date(sat)["weekday"] == "Saturday")
    check("check_date: far future works", T.check_date(f"{date.today().year + 1}-06-13")["ok"])
    check("check_date: bad format", T.check_date("25th December")["error"] == "bad_format")
    check("faq: no match", T.faq("What's your wifi password?")["known"] is False)

    m = T.search_menu("prawn")
    check("menu search finds prawn dishes", m["count"] >= 4)
    check("menu search by category", all(i["category"] == "Pizzas" for i in T.search_menu(category="pizza")["items"]))
    check("handoff logged", T.transfer_to_human(con, "large_party", "12 people Saturday")["handoff"])
    print(f"\nALL {passed} TOOL TESTS PASSED")


if __name__ == "__main__":
    main()
