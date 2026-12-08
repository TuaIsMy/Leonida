"""Categorie con sinonimi italiano/inglese, mappate sui tag reali di GTADB.

Ogni categoria: etichetta italiana, tag GTADB, parole chiave da cercare nel nome
(per i luoghi senza tag) e frasi che l'utente puo' scrivere.
Per aggiungere sinonimi basta modificare questa tabella.
"""
from __future__ import annotations

import re

CATEGORIES: dict[str, dict] = {
    # ---- Collezionabili (tag "k:<kind>" = categorie di Open GTA 6 Map) ----
    "fenicotteri": {
        "label": "fenicottero della cocaina",
        "tags": {"k:flamingo"},
        "name": [],
        "phrases": ["fenicotteri", "fenicottero", "fenicotteri della cocaina", "cocaine flamingo",
                    "cocaine flamingos", "flamingo", "flamingos"],
    },
    "carte": {
        "label": "carta collezionabile",
        "tags": {"k:card"},
        "name": [],
        "phrases": ["carte collezionabili", "carta collezionabile", "carte", "carta", "figurine",
                    "collectible cards", "cards", "card"],
    },
    "meteoriti": {
        "label": "meteorite",
        "tags": {"k:meteorite"},
        "name": [],
        "phrases": ["meteoriti", "meteorite", "meteorites"],
    },
    "waink": {
        "label": "scansione WAiNK",
        "tags": {"k:waink"},
        "name": [],
        "phrases": ["waink", "scansioni waink", "scansione waink", "waink scans"],
    },
    "riviste": {
        "label": "rivista / libro / fumetto",
        "tags": {"k:magazine"},
        "name": [],
        "phrases": ["riviste", "rivista", "libri", "libro", "fumetti", "fumetto",
                    "magazines", "magazine", "books", "comics"],
    },
    "subacquei": {
        "label": "scoperta subacquea",
        "tags": {"k:underwater"},
        "name": [],
        "phrases": ["scoperte subacquee", "scoperta subacquea", "subacquee", "subacqueo",
                    "sott'acqua", "sottacqua", "underwater discoveries", "underwater"],
    },
    "tesori": {
        "label": "tesoro / dobloni / relitto",
        "tags": {"k:treasure", "k:kenton"},
        "name": [],
        "phrases": ["tesori", "tesoro", "dobloni", "doblone", "relitti", "relitto", "kenton",
                    "treasures", "treasure", "doubloons", "shipwreck"],
    },
    "playlist": {
        "label": "playlist unica",
        "tags": {"k:playlist"},
        "name": [],
        "phrases": ["playlist", "playlists"],
    },
    "pacchetti": {
        "label": "pacchetto nascosto",
        "tags": {"k:package"},
        "name": [],
        "phrases": ["pacchetti nascosti", "pacchetto nascosto", "pacchetti", "hidden packages"],
    },
    "streetart": {
        "label": "street art / murale",
        "tags": {"k:streetart", "k:mural"},
        "name": [],
        "phrases": ["street art", "murales", "murale", "graffiti", "ahol", "1010"],
    },
    "bottiglie": {
        "label": "messaggio in bottiglia",
        "tags": {"k:bottle"},
        "name": [],
        "phrases": ["messaggi in bottiglia", "messaggio in bottiglia", "bottiglie", "message in a bottle"],
    },
    "bookswap": {
        "label": "scambio libri",
        "tags": {"k:bookswap"},
        "name": [],
        "phrases": ["scambio libri", "book swap", "book swaps"],
    },
    "veicoli": {
        "label": "veicolo speciale",
        "tags": {"k:vehicle"},
        "name": [],
        "phrases": ["veicoli speciali", "veicolo speciale", "auto rare", "auto speciali",
                    "macchine rare", "standout vehicles", "rare vehicles"],
    },
    # ---- Attivita' ----
    "acrobazie": {
        "label": "acrobazia / salto",
        "tags": {"k:stunt", "k:basejump", "k:knife", "k:bridge"},
        "name": [],
        "phrases": ["salti acrobatici", "salto acrobatico", "acrobazie", "acrobazia", "salti",
                    "stunt jumps", "stunt jump", "stunts", "stunt"],
    },
    "basejump": {
        "label": "base jump / paracadute",
        "tags": {"k:basejump"},
        "name": [],
        "phrases": ["base jump", "paracadute", "lanci col paracadute", "parachute"],
    },
    "knife": {
        "label": "knife flight",
        "tags": {"k:knife"},
        "name": [],
        "phrases": ["knife flight", "knife flights", "volo a coltello", "voli a coltello"],
    },
    "ponti": {
        "label": "passaggio sotto un ponte",
        "tags": {"k:bridge"},
        "name": [],
        "phrases": ["sotto i ponti", "sotto il ponte", "under the bridge"],
    },
    "gare": {
        "label": "gara",
        "tags": {"k:race"},
        "name": ["race", "raceway", "speedway"],
        "phrases": ["gare", "gara", "corse", "corsa", "races", "race", "racing"],
    },
    "droni": {
        "label": "prova a tempo con drone",
        "tags": {"k:drone"},
        "name": [],
        "phrases": ["droni", "drone", "drones", "drone time trials"],
    },
    "caccia": {
        "label": "caccia",
        "tags": {"k:hunting"},
        "name": ["hunting"],
        "phrases": ["caccia", "cacciare", "caccio", "cacciamo", "posti di caccia", "zona di caccia",
                    "animali da caccia",
                    "animali leggendari", "animale leggendario", "hunting", "hunt"],
    },
    "pesca": {
        "label": "punto di pesca",
        "tags": {"k:fishing"},
        "name": ["hotspot"],
        "phrases": ["pesca", "pescare", "pesco", "peschiamo", "punti di pesca", "fishing", "fish"],
    },
    "canestri": {
        "label": "canestro",
        "tags": {"k:hoop"},
        "name": [],
        "phrases": ["canestri", "canestro", "basket", "pallacanestro", "basketball hoops", "hoops"],
    },
    "meditazione": {
        "label": "punto di meditazione",
        "tags": {"k:meditation"},
        "name": [],
        "phrases": ["meditazione", "meditare", "meditation", "meditation spots"],
    },
    "poligono": {
        "label": "poligono di tiro",
        "tags": {"k:range"},
        "name": [],
        "phrases": ["poligono", "poligoni", "poligono di tiro", "shooting range"],
    },
    "arcade": {
        "label": "videogiochi / biliardo / minigolf",
        "tags": {"k:arcade"},
        "name": [],
        "phrases": ["arcade", "videogiochi", "biliardo", "minigolf", "mini golf"],
    },
    "bret": {
        "label": "bersagli di Bret",
        "tags": {"k:bret"},
        "name": [],
        "phrases": ["bret", "bersagli di bret", "target deck"],
    },
    "eventi": {
        "label": "evento casuale",
        "tags": {"k:event"},
        "name": [],
        "phrases": ["eventi casuali", "evento casuale", "eventi", "random events", "random event"],
    },
    # ---- Crimine ----
    "casseforti": {
        "label": "cassaforte",
        "tags": {"k:safe"},
        "name": ["safe"],
        "phrases": ["casseforti", "cassaforte", "codici casseforti", "safes", "safe"],
    },
    "gang": {
        "label": "operazione gang",
        "tags": {"k:gang"},
        "name": [],
        "phrases": ["operazioni gang", "operazione gang", "operazioni illegali", "gang operations", "gang"],
    },
    "banche": {
        "label": "banca / caveau",
        "tags": {"k:bank"},
        "name": ["bank"],
        "phrases": ["banche", "banca", "caveau", "rapine in banca", "bank", "banks"],
    },
    "payday": {
        "label": "payday loan",
        "tags": {"k:payday"},
        "name": [],
        "phrases": ["payday loan", "payday loans", "prestiti", "strozzini"],
    },
    "smash": {
        "label": "smash 'n' grab",
        "tags": {"k:smash"},
        "name": [],
        "phrases": ["smash n grab", "smash 'n' grab", "spaccate", "furti con spaccata"],
    },
    "rapine": {
        "label": "negozio da rapinare",
        "tags": {"k:store"},
        "name": [],
        "phrases": ["rapine", "rapina", "negozi da rapinare", "stick up", "stick ups", "rapinare"],
    },
    "ricettatori": {
        "label": "ricettatore / Pay n Spray",
        "tags": {"k:fence"},
        "name": [],
        "phrases": ["ricettatori", "ricettatore", "fence", "fences"],
    },
    "bancomat": {
        "label": "bancomat da trainare",
        "tags": {"k:towatm"},
        "name": [],
        "phrases": ["bancomat", "atm", "bancomat da trainare", "towable atm"],
    },
    "armi_terra": {
        "label": "arma a terra",
        "tags": {"k:weapon"},
        "name": [],
        "phrases": ["armi a terra", "armi da raccogliere", "varianti armi", "weapon pickups",
                    "unique weapons"],
    },
    # ---- Luoghi (GTADB e Open GTA 6 Map) ----
    "armi": {
        "label": "negozio di armi",
        "tags": {"#guns"},
        "name": ["ammu", "gun", "gunsmith"],
        "phrases": ["negozio di armi", "negozi di armi", "armeria", "armerie", "armi",
                    "gun store", "gun shop", "guns", "ammunation", "ammu nation", "ammu-nation"],
    },
    "benzina": {
        "label": "benzinaio",
        "tags": {"#gas"},
        "name": ["gas", "fuel", "xoomer"],
        "phrases": ["benzinaio", "benzinai", "distributore", "distributori", "pompa di benzina",
                    "stazione di servizio", "gas station", "petrol station", "benzina"],
    },
    "hotel": {
        "label": "hotel",
        "tags": {"hotel", "k:hotel"},
        "name": ["hotel", "motel", "inn", "resort"],
        "phrases": ["hotel", "albergo", "alberghi", "motel", "resort"],
    },
    "cibo": {
        "label": "ristorante / cibo",
        "tags": {"restaurant", "#food", "#fastfood", "k:food"},
        "name": ["restaurant", "diner", "burger", "pizza", "grill", "cafe"],
        "phrases": ["ristorante", "ristoranti", "mangiare", "fast food", "fastfood", "cibo",
                    "restaurant", "food", "diner", "pizzeria"],
    },
    "bar": {
        "label": "bar",
        "tags": {"#bar", "#drinks"},
        "name": ["bar", "pub", "saloon", "tavern"],
        "phrases": ["bar", "pub", "locale", "bere"],
    },
    "supermercato": {
        "label": "supermercato",
        "tags": {"#supermarket", "supermarket"},
        "name": ["market", "mart", "grocery"],
        "phrases": ["supermercato", "supermercati", "alimentari", "minimarket",
                    "supermarket", "grocery", "convenience store"],
    },
    "vestiti": {
        "label": "negozio di abbigliamento",
        "tags": {"#clothes", "#shoes"},
        "name": ["clothing", "apparel", "boutique"],
        "phrases": ["vestiti", "abbigliamento", "negozio di vestiti", "scarpe",
                    "clothes", "clothing store", "shoes"],
    },
    "parrucchiere": {
        "label": "parrucchiere / barbiere",
        "tags": {"#hair"},
        "name": ["barber", "salon", "hair"],
        "phrases": ["parrucchiere", "barbiere", "taglio capelli", "tagliare i capelli",
                    "tagliarmi i capelli", "capelli", "barber", "hair salon", "haircut"],
    },
    "tatuaggi": {
        "label": "tatuatore",
        "tags": {"#tattoos"},
        "name": ["tattoo", "ink"],
        "phrases": ["tatuaggi", "tatuatore", "tattoo", "tattoo shop"],
    },
    "officina": {
        "label": "officina / mod shop",
        "tags": {"#modshop", "#pay'n'spray"},
        "name": ["customs", "garage", "spray", "auto body"],
        "phrases": ["officina", "carrozzeria", "elaborazioni", "tuning", "mod shop", "modshop",
                    "pay n spray", "pay'n'spray", "garage"],
    },
    "gioielli": {
        "label": "gioielleria",
        "tags": {"#jewels"},
        "name": ["jewel"],
        "phrases": ["gioielleria", "gioielli", "jewelry", "jewellery", "jewelry store"],
    },
    "club": {
        "label": "night club",
        "tags": {"#nightclub", "#stripclub"},
        "name": ["club"],
        "phrases": ["discoteca", "night club", "nightclub", "strip club", "locale notturno"],
    },
    "palestra": {
        "label": "palestra",
        "tags": {"#gym"},
        "name": ["gym", "fitness"],
        "phrases": ["palestra", "gym", "fitness"],
    },
    "elettronica": {
        "label": "elettronica",
        "tags": {"#electronics"},
        "name": ["electronic"],
        "phrases": ["elettronica", "electronics"],
    },
    "liquori": {
        "label": "negozio di liquori",
        "tags": {"#liquor"},
        "name": ["liquor"],
        "phrases": ["liquori", "alcolici", "enoteca", "liquor store"],
    },
    "ospedale": {
        "label": "ospedale",
        "tags": {"#hospital"},
        "name": ["hospital", "medical center"],
        "phrases": ["ospedale", "ospedali", "pronto soccorso", "hospital"],
    },
    "polizia": {
        "label": "polizia",
        "tags": {"#police"},
        "name": ["police", "sheriff"],
        "phrases": ["polizia", "stazione di polizia", "commissariato", "sceriffo",
                    "police", "police station", "sheriff"],
    },
    "prigione": {
        "label": "prigione",
        "tags": {"#jail"},
        "name": ["jail", "prison", "correctional"],
        "phrases": ["prigione", "carcere", "jail", "prison"],
    },
    "aeroporto": {
        "label": "aeroporto",
        "tags": {"#airport"},
        "name": ["airport", "airfield", "airstrip"],
        "phrases": ["aeroporto", "aeroporti", "pista", "airport", "airfield"],
    },
    "treno": {
        "label": "stazione / metro",
        "tags": {"#train", "#metro", "#metromover"},
        "name": ["station", "metro", "metromover"],
        "phrases": ["stazione", "treno", "treni", "metro", "metropolitana",
                    "train station", "train", "subway"],
    },
    "bus": {
        "label": "fermata bus",
        "tags": {"#bus"},
        "name": ["bus"],
        "phrases": ["autobus", "bus", "fermata", "fermata del bus", "bus stop"],
    },
    "porto": {
        "label": "porto / marina",
        "tags": {"#marina"},
        "name": ["marina", "harbor", "harbour", "dock", "pier"],
        "phrases": ["porto", "porticciolo", "marina", "molo", "harbor", "harbour", "pier"],
    },
    "rifugio": {
        "label": "rifugio (safehouse)",
        "tags": {"#safehouse", "k:safehouse"},
        "name": ["safehouse"],
        "phrases": ["rifugio", "covo", "safehouse", "safe house"],
    },
    "circuito": {
        "label": "circuito",
        "tags": {"#racetrack"},
        "name": ["raceway", "speedway", "racetrack"],
        "phrases": ["circuito", "autodromo", "pista da corsa", "racetrack", "raceway", "speedway"],
    },
    "tennis": {
        "label": "campo da tennis",
        "tags": {"#tennis"},
        "name": ["tennis"],
        "phrases": ["tennis", "campo da tennis"],
    },
    "natura": {
        "label": "area naturale",
        "tags": {"natural", "agriculture", "k:nature"},
        "name": ["park", "lake", "river", "beach", "swamp", "forest"],
        "phrases": ["natura", "parco", "parchi", "lago", "spiaggia", "spiagge", "palude",
                    "park", "lake", "beach", "swamp"],
    },
    "residenziale": {
        "label": "residenziale",
        "tags": {"residential"},
        "name": [],
        "phrases": ["residenziale", "case", "casa", "condominio", "residential", "apartments"],
    },
    "industria": {
        "label": "industriale",
        "tags": {"industrial", "utilities"},
        "name": ["factory", "plant", "warehouse"],
        "phrases": ["industria", "industriale", "fabbrica", "magazzino", "industrial", "factory"],
    },
    "governo": {
        "label": "edificio pubblico",
        "tags": {"government", "public", "k:civic"},
        "name": ["city hall", "courthouse", "library"],
        "phrases": ["municipio", "tribunale", "biblioteca", "edificio pubblico", "government"],
    },
    "negozio": {
        "label": "negozio",
        "tags": {"retail", "k:shop"},
        "name": ["store", "shop"],
        "phrases": ["negozio", "negozi", "shop", "store", "shopping"],
    },
    "trasporti": {
        "label": "trasporti",
        "tags": {"transportation", "k:transport"},
        "name": ["bridge", "highway"],
        "phrases": ["trasporti", "ponte", "ponti", "autostrada", "transportation", "bridge"],
    },
    "svago": {
        "label": "svago / eventi",
        "tags": {"leisure", "events", "k:leisure"},
        "name": ["stadium", "arena", "golf", "mall"],
        "phrases": ["svago", "stadio", "arena", "golf", "centro commerciale", "leisure", "mall"],
    },
}

# Ordine di priorita' per l'etichetta: prima le categorie specifiche (#tag), poi le generiche.
_LABEL_ORDER = list(CATEGORIES)


def category_label(tags: list[str]) -> str:
    ts = set(tags)
    for key in _LABEL_ORDER:
        if CATEGORIES[key]["tags"] & ts:
            return CATEGORIES[key]["label"]
    return ""


def phrase_index() -> list[tuple[str, str]]:
    """(frase, chiave categoria), frasi piu' lunghe prima per il match greedy."""
    pairs = [(p.lower(), k) for k, c in CATEGORIES.items() for p in c["phrases"]]
    return sorted(pairs, key=lambda t: -len(t[0]))


GENERIC_KINDS = {"shop", "store", "building", "other", "food", "civic", "leisure", "transport",
                 "nature", "hotel", "fence"}


def matches_category(place: dict, key: str) -> bool:
    cat = CATEGORIES[key]
    if cat["tags"] & set(place.get("tags") or []):
        return True
    # Fallback sul nome: parola che inizia con la parola chiave ("gun" trova "Gunsmith", non "Begun").
    # Non per i punti Open GTA 6 Map con un tipo specifico (un veicolo "Gunrunner" non e' un'armeria)
    # e ignorando le parentesi ("Loot Box (gas station roof)" non e' un benzinaio).
    kinds = {t[2:] for t in place.get("tags") or [] if t.startswith("k:")}
    if kinds and not kinds <= GENERIC_KINDS:
        return False
    words = norm(re.sub(r"\(.*?\)", " ", place["name"])).split()
    return any(w.startswith(kw) for kw in cat["name"] for w in words if " " not in kw) or any(
        f" {kw} " in f" {' '.join(words)} " for kw in cat["name"] if " " in kw
    )


def norm(s: str) -> str:
    """Minuscolo, senza trattini/punteggiatura, accenti italiani semplificati."""
    s = s.lower().replace("-", " ").replace("’", "'")
    for a, b in (("à", "a"), ("è", "e"), ("é", "e"), ("ì", "i"), ("ò", "o"), ("ù", "u")):
        s = s.replace(a, b)
    return " ".join(re.findall(r"[a-z0-9']+", s))


# Animali: parola italiana -> radice inglese usata nei dati ("pantere" -> "panther").
ANIMALS_IT_EN = {
    "pantera": "panther", "pantere": "panther", "puma": "panther", "alligatore": "alligator",
    "alligatori": "alligator", "coccodrillo": "crocodile", "coccodrilli": "crocodile",
    "cervo": "deer", "cervi": "deer", "daino": "deer", "volpe": "fox", "volpi": "fox",
    "orso": "bear", "orsi": "bear", "cinghiale": "boar", "cinghiali": "boar", "maiale": "hog",
    "coniglio": "rabbit", "conigli": "rabbit", "lepre": "rabbit", "tacchino": "turkey",
    "tacchini": "turkey", "lince": "bobcat", "linci": "bobcat", "procione": "raccoon",
    "procioni": "raccoon", "lontra": "otter", "lontre": "otter", "coyote": "coyote",
    "pitone": "python", "pitoni": "python", "serpente": "snake", "serpenti": "snake",
    "iguana": "iguana", "iguane": "iguana", "anatra": "duck", "anatre": "duck",
    "gufo": "owl", "gufi": "owl", "civetta": "owl", "pellicano": "pelican", "pellicani": "pelican",
    "gabbiano": "gull", "gabbiani": "gull", "pavone": "peacock", "pavoni": "peacock",
    "balena": "whale", "balene": "whale", "tigre": "tiger", "granchio": "crab", "granchi": "crab",
    "squalo": "shark", "squali": "shark", "cernia": "grouper", "cernie": "grouper",
    "tonno": "tuna", "persico": "bass", "spigola": "bass", "pesce gatto": "catfish",
    "leggendario": "legendary", "leggendaria": "legendary", "leggendari": "legendary",
    "albino": "albino", "albini": "albino", "mutante": "mutant", "mutanti": "mutant",
    "unico": "unique", "unica": "unique", "unici": "unique",
}


def translate_animals(words: list[str]) -> list[str]:
    return [ANIMALS_IT_EN.get(w, w) for w in words]
