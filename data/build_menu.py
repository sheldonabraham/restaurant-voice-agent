"""Builds data/menu.csv and data/allergens_suggested.csv for Bella's (fictional name).
Allergen 'suggestions' come only from what the menu description makes near-certain.
Everything else is 'unknown'. NOTHING here is verified: the agent ignores unverified rows."""
import csv
A = ["celery","gluten","crustaceans","eggs","fish","lupin","milk","molluscs","mustard","tree_nuts","peanuts","sesame","soya","sulphites"]
# (id, category, name, description, price, suggested allergens, note)
M = [
# PANE
("pane_olives","Bread & nibbles","Pitted Black Marinated Olives","",3.95,[],""),
("pane_panino","Bread & nibbles","Baked Panino","With olive oil & balsamic dip.",4.95,["gluten","sulphites"],"Balsamic vinegar usually contains sulphites"),
("pane_bruschetta","Bread & nibbles","Bruschetta","Fresh tomato, red onion, fresh basil & olive oil.",5.95,["gluten"],""),
("pane_bruschetta_parma","Bread & nibbles","Bruschetta Di Parma","With marinated mushrooms with Parma ham and rocket salad.",7.95,["gluten"],""),
("pane_garlic","Bread & nibbles","Garlic Pizza Bread","",6.95,["gluten"],""),
("pane_garlic_cheese_tomato","Bread & nibbles","Garlic Pizza Bread With Cheese Or Tomato","",6.95,["gluten"],"Cheese option contains milk"),
("pane_garlic_rosemary","Bread & nibbles","Garlic Pizza Bread With Rosemary & Onion","",6.95,["gluten"],""),
# PRIMI
("st_minestrone","Starters","Minestrone","Traditional Italian soup made with garden vegetables.",6.95,[],"Minestrone often contains celery and pasta: check"),
("st_caprese","Starters","Insalata Caprese","Fresh mozzarella, tomatoes, olive oil and basil dressing.",6.95,["milk"],""),
("st_coppa_gamberetti","Starters","Coppa Gamberetti","Traditional prawn cocktail, Marie Rose sauce, lettuce, bread.",7.95,["crustaceans","eggs","gluten"],"Marie Rose sauce is mayonnaise-based"),
("st_caprino","Starters","Caprino","Goats cheese over marinated beetroots in thyme vinaigrette.",6.95,["milk"],"Vinaigrette may contain mustard: check"),
("st_funghi_aglio","Starters","Funghi all'Aglio","Breaded flat mushroom served on leaf salad with garlic mayonnaise & parsley dip.",6.95,["gluten","eggs"],""),
("st_mozzarella_fritta","Starters","Mozzarella Fritta","Golden fried mozzarella coated with breadcrumbs, parmesan cheese and herbs, served with napolitana sauce.",6.95,["milk","gluten"],"Breadcrumb coating often uses egg: check"),
("st_pate","Starters","Pate di Fegato","Duck and pork liver pate served on panini toast and caramelised red onion.",6.95,["gluten"],""),
("st_calamari","Starters","Calamari Fritti","Fried floured fresh squid, served with a sweet chilli dip.",8.95,["molluscs","gluten"],""),
("st_bianchetti","Starters","Bianchetti","Golden fried breaded whitebait with pink mayo dip.",6.95,["fish","gluten","eggs"],""),
("st_gamberoni","Starters","Gamberoni","King prawns in light tomato sauce.",8.95,["crustaceans"],""),
("st_polpette_marinara","Starters","Polpette Marinara","Minced beef meatballs in tomato sauce topped with mozzarella cheese.",7.95,["milk"],"Meatballs often contain breadcrumbs and egg: check"),
# PIZZE
("pz_margherita","Pizzas","Pizza Margherita","Mozzarella cheese.",12.50,["gluten","milk"],""),
("pz_napolitana","Pizzas","Pizza Napolitana","Capers, black olives and anchovies.",13.50,["gluten","milk","fish"],""),
("pz_pepperoni","Pizzas","Pizza Pepperoni","Pepperoni, fresh chillies.",12.95,["gluten","milk"],""),
("pz_carne_misti","Pizzas","Pizza Carne Misti","Pepperoni, salami, ham.",13.95,["gluten","milk"],""),
("pz_hawaiian","Pizzas","Pizza Hawaiian","Pineapple, ham.",13.50,["gluten","milk"],""),
("pz_prosciutto_funghi","Pizzas","Pizza Prosciutto e Funghi","Tomato sauce, mozzarella, mushroom & ham.",13.50,["gluten","milk"],""),
("pz_tonno","Pizzas","Pizza Tonno","Tuna, red onion, sweetcorn.",13.50,["gluten","milk","fish"],""),
("pz_pollo","Pizzas","Pizza Pollo","Chicken, green peppers, chillies, onions.",13.50,["gluten","milk"],""),
("pz_parma","Pizzas","Pizza Parma","Parma ham, rocket.",13.95,["gluten","milk"],""),
("pz_capra","Pizzas","Pizza Formaggio Di Capra","Goat's cheese, cherry tomatoes, rocket.",13.95,["gluten","milk"],""),
("pz_vegetariano","Pizzas","Pizza Vegetariano","Red onion, mushroom, peppers and black olives.",13.50,["gluten","milk"],""),
# PASTE
("pa_bolognese","Pasta","Spaghetti Bolognese","100% British prime minced beef ragu.",13.50,["gluten"],"Ragu often contains celery and wine: check"),
("pa_carbonara","Pasta","Spaghetti Carbonara","Pan fried with bacon and fresh cream.",13.50,["gluten","milk"],"Check whether egg is used"),
("pa_pescatore","Pasta","Spaghetti Pescatore","Calamari, mussels meat, king prawns, onion, cherry tomato.",17.50,["gluten","molluscs","crustaceans"],""),
("pa_tortellini_verde","Pasta","Tortellini Verde","Green sauce made from courgette, spinach, garden peas, white sauce & green pesto.",13.95,["gluten","milk"],"Pesto contains pine nuts and may contain other nuts: check. Fresh tortellini usually contain egg"),
("pa_tortellini_pomodoro","Pasta","Tortellini Pomodoro","Traditional rich tomato sauce.",13.95,["gluten"],"Fresh tortellini usually contain egg and cheese: check"),
("pa_tag_salmone","Pasta","Tagliatelle Salmone","Diced fresh salmon, garlic, cherry tomato and fresh cream sauce.",16.95,["gluten","fish","milk"],"Tagliatelle is often egg pasta: check"),
("pa_tag_gamberoni","Pasta","Tagliatelle Gamberoni","King prawns, garlic, white wine, red onion and tomato sauce.",16.95,["gluten","crustaceans","sulphites"],"Tagliatelle is often egg pasta: check"),
("pa_tag_funghi","Pasta","Tagliatelle Funghi","White wine, mushroom, garlic, parsley and cream sauce.",13.50,["gluten","milk","sulphites"],"Tagliatelle is often egg pasta: check"),
("pa_penne_pollo","Pasta","Penne Pollo","Diced chicken breast, cream, onion, garlic, white wine, parsley.",13.50,["gluten","milk","sulphites"],""),
("pa_penne_giardiniera","Pasta","Penne Giardiniera","Pesto flavoured vegetables and tomato sauce.",13.50,["gluten"],"Pesto: pine nuts, cheese, possibly other nuts: check"),
("pa_gnocchi_bolognese","Pasta","Gnocchi Bolognese","100% British prime minced beef ragu.",13.50,[],"Gnocchi usually contain wheat flour; ragu may contain celery: check"),
("pa_lasagna","Pasta","Lasagna Classica","Prime minced beef ragu, layers of pasta sheets, topped with bechamel, tomato sauce and mozzarella.",14.50,["gluten","milk"],"Pasta sheets often contain egg: check"),
("pa_cannelloni","Pasta","Cannelloni","Filled pasta tube with ricotta cheese and spinach, topped with tomato and bechamel and baked with mozzarella.",14.50,["gluten","milk"],""),
("pa_tag_granchio","Pasta","Tagliatelle Granchio e Gamberetti","Crab meat, prawns, cherry tomatoes, hint of chilli and tomato sauce.",17.95,["gluten","crustaceans"],""),
("pa_risotto_pollo","Pasta","Risotto Pollo e Piselli","Garlic, onion, cherry tomatoes, white wine, parsley, chicken fillet, garden peas.",15.95,["sulphites"],"Risotto usually finished with butter and cheese: check"),
("pa_risotto_verde","Pasta","Risotto Verde","Garlic, onion, spinach, courgettes, asparagus, white wine, cream & pesto.",15.95,["milk","sulphites"],"Pesto: pine nuts, possibly other nuts: check"),
# INSALATE
("in_pollo","Salads","Insalata di Pollo","Cajun spiced grilled chicken fillet with mixed salad, green beans, new potatoes, red onions & dressing.",14.95,[],"Dressing ingredients unknown"),
("in_caprino","Salads","Insalata di Caprino","Thyme vinaigrette marinated beetroot, mixed lettuce and baked goats cheese.",14.95,["milk"],""),
("in_tonno","Salads","Insalata di Tonno","Tuna salad, tomato, cucumber, new potatoes, red onion, lettuce with mayonnaise dressing.",13.95,["fish","eggs"],""),
# SECONDI
("se_salmone","Mains","Salmone","Scottish salmon with a sauce of cherry tomatoes, garlic, red onion and prawns. With fries & green beans.",17.95,["fish","crustaceans"],""),
("se_maiale","Mains","Maiale Marsala","Escalope of pork fillet with a demi glace mushroom and red wine sauce, with fries & green beans.",17.50,["sulphites"],""),
("se_agnello","Mains","Agnello","Slow cooked lamb shank with chef's special minted tomato / gravy. With fries and green beans.",19.45,[],"Gravy may contain gluten or celery: check"),
("se_valdostana","Mains","Pollo Valdostana","Chicken breast baked with ham, mozzarella cheese and served in a tomato sauce. With fries and green beans.",17.45,["milk"],""),
("se_milanese","Mains","Pollo Milanese","Chicken breast coated in breadcrumbs, fried and served with spaghetti in tomato sauce.",16.95,["gluten"],"Breadcrumb coating often uses egg: check"),
("se_polpette","Mains","Polpette","Minced beef meatballs in tomato sauce topped with mozzarella cheese, served with chips and salad.",17.95,["milk"],""),
("se_pollo_crema","Mains","Pollo Alla Crema","Breast of chicken in creamy mushroom and tarragon sauce, served with green beans and chips.",17.45,["milk"],""),
# SIDES
("sd_misti","Sides","Misti","Mixed side salad.",5.95,[],""),
("sd_fries","Sides","Patate Fritte","Fries.",3.95,[],"Check fryer is shared with breaded items"),
("sd_rucola","Sides","Rucola","Rocket, tomato & red onion salad.",5.95,[],""),
("sd_pomodori","Sides","Pomodori","Tomato & red onion salad.",5.95,[],""),
# DESSERTS
("de_profiteroles","Desserts","Profiteroles Scuro","Soft choux pastries filled with Chantilly cream, covered in a rich chocolate cream.",6.95,["gluten","eggs","milk"],""),
("de_tiramisu","Desserts","Tiramisu","Ladyfingers soaked in espresso, Baileys & Amaretto, layered with mascarpone & a chocolate dusting.",6.95,["gluten","eggs","milk"],"Contains alcohol. Amaretto: check for nuts"),
("de_lemon_meringue","Desserts","Lemon Meringue","Shortcrust pastry case with a tangy lemon filling, topped with meringue.",6.95,["gluten","eggs"],"Shortcrust usually contains butter"),
("de_gelato","Desserts","Gelato","Vanilla ice cream.",6.95,["milk"],""),
("de_panna_cotta","Desserts","Panna Cotta","Italian dessert made with fresh cream, served with caramel.",6.95,["milk"],""),
("de_tartufo_limoncello","Desserts","Tartufo Di Limoncello","Lemon gelato with a liquid limoncello core, sprinkled with crushed lemon meringue.",6.95,["milk","eggs"],"Contains alcohol"),
("de_tartufo_cioccolato","Desserts","Tartufo Di Cioccolato","Chocolate & hazelnut gelato with a dark chocolate liquid heart, dusted with cocoa powder.",6.95,["milk","tree_nuts"],"Hazelnut"),
("de_sorbetto","Desserts","Sorbetto Di Limone","Fresh refreshing lemon sorbet.",6.95,[],""),
("de_affogato","Desserts","Affogato","Vanilla ice cream, espresso, dash of amaretto, biscuit.",7.95,["milk"],"Amaretto biscuits usually contain almonds, egg and wheat: check"),
("de_cheesecake","Desserts","Honeycomb Cheesecake","With crunchy chocolate honeycomb and golden honeycomb shards on a crunchy biscuit base.",7.95,["milk","gluten"],""),
]
# Drinks: name, category, price text
D = [("Espresso","Coffee & tea",2.90),("Double Espresso","Coffee & tea",3.90),("English Tea","Coffee & tea",2.90),("Herbal Tea","Coffee & tea",2.90),
("Americano","Coffee & tea",2.90),("Cappuccino","Coffee & tea",3.75),("White Coffee","Coffee & tea",3.75),("Latte","Coffee & tea",3.75),
("Floater Coffee","Coffee & tea",6.95),("Floater Liqueur Coffee","Coffee & tea",8.95),
("Pinot Grigio (bottle)","White wine",24.95),("Verdicchio DOCG (bottle)","White wine",26.95),("Sauvignon (bottle)","White wine",24.95),("Gavi di Gavi (bottle)","White wine",31.95),
("Montepulciano (bottle)","Red wine",24.95),("Primitivo (bottle)","Red wine",28.95),("Chianti (bottle)","Red wine",29.95),("Valpolicella DOC (bottle)","Red wine",26.95),("Merlot (bottle)","Red wine",25.95),
("Zinfandel (bottle)","Rose wine",24.95),("Pinot Grigio Blush (bottle)","Rose wine",24.95),
("Prosecco (glass)","Prosecco",7.95),("Prosecco (bottle)","Prosecco",27.95),
("Bellini","Cocktails",8.95),("Aperol Spritz","Cocktails",10.95),("Negroni","Cocktails",10.95),("Negroni Sbagliato","Cocktails",10.95),("Limoncello Spritz","Cocktails",10.95),("White Wine Spritzer","Cocktails",9.95),("Pinot Grigio Spritzer","Cocktails",9.95),
("Moretti draught schooner","Beers & ciders",5.95),("Alcohol-free beer","Beers & ciders",4.75),("Cider","Beers & ciders",5.95),("Fruit cider","Beers & ciders",5.95),("John Smiths","Beers & ciders",5.95),
("Limonata","Soft drinks",3.95),("Aranciata","Soft drinks",3.95),("Pomegranate & Orange","Soft drinks",3.95),("Soda Water","Soft drinks",3.95),("Still mineral water 50cl","Soft drinks",3.95),("Sparkling water 50cl","Soft drinks",3.95),("Tonic Water","Soft drinks",3.95),("Lemonade","Soft drinks",3.95),("Coca Cola","Soft drinks",3.95),("Coca Cola Zero","Soft drinks",3.95),("Orange Juice","Soft drinks",3.95),("Apple Juice","Soft drinks",3.95),("Peach nectar","Soft drinks",3.95)]
WINE_NOTE = "Glass prices: 125ml £5.50, 175ml £7.50 for Pinot Grigio, Montepulciano, Zinfandel and Pinot Grigio Blush"
rows, arows = [], []
for i,c,n,d,p,al,note in M:
    rows.append({"id":i,"category":c,"name":n,"description":d,"price_gbp":f"{p:.2f}","is_drink":0})
    arows.append({"id":i,"name":n,**{a:("yes" if a in al else "unknown") for a in A},"notes":note,"verified":"no"})
import re
for n,c,p in D:
    i="dr_"+re.sub(r"[^a-z0-9]+","_",n.lower()).strip("_")
    rows.append({"id":i,"category":c,"name":n,"description":WINE_NOTE if "wine" in c.lower() and "(bottle)" in n else "","price_gbp":f"{p:.2f}","is_drink":1})
    sul = c in ("White wine","Red wine","Rose wine","Prosecco") or "cider" in n.lower() or c=="Cocktails" and "Spritzer" in n
    glu = n.startswith("Moretti") or n=="John Smiths"
    arows.append({"id":i,"name":n,**{a:("yes" if (a=="sulphites" and sul) or (a=="gluten" and glu) else "unknown") for a in A},"notes":"","verified":"no"})
with open("data/menu.csv","w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open("data/allergens_suggested.csv","w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=list(arows[0])); w.writeheader(); w.writerows(arows)
print(len(rows),"menu items;", sum(1 for r in rows if not r["is_drink"]),"food,", sum(1 for r in rows if r["is_drink"]),"drinks")
