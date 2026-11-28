"""Bella's (a fictional name): opening hours, tables and booking rules.

CONFIRMED by the restaurant: hours, closed day, maximum party size the agent may book.
ASSUMED (edit to match reality): table layout, how long a table is held, slot interval.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = Path(os.environ.get("BELLAS_DB", DATA_DIR / "bellas.db"))
MENU_CSV = DATA_DIR / "menu.csv"
ALLERGENS_CSV = DATA_DIR / "allergens.csv"          # the VERIFIED sheet the agent reads
RESULTS_DIR = ROOT / "results"

RESTAURANT_NAME = "Bella's"

# --- Confirmed ---
OPEN_TIME = "15:00"
CLOSE_TIME = "21:00"
CLOSED_WEEKDAYS = {0}             # Monday (Python: Monday = 0)
CLOSED_DATES = {"12-25"}          # Christmas Day (MM-DD), every year
MAX_PARTY_AGENT = 8               # larger parties are handed to a person in charge

# --- Assumed ---
TABLE_MINUTES = 90                # how long a booking holds a table
SLOT_MINUTES = 15                 # bookable times every 15 minutes
LAST_BOOKING = "19:30"            # so a 90-minute booking ends by closing time
TABLES = {                        # table id: seats
    "T1": 2, "T2": 2, "T3": 2, "T4": 2, "T5": 2, "T6": 2,
    "T7": 4, "T8": 4, "T9": 4, "T10": 4, "T11": 4,
    "T12": 6, "T13": 6,
    "T14": 8,
}

# --- From the menu ---
POLICIES = {
    "gluten_free": "Gluten-free penne is available for pasta dishes, and gluten-free pizza bases for £2.00 extra.",
    "pizza": "Pizzas are 12 inch with tomato sauce and mozzarella. Extra vegetable toppings £1.25, other toppings £2.25 each.",
    "bills": "We can't split bills; we provide one bill per table.",
    "allergen_warning": ("All our food is prepared in a kitchen where nuts, gluten and other known allergens "
                         "may be present. We take care to prevent cross-contamination, but any dish may "
                         "contain traces."),
}

ALLERGENS = ["celery", "gluten", "crustaceans", "eggs", "fish", "lupin", "milk", "molluscs",
             "mustard", "tree_nuts", "peanuts", "sesame", "soya", "sulphites"]
