"""Make the allergen review spreadsheet, and turn the filled-in sheet into data/allergens.csv.

  python -m src.allergen_sheet make      -> data/allergen_review.xlsx (suggestions pre-filled)
  python -m src.allergen_sheet import    -> data/allergens.csv (what the agent reads)

In the sheet, each allergen cell is yes / no / unknown. A row only counts once its
"verified" column says yes, meaning someone checked it with the kitchen.
"""
import csv
import sys

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from src import settings as S

SUGGESTED = S.DATA_DIR / "allergens_suggested.csv"
STAFF = S.DATA_DIR / "allergens_staff.csv"          # staff answers applied, if present
SHEET = S.DATA_DIR / "allergen_review.xlsx"
LABELS = {"celery": "Celery", "gluten": "Gluten", "crustaceans": "Crustaceans", "eggs": "Eggs", "fish": "Fish",
          "lupin": "Lupin", "milk": "Milk", "molluscs": "Molluscs", "mustard": "Mustard", "tree_nuts": "Tree nuts",
          "peanuts": "Peanuts", "sesame": "Sesame", "soya": "Soya", "sulphites": "Sulphites"}
YELLOW = PatternFill("solid", fgColor="FFF2CC")
HEAD = PatternFill("solid", fgColor="305496")


def make():
    source = STAFF if STAFF.exists() else SUGGESTED
    rows = list(csv.DictReader(open(source, encoding="utf-8")))
    wb = Workbook()
    guide = wb.active
    guide.title = "How to fill in"
    for i, line in enumerate([
        "Bella's allergen check",
        "",
        "1. For each dish, check every allergen with the chef: choose yes, no or unknown from the dropdown.",
        "2. Rows marked Verified = yes were confirmed by staff. Rows marked no (bought-in desserts, drinks) are",
        "   suggestions only: check the product labels, correct them, then set Verified to yes.",
        "3. When a whole row is checked, set 'Verified' to yes. Rows not verified are never used by the agent:",
        "   it says it will check with staff instead.",
        "4. 'Tree nuts' means almonds, hazelnuts, walnuts, cashews, pecans, Brazil nuts, pistachios, macadamias.",
        "   Pine nuts (used in pesto) are not one of the 14 legal allergens: note them in the Notes column.",
        "5. Leave a cell as 'unknown' if nobody is sure. That is safer than guessing.",
    ], start=1):
        guide.cell(row=i, column=1, value=line).font = Font(bold=(i == 1), size=13 if i == 1 else 11)
    guide.column_dimensions["A"].width = 110

    yn = DataValidation(type="list", formula1='"yes,no,unknown"', allow_blank=False)
    vv = DataValidation(type="list", formula1='"yes,no"', allow_blank=False)
    for title, part in [("Food", [r for r in rows if not r["id"].startswith("dr_")]),
                        ("Drinks", [r for r in rows if r["id"].startswith("dr_")])]:
        ws = wb.create_sheet(title)
        ws.add_data_validation(yn)
        ws.add_data_validation(vv)
        header = ["ID", "Dish", *[LABELS[a] for a in S.ALLERGENS], "Notes", "Verified"]
        ws.append(header)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = HEAD
            c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        for r in part:
            ws.append([r["id"], r["name"], *[r[a] for a in S.ALLERGENS], r["notes"], r["verified"]])
            row = ws.max_row
            for j, a in enumerate(S.ALLERGENS, start=3):
                cell = ws.cell(row=row, column=j)
                cell.alignment = Alignment(horizontal="center")
                yn.add(cell)
                if r[a] == "yes":
                    cell.fill = YELLOW
            vv.add(ws.cell(row=row, column=len(header)))
        ws.column_dimensions["A"].hidden = True
        ws.column_dimensions["B"].width = 34
        for j in range(3, 3 + len(S.ALLERGENS)):
            ws.column_dimensions[ws.cell(row=1, column=j).column_letter].width = 12
        ws.column_dimensions[ws.cell(row=1, column=len(header) - 1).column_letter].width = 48
        ws.freeze_panes = "C2"
        ws.row_dimensions[1].height = 32
    wb.save(SHEET)
    print(f"Wrote {SHEET.name}: {len(rows)} items")


def do_import():
    wb = load_workbook(SHEET, data_only=True)
    out, verified = [], 0
    for title in ("Food", "Drinks"):
        ws = wb[title]
        head = [c.value for c in ws[1]]
        for values in ws.iter_rows(min_row=2, values_only=True):
            if not values[0]:
                continue
            rec = dict(zip(head, values))
            row = {"id": rec["ID"], "name": rec["Dish"],
                   **{a: str(rec[LABELS[a]] or "unknown").strip().lower() for a in S.ALLERGENS},
                   "notes": rec["Notes"] or "", "verified": str(rec["Verified"] or "no").strip().lower()}
            verified += row["verified"] == "yes"
            out.append(row)
    with open(S.ALLERGENS_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"Imported {len(out)} items, {verified} verified -> {S.ALLERGENS_CSV.name}")


if __name__ == "__main__":
    {"make": make, "import": do_import}[sys.argv[1] if len(sys.argv) > 1 else "make"]()
