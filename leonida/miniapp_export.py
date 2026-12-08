"""Esportazione dei dati per la Mini App (pagina statica su GitHub Pages).

Nessuna dipendenza da Telegram. I punti restano in coordinate GTADB (x est, y nord); la pagina li
mette in Leaflet CRS.Simple con latlng = [y, x].
"""
from __future__ import annotations

import math
from urllib.parse import quote

from .completion import Completion
from .sources import SOURCES

# (chiave, etichetta, kinds di Open GTA 6 Map, soglie GTA6Maps mostrate accanto al contatore)
COUNTERS: list[tuple[str, str, tuple[str, ...], tuple[str, ...]]] = [
    ("fenicotteri", "Fenicotteri della cocaina", ("flamingo",), ("Cocaine Flamingos",)),
    ("carte", "Carte collezionabili", ("card",), ("Collectible Card Sets",)),
    ("waink", "Scansioni WAiNK", ("waink",), ("WAiNK Landmark Scans",)),
    ("acrobazie", "Acrobazie (totale)", ("stunt", "basejump", "knife", "bridge"), ("Combined Stunts",)),
    ("salti", "Salti acrobatici", ("stunt",), ()),
    ("basejump", "Base jump", ("basejump",), ()),
    ("knife", "Knife flight", ("knife",), ()),
    ("ponti", "Sotto i ponti", ("bridge",), ()),
    ("subacquei", "Scoperte subacquee", ("underwater",), ("Underwater Discoveries",)),
    ("riviste", "Riviste, libri e fumetti", ("magazine",), ("Magazines, Books & Comics",)),
    ("meditazione", "Punti di meditazione", ("meditation",), ("Meditation Spots",)),
    ("canestri", "Canestri", ("hoop",), ("Basketball Hoops",)),
    ("droni", "Prove con drone", ("drone",), ("Drone Time Trials",)),
    ("poligono", "Poligono di tiro", ("range",), ("Shooting Range Gold Medals",)),
    ("gang", "Operazioni gang", ("gang",), ("Gang Operations",)),
    ("banche", "Colpi in banca", ("bank",), ("Bank Jobs",)),
    ("payday", "Payday loan", ("payday",), ("Payday Loan Jobs",)),
    ("smash", "Smash 'n' grab", ("smash",), ("Smash 'n' Grabs",)),
    ("rapine", "Rapine ai minimarket", ("store",), ("Convenience Store Stick Ups",)),
    ("caccia", "Caccia", ("hunting",), ("Bret's Hunting Questline",)),
    ("meteoriti", "Meteoriti", ("meteorite",), ()),
    ("casseforti", "Casseforti", ("safe",), ()),
    ("pacchetti", "Pacchetti nascosti", ("package",), ()),
    ("tesori", "Tesori", ("treasure",), ()),
    ("streetart", "Street art", ("streetart", "mural"), ()),
    ("gare", "Gare", ("race",), ()),
    ("pesca", "Pesca", ("fishing",), ()),
    ("playlist", "Playlist", ("playlist",), ()),
    ("bottiglie", "Messaggi in bottiglia", ("bottle",), ()),
]

TRACKABLE_KINDS: frozenset[str] = frozenset(k for _, _, kinds, _ in COUNTERS for k in kinds)


def place_kind(p: dict) -> str:
    """Kind di Open GTA 6 Map dal tag "k:<kind>"; "" per i luoghi GTADB."""
    for t in p.get("tags") or []:
        if t.startswith("k:"):
            return t[2:]
    return ""


def _r(v):
    return None if v is None else round(float(v), 1)


def export_points(places: list[dict], translator=None) -> list[dict]:
    out = []
    for p in places:
        if translator is not None:
            p = translator.apply(p)
        kind = place_kind(p)
        pt = {"i": p["id"], "n": p["name"], "k": kind, "c": p.get("category") or "",
              "r": p.get("region") or "", "x": _r(p.get("x")), "y": _r(p.get("y")),
              "d": p.get("desc") or ""}
        if not p.get("known_name", True):
            pt["u"] = True
        if kind in TRACKABLE_KINDS:
            pt["t"] = True
        out.append(pt)
    return out


def build_counters(points: list[dict], completion: Completion) -> tuple[list[dict], list[str]]:
    """Contatori per il pannello progressi + righe delle soglie non legate a nessun contatore."""
    totals: dict[str, int] = {}
    for p in points:
        if p.get("t"):
            totals[p["k"]] = totals.get(p["k"], 0) + 1
    counters, used = [], set()
    for key, label, kinds, names in COUNTERS:
        lines = [line for n in names if (line := completion.line(n))]
        used.update(names)
        counters.append({"key": key, "label": label, "kinds": list(kinds),
                         "total": sum(totals.get(k, 0) for k in kinds), "thresholds": lines})
    other = [line for name in completion.by_name if name not in used and (line := completion.line(name))]
    return counters, other


def build_payload(places: list[dict], completion: Completion, translator,
                  bounds: tuple[float, float, float, float]) -> dict:
    points = export_points(places, translator)
    counters, other = build_counters(points, completion)
    return {
        "v": 1,
        "bounds": list(bounds),
        "points": points,
        "counters": counters,
        "other_thresholds": other,
        "completion_source": completion.source if completion else "",
        "sources": SOURCES,
    }


def manifest(points: list[dict]) -> dict[str, list]:
    """id -> [nome, x, y, kind]: serve a capire se un aggiornamento dei dati ha rinumerato gli id."""
    return {p["i"]: [p["n"], p["x"], p["y"], p["k"]] for p in points}


def check_ids(old: dict, new: dict, tol: float = 50.0) -> list[str]:
    """Problemi: stesso id ma nome o kind diversi, o posizione spostata oltre tol (unita' GTADB, ~2 m l'una).
    Id spariti o nuovi non sono problemi (i "trovato" restano salvati comunque)."""
    problems = []
    for pid, (name, x, y, *kind) in new.items():
        if pid not in old:
            continue
        oname, ox, oy, *okind = old[pid]
        if kind and okind and kind != okind:  # i manifest vecchi non hanno il kind
            problems.append(f"{pid}: {name!r} passato da {okind[0]!r} a {kind[0]!r}")
        elif oname != name:
            problems.append(f"{pid}: nome cambiato da {oname!r} a {name!r}")
        elif None not in (x, y, ox, oy) and math.hypot(x - ox, y - oy) > tol:
            problems.append(f"{pid}: {name!r} spostato di {math.hypot(x - ox, y - oy):.0f} unita'")
    return problems


def miniapp_link(base: str, place_id: str | None = None) -> str:
    """URL della Mini App, centrata su un punto con ?p=<id> (query, non #: Telegram usa il fragment)."""
    if not place_id:
        return base
    return f"{base}{'&' if '?' in base else '?'}p={quote(str(place_id), safe='')}"
