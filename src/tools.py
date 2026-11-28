"""The agent's tools. Every fact the agent states about tables, bookings, menu or
allergens must come from one of these functions, never from the LLM's own knowledge.

Each tool returns a plain dict, so it can be shown to the LLM and checked in tests.
"""
import csv
import difflib
import re
import sqlite3
from datetime import date, datetime, timedelta

from src import settings as S

# ---------------------------------------------------------------- database

SCHEMA = """
CREATE TABLE IF NOT EXISTS tables (id TEXT PRIMARY KEY, seats INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, phone TEXT, party_size INTEGER NOT NULL,
    date TEXT NOT NULL, time TEXT NOT NULL, table_id TEXT NOT NULL,
    notes TEXT DEFAULT '', status TEXT DEFAULT 'confirmed', created_at TEXT
);
CREATE TABLE IF NOT EXISTS handoffs (
    id INTEGER PRIMARY KEY AUTOINCREMENT, reason TEXT, details TEXT, created_at TEXT
);
"""


def connect(path=None, threaded: bool = False) -> sqlite3.Connection:
    con = sqlite3.connect(path or S.DB_PATH, check_same_thread=not threaded)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    con.executemany("INSERT OR IGNORE INTO tables VALUES (?, ?)", S.TABLES.items())
    con.commit()
    return con


# ---------------------------------------------------------------- helpers

def _parse_date(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def _parse_time(value: str) -> datetime:
    return datetime.strptime(value, "%H:%M")


def _validate(day: str, time: str, party_size: int) -> dict | None:
    """Return an error dict if the request breaks a rule, else None."""
    try:
        d, t = _parse_date(day), _parse_time(time)
    except ValueError:
        return {"ok": False, "error": "bad_format", "message": "Date must be YYYY-MM-DD and time HH:MM."}
    if d < date.today():
        return {"ok": False, "error": "past_date", "message": "That date has already passed."}
    if d.weekday() in S.CLOSED_WEEKDAYS:
        return {"ok": False, "error": "closed", "message": f"{S.RESTAURANT_NAME} is closed on Mondays."}
    if d.strftime("%m-%d") in S.CLOSED_DATES:
        return {"ok": False, "error": "closed", "message": f"{S.RESTAURANT_NAME} is closed on Christmas Day."}
    if party_size < 1:
        return {"ok": False, "error": "bad_party", "message": "Party size must be at least 1."}
    if party_size > S.MAX_PARTY_AGENT:
        return {"ok": False, "error": "large_party", "handoff_required": True,
                "message": f"Parties over {S.MAX_PARTY_AGENT} must be arranged with a person in charge."}
    if not (_parse_time(S.OPEN_TIME) <= t <= _parse_time(S.LAST_BOOKING)):
        return {"ok": False, "error": "outside_hours",
                "message": f"Bookings are taken from {S.OPEN_TIME} to {S.LAST_BOOKING} "
                           f"(we close at {S.CLOSE_TIME})."}
    if t.minute % S.SLOT_MINUTES:
        return {"ok": False, "error": "bad_slot", "message": f"Bookings are every {S.SLOT_MINUTES} minutes."}
    return None


def _free_table(con, day: str, time: str, party_size: int, exclude_id: int | None = None) -> str | None:
    """Smallest free table that seats the party for the whole booking window."""
    start = _parse_time(time)
    end = start + timedelta(minutes=S.TABLE_MINUTES)
    busy = set()
    for b in con.execute("SELECT table_id, time FROM bookings WHERE date=? AND status='confirmed' AND id IS NOT ?",
                         (day, exclude_id)):
        b_start = _parse_time(b["time"])
        b_end = b_start + timedelta(minutes=S.TABLE_MINUTES)
        if b_start < end and start < b_end:
            busy.add(b["table_id"])
    candidates = sorted((seats, tid) for tid, seats in S.TABLES.items()
                        if seats >= party_size and tid not in busy)
    return candidates[0][1] if candidates else None


def _slots():
    t, last = _parse_time(S.OPEN_TIME), _parse_time(S.LAST_BOOKING)
    while t <= last:
        yield t.strftime("%H:%M")
        t += timedelta(minutes=S.SLOT_MINUTES)


# ---------------------------------------------------------------- tools

def check_availability(con, date: str, time: str, party_size: int) -> dict:
    """Is a table free? If not, suggest up to 3 nearby times the same day."""
    err = _validate(date, time, party_size)
    if err:
        return err
    if _free_table(con, date, time, party_size):
        return {"ok": True, "available": True, "date": date, "time": time, "party_size": party_size}
    asked = _parse_time(time)
    nearby = sorted(_slots(), key=lambda s: abs((_parse_time(s) - asked).total_seconds()))
    options = [s for s in nearby if s != time and _free_table(con, date, s, party_size)][:3]
    return {"ok": True, "available": False, "date": date, "time": time, "party_size": party_size,
            "alternatives": sorted(options)}


def create_booking(con, name: str, date: str, time: str, party_size: int,
                   phone: str = "", notes: str = "") -> dict:
    """Book a table. Re-checks availability inside the call, so two callers can't double-book."""
    err = _validate(date, time, party_size)
    if err:
        return err
    if not name.strip():
        return {"ok": False, "error": "missing_name", "message": "A name is needed for the booking."}
    table = _free_table(con, date, time, party_size)
    if not table:
        return {"ok": False, "error": "unavailable", "message": "That time is no longer available."}
    cur = con.execute(
        "INSERT INTO bookings (name, phone, party_size, date, time, table_id, notes, created_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (name.strip(), phone.strip(), party_size, date, time, table, notes.strip(), datetime.now().isoformat()))
    con.commit()
    return {"ok": True, "booking_id": cur.lastrowid, "name": name.strip(), "date": date, "time": time,
            "party_size": party_size, "notes": notes.strip()}


def modify_booking(con, booking_id: int, date: str | None = None, time: str | None = None,
                   party_size: int | None = None, notes: str | None = None) -> dict:
    """Change the day, time, party size or notes of an existing booking (keeps the same reference)."""
    row = con.execute("SELECT * FROM bookings WHERE id=? AND status='confirmed'", (booking_id,)).fetchone()
    if not row:
        return {"ok": False, "error": "not_found", "message": "No active booking with that reference."}
    new_date, new_time = date or row["date"], time or row["time"]
    new_party = int(party_size) if party_size else row["party_size"]
    err = _validate(new_date, new_time, new_party)
    if err:
        return err
    table = _free_table(con, new_date, new_time, new_party, exclude_id=booking_id)
    if not table:
        return {"ok": False, "error": "unavailable", "message": "The new time is not available.",
                "alternatives": check_availability(con, new_date, new_time, new_party).get("alternatives", [])}
    con.execute("UPDATE bookings SET date=?, time=?, party_size=?, table_id=?, notes=? WHERE id=?",
                (new_date, new_time, new_party, table, row["notes"] if notes is None else notes, booking_id))
    con.commit()
    return {"ok": True, "booking_id": booking_id, "name": row["name"], "date": new_date, "time": new_time,
            "party_size": new_party}


def find_booking(con, name: str, date: str | None = None) -> dict:
    """Find the caller's own bookings. Returns only bookings under exactly this name: never list other
    customers' bookings."""
    q = "SELECT id, name, party_size, date, time, notes FROM bookings WHERE status='confirmed' AND lower(name)=lower(?)"
    args = [name.strip()]
    if date:
        q += " AND date=?"
        args.append(date)
    found = [dict(r) for r in con.execute(q + " ORDER BY date, time", args)]
    return {"ok": True, "bookings": found}


def cancel_booking(con, booking_id: int) -> dict:
    row = con.execute("SELECT * FROM bookings WHERE id=? AND status='confirmed'", (booking_id,)).fetchone()
    if not row:
        return {"ok": False, "error": "not_found", "message": "No active booking with that reference."}
    con.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (booking_id,))
    con.commit()
    return {"ok": True, "cancelled_booking_id": booking_id, "name": row["name"], "date": row["date"], "time": row["time"]}


def _load_menu():
    with open(S.MENU_CSV, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def search_menu(query: str = "", category: str = "") -> dict:
    """Find dishes by words in the name/description (e.g. 'vegetarian', 'prawn', 'pizza')."""
    words = [w for w in re.findall(r"[a-z]+", query.lower()) if len(w) > 2]
    items = []
    for m in _load_menu():
        if category and category.lower() not in m["category"].lower():
            continue
        text = f"{m['name']} {m['description']} {m['category']}".lower()
        if not words or any(w in text for w in words):
            items.append({"name": m["name"], "category": m["category"], "price_gbp": m["price_gbp"],
                          "description": m["description"]})
    # Dietary words (vegan, halal, gluten...) rarely appear in dish names, so also return the
    # restaurant's own answer on that topic. Otherwise "vegan" finds nothing and the agent wrongly says no.
    related = faq(query) if query else {"known": False}
    extra = {"restaurant_answer": related["answers"]} if related.get("known") else {}
    return {"ok": True, "count": len(items), "items": items[:15], **extra,
            "note": "Prices and dishes come from the menu. Policies: " + " ".join(
                v for k, v in S.POLICIES.items() if k != "allergen_warning")}


def _match_dish(dish: str):
    menu = _load_menu()
    names = {m["name"].lower(): m for m in menu}
    if dish.lower() in names:
        return names[dish.lower()]
    close = difflib.get_close_matches(dish.lower(), list(names), n=1, cutoff=0.6)
    if close:
        return names[close[0]]
    hits = [m for m in menu if dish.lower() in m["name"].lower()]
    return hits[0] if len(hits) == 1 else None


def get_allergens(dish: str) -> dict:
    """Allergen facts for one dish. ONLY verified rows are returned as facts.
    Anything unverified or unknown is returned as 'not confirmed', and the agent must
    offer to check with staff rather than guess."""
    item = _match_dish(dish)
    if not item:
        return {"ok": False, "error": "dish_not_found",
                "message": f"No dish called '{dish}' on the menu. Ask the caller to confirm the dish."}
    row = None
    try:
        with open(S.ALLERGENS_CSV, encoding="utf-8") as f:
            row = next((r for r in csv.DictReader(f) if r["id"] == item["id"]), None)
    except FileNotFoundError:
        pass
    base = {"dish": item["name"], "always_say": S.POLICIES["allergen_warning"]}
    if not row or row.get("verified", "").strip().lower() != "yes":
        return {"ok": True, **base, "verified": False, "contains": [], "free_from": [],
                "instruction": "Allergen information for this dish is NOT confirmed. Do not list or guess "
                               "allergens. Say you will check with a member of staff and offer a handoff."}
    contains = [a for a in S.ALLERGENS if row.get(a, "").strip().lower() == "yes"]
    free_from = [a for a in S.ALLERGENS if row.get(a, "").strip().lower() == "no"]
    unknown = [a for a in S.ALLERGENS if a not in contains and a not in free_from]
    return {"ok": True, **base, "verified": True, "contains": contains, "free_from": free_from,
            "not_confirmed": unknown, "notes": row.get("notes", ""),
            "instruction": "State only these facts. For any allergen in not_confirmed, say it isn't confirmed."}


def transfer_to_human(con, reason: str, details: str = "") -> dict:
    """Hand the call to a person in charge (large party, allergy uncertainty, complaint, anything unsure)."""
    con.execute("INSERT INTO handoffs (reason, details, created_at) VALUES (?,?,?)",
                (reason, details, datetime.now().isoformat()))
    con.commit()
    return {"ok": True, "handoff": True, "reason": reason,
            "message": "A member of staff will take over. Tell the caller you're passing them to a colleague."}


def faq(question: str) -> dict:
    """General questions (parking, payment, children, takeaway...). Answers only what the restaurant has
    confirmed. Unknown topics come back with known=False: the agent must not guess."""
    q = question.lower()
    with open(S.DATA_DIR / "faq.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    def mentions(keyword: str) -> bool:
        keyword = keyword.strip()
        return bool(keyword) and re.search(rf"\b{re.escape(keyword)}s?\b", q) is not None
    hits = [r for r in rows if any(mentions(k) for k in r["keywords"].split(";"))]
    if not hits:
        return {"ok": True, "known": False, "instruction": "No information on this. Say you're not sure and offer "
                "to pass them to a colleague (transfer_to_human, reason 'other'). Do not guess."}
    known = [{"topic": r["topic"], "answer": r["answer"]} for r in hits if r["answer"].strip()]
    unknown = [r["topic"] for r in hits if not r["answer"].strip()]
    return {"ok": True, "known": bool(known), "answers": known, "unknown_topics": unknown,
            "instruction": "Use only these answers. For unknown_topics, say you're not sure and offer a colleague."}


def check_date(day: str) -> dict:
    """Weekday and open/closed for ANY date, so the agent never has to work it out or rely on a short calendar."""
    try:
        d = _parse_date(day)
    except ValueError:
        return {"ok": False, "error": "bad_format", "message": "Date must be YYYY-MM-DD."}
    out = {"ok": True, "date": d.isoformat(), "weekday": d.strftime("%A"), "spoken": d.strftime("%A %d %B %Y")}
    if d < date.today():
        return {**out, "open": False, "reason": "past_date", "message": "That date has already passed."}
    if d.strftime("%m-%d") in S.CLOSED_DATES:
        return {**out, "open": False, "reason": "christmas_day",
                "message": f"{S.RESTAURANT_NAME} is closed on Christmas Day. Offer another day."}
    if d.weekday() in S.CLOSED_WEEKDAYS:
        return {**out, "open": False, "reason": "monday",
                "message": f"{S.RESTAURANT_NAME} is closed on Mondays. Offer another day."}
    return {**out, "open": True, "hours": f"{S.OPEN_TIME} to {S.CLOSE_TIME}", "last_booking": S.LAST_BOOKING}


def restaurant_info() -> dict:
    return {"ok": True, "name": S.RESTAURANT_NAME, "open": f"{S.OPEN_TIME} to {S.CLOSE_TIME}",
            "closed": "Mondays and Christmas Day", "last_booking": S.LAST_BOOKING, "max_party_by_phone_agent": S.MAX_PARTY_AGENT,
            **{k: v for k, v in S.POLICIES.items()}}
