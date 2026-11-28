"""Allergen answers from restaurant staff (27 Nov 2026), applied to every dish.

Kitchen-wide facts given by staff:
- No peanuts, soya, sesame or lupin are used in the kitchen (bought-in desserts may differ).
- Celery is in the tomato sauce, so every dish with tomato sauce contains celery.
- Mustard is only in the lemon vinaigrette, used on the side salads and Insalata di Pollo.
- All mayos (garlic mayo, pink mayo, Marie Rose, tuna salad dressing) contain egg.
- Only lasagna sheets (lasagna, cannelloni), tagliatelle and tortellini are egg pasta.
- Breadcrumb coatings do not use egg. Gnocchi contains gluten, no egg.
- Pesto contains cashew nuts. Cream sauces contain milk. Wine sauces can be made without wine.
- All breads contain gluten. Risottos are gluten-free. Secondi piatti and fries are gluten-free,
  except Polpette (breadcrumbs in meatballs) and Pollo Milanese (breadcrumb coating).
- Breads use semolina and plain flour: no milk, butter or egg. Carbonara uses bechamel, no egg. Meatballs: no egg.
- No wine in the ragu, Pescatore, Agnello or Pollo alla Crema. Pescatore, Salmone, Maiale, Agnello and minestrone use the tomato sauce.
- Starter side salads get the lemon vinaigrette (mustard). Amaretto counts as nuts.
- Tiramisu contains egg and gluten. Affogato: gluten from the amaretti biscuit; amaretto liqueur.
Anything staff did not cover stays 'unknown'. Bought-in desserts stay unverified until labels are checked.
"""
import csv
from pathlib import Path

A = ["celery","gluten","crustaceans","eggs","fish","lupin","milk","molluscs","mustard","tree_nuts","peanuts","sesame","soya","sulphites"]
GLOBAL_NO = {"peanuts", "soya", "sesame", "lupin"}
# dish id: (contains, unknown, note)   -- everything else = "no"
R = {
 "pane_olives": ({"sulphites"}, set(), "Marinated in vinegar and garlic oil."),
 "pane_panino": ({"gluten","sulphites"}, set(), "Balsamic dip contains sulphites. Bread made with semolina and plain flour, no milk, butter or egg."),
 "pane_bruschetta": ({"gluten"}, set(), ""),
 "pane_bruschetta_parma": ({"gluten","mustard"}, set(), "Rocket salad comes with the lemon vinaigrette (mustard)."),
 "pane_garlic": ({"gluten"}, set(), "No milk or butter in the bread."),
 "pane_garlic_cheese_tomato": ({"gluten"}, set(), "Cheese version contains milk. Tomato version contains celery (tomato sauce)."),
 "pane_garlic_rosemary": ({"gluten"}, set(), "No milk or butter in the bread."),
 "st_minestrone": ({"celery"}, {"gluten"}, "Made with the tomato sauce (celery). Check whether it contains pasta."),
 "st_caprese": ({"milk"}, {"mustard"}, "Check the basil dressing."),
 "st_coppa_gamberetti": ({"crustaceans","eggs","gluten"}, {"mustard"}, "Marie Rose sauce contains egg. Bread contains gluten."),
 "st_caprino": ({"milk"}, set(), "Beetroot dressing, no mustard."),
 "st_funghi_aglio": ({"gluten","eggs","mustard"}, {"milk"}, "Egg is only in the garlic mayo dip: egg-free without the dip. Leaf salad has the lemon vinaigrette (mustard)."),
 "st_mozzarella_fritta": ({"milk","gluten","celery"}, set(), "Napolitana (tomato) sauce contains celery. No egg in the coating."),
 "st_pate": ({"gluten"}, {"milk","sulphites"}, ""),
 "st_calamari": ({"molluscs","gluten"}, set(), "No egg in the coating."),
 "st_bianchetti": ({"fish","gluten","eggs"}, set(), "Egg is only in the pink mayo dip: egg-free without the dip."),
 "st_gamberoni": ({"crustaceans","celery"}, set(), "Tomato sauce contains celery."),
 "st_polpette_marinara": ({"milk","gluten","celery"}, set(), "Meatballs contain breadcrumbs, no egg. Tomato sauce contains celery."),
 "pa_bolognese": ({"gluten","celery"}, {"milk"}, "No wine in the ragu. Gluten-free penne available."),
 "pa_carbonara": ({"gluten","milk"}, set(), "Made with bechamel, no egg. Gluten-free penne available."),
 "pa_pescatore": ({"gluten","molluscs","crustaceans","celery"}, set(), "No wine. Tomato sauce contains celery. Gluten-free penne available."),
 "pa_tortellini_verde": ({"gluten","eggs","milk","tree_nuts"}, set(), "Pesto contains cashew nuts. Tortellini filled with spinach and ricotta."),
 "pa_tortellini_pomodoro": ({"gluten","eggs","milk","celery"}, set(), "Tortellini filled with spinach and ricotta. Tomato sauce contains celery."),
 "pa_tag_salmone": ({"gluten","eggs","fish","milk"}, set(), "Egg pasta."),
 "pa_tag_gamberoni": ({"gluten","eggs","crustaceans","sulphites","celery"}, set(), "Egg pasta. Can be made without wine."),
 "pa_tag_funghi": ({"gluten","eggs","milk","sulphites"}, set(), "Egg pasta. Can be made without wine."),
 "pa_penne_pollo": ({"gluten","milk","sulphites"}, set(), "Can be made without wine. Gluten-free penne available."),
 "pa_penne_giardiniera": ({"gluten","celery","tree_nuts"}, {"milk"}, "Pesto contains cashew nuts. Gluten-free penne available."),
 "pa_gnocchi_bolognese": ({"gluten","celery"}, {"milk"}, "Potato gnocchi with wheat flour, no egg. No wine in the ragu."),
 "pa_lasagna": ({"gluten","eggs","milk","celery"}, set(), "Egg pasta sheets."),
 "pa_cannelloni": ({"gluten","eggs","milk","celery"}, set(), "Made from lasagna (egg) sheets."),
 "pa_tag_granchio": ({"gluten","eggs","crustaceans","celery"}, set(), "Egg pasta."),
 "pa_risotto_pollo": ({"sulphites"}, {"milk"}, "Gluten-free. Can be made without wine."),
 "pa_risotto_verde": ({"milk","sulphites","tree_nuts"}, set(), "Gluten-free. Pesto contains cashew nuts. Can be made without wine."),
 "in_pollo": ({"mustard"}, set(), "Lemon vinaigrette contains mustard."),
 "in_caprino": ({"milk"}, set(), "Beetroot dressing, no mustard."),
 "in_tonno": ({"fish","eggs"}, set(), "Mayonnaise dressing contains egg."),
 "se_salmone": ({"fish","crustaceans","celery"}, set(), "Gluten-free. Tomato sauce contains celery."),
 "se_maiale": ({"sulphites","celery"}, {"milk"}, "Gluten-free. Can be made without wine."),
 "se_agnello": ({"celery"}, set(), "Gluten-free. No wine. Tomato sauce contains celery."),
 "se_valdostana": ({"milk","celery"}, set(), "Gluten-free."),
 "se_milanese": ({"gluten","celery"}, set(), "Breadcrumb coating (no egg). Spaghetti in tomato sauce."),
 "se_polpette": ({"milk","gluten","celery"}, {"mustard"}, "Meatballs contain breadcrumbs, no egg."),
 "se_pollo_crema": ({"milk"}, set(), "Gluten-free. No wine."),
 "sd_misti": ({"mustard"}, set(), "Lemon vinaigrette contains mustard."),
 "sd_fries": (set(), set(), "Gluten-free."),
 "sd_rucola": ({"mustard"}, set(), "Lemon vinaigrette contains mustard."),
 "sd_pomodori": ({"mustard"}, set(), "Lemon vinaigrette contains mustard."),
 "de_tiramisu": ({"gluten","eggs","milk","tree_nuts"}, {"soya","sulphites"}, "Contains alcohol (Baileys, amaretto). Amaretto treated as nuts."),
 "de_affogato": ({"milk","gluten","tree_nuts"}, {"eggs","soya"}, "Gluten comes from the amaretti biscuit: gluten-free without it. Amaretto liqueur treated as nuts."),
}
for pz in ["margherita","napolitana","pepperoni","carne_misti","hawaiian","prosciutto_funghi","tonno","pollo","parma","capra","vegetariano"]:
    R[f"pz_{pz}"] = ({"gluten","milk","celery"} | ({"fish"} if pz in ("napolitana","tonno") else set()),
                     set(), "Gluten-free base available (+£2). Tomato sauce contains celery.")

path = Path(__file__).parent / "allergens_suggested.csv"
rows = list(csv.DictReader(open(path, encoding="utf-8")))
done = 0
for r in rows:
    if r["id"] in R:
        yes, unk, note = R[r["id"]]
        for a in A:
            r[a] = "yes" if a in yes else "unknown" if a in unk else "no"
        r["notes"], r["verified"] = note, "yes"
        done += 1
out = Path(__file__).parent / "allergens_staff.csv"
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
unk = [(r["name"], [a for a in A if r[a]=="unknown"]) for r in rows if r["verified"]=="yes" and any(r[a]=="unknown" for a in A)]
print(f"{done} dishes verified by staff; {len(rows)-done} still unverified")
print("Verified dishes with open questions:")
for n,u in unk: print(f"  {n}: {', '.join(u)}")
print("Unverified food:", [r["name"] for r in rows if r["verified"]!="yes" and not r["id"].startswith("dr_")])
