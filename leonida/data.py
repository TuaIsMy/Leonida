"""Caricamento dei luoghi. Formati riconosciuti in automatico:

1. Snapshot GTADB del Leonida Atlas ({"source":..., "landmarks":[...]}).
   Coordinate = "inGameCoordinates" [x, y] in unita' GTADB (x verso est, y verso nord).
2. Open GTA 6 Map (lista di oggetti con "id", "kind", "x", "y"): collezionabili, attivita'...
   Coordinate in "unita' mappa" (quadrato di 1024, y verso il basso), convertite in GTADB.
3. Lista JSON o GeoJSON generico, con i nomi dei campi presi da FIELD_* nel .env.

Piu' file insieme: load_places([...]) li unisce, tutti in coordinate GTADB (tranne il generico).
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path

from .synonyms import category_label

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Fields:
    name: str = "name"
    category: str = "category"
    region: str = "region"
    x: str = "x"
    y: str = "y"
    desc: str = "description"


# Tag GTADB che segnalano dati incerti: li riportiamo all'utente, non li nascondiamo.
FLAG_LABELS = {
    "unconfirmed": "non confermato",
    "demolished": "demolito",
    "closed": "chiuso",
    "construction": "in costruzione",
    "//may-not-exist": "potrebbe non esistere",
}


def _to_float(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f else None  # scarta NaN


def _place(**kw) -> dict:
    base = {
        "id": "", "name": "", "address": "", "category": "", "tags": [],
        "region": "", "areas": [], "desc": "", "x": None, "y": None, "known_name": True,
        "lang": "it",  # lingua di desc: "en" = da tradurre (Open GTA 6 Map)
    }
    base.update(kw)
    return base


def _from_gtadb(raw: dict) -> list[dict]:
    places = []
    for lm in raw["landmarks"]:
        address = (lm.get("inGameAddress") or "").strip()
        parts = [p.strip() for p in address.split(",") if p.strip()]
        tags = [str(t) for t in lm.get("tags") or []]
        coords = lm.get("inGameCoordinates")
        x = y = None
        if isinstance(coords, list) and len(coords) == 2:
            x, y = _to_float(coords[0]), _to_float(coords[1])
            if x is None or y is None:
                x = y = None
        known = bool(parts) and "?" not in address
        flags = [lbl for t, lbl in FLAG_LABELS.items() if t in tags]
        if "enterable" in tags:
            flags.append("visitabile all'interno")
        name = parts[0] if parts else f"Luogo senza nome ({lm.get('id')})"
        places.append(
            _place(
                id=str(lm.get("id", "")),
                name=name,
                address=address or name,
                category=category_label(tags),
                tags=tags,
                # GTADB non ha un campo regione: e' l'ultima parte dell'indirizzo
                region=parts[-1] if len(parts) > 1 else "",
                areas=parts[1:],
                desc=", ".join(flags),
                x=x,
                y=y,
                known_name=known,
            )
        )
    return places


def _from_generic(raw, f: Fields) -> list[dict]:
    items = raw["features"] if isinstance(raw, dict) and "features" in raw else raw
    places = []
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            continue
        props = dict(it.get("properties", it))
        x, y = _to_float(props.get(f.x)), _to_float(props.get(f.y))
        geom = it.get("geometry")
        if (x is None or y is None) and geom and geom.get("type") == "Point":
            x, y = _to_float(geom["coordinates"][0]), _to_float(geom["coordinates"][1])
        if x is None or y is None:
            x = y = None
        name = props.get(f.name)
        if not name:
            continue
        region = str(props.get(f.region) or "")
        places.append(
            _place(
                id=str(props.get("id", i)),
                name=str(name),
                address=", ".join(p for p in (str(name), region) if p),
                category=str(props.get(f.category) or ""),
                tags=[str(props.get(f.category) or "")],
                region=region,
                areas=[region] if region else [],
                desc=str(props.get(f.desc) or ""),
                x=x,
                y=y,
            )
        )
    return places


# Open GTA 6 Map -> GTADB. Ricavata con un fit ai minimi quadrati su 567 luoghi con lo stesso
# nome nei due dataset (scarto mediano ~5 unita' GTADB, circa 10 m): risulta esattamente
# x_gtadb = 32 * (x - 512), y_gtadb = 32 * (512 - y).
OPENMAP_SCALE = 32.0
OPENMAP_CENTER = 512.0

OPENMAP_REGIONS = {
    "vice": "Vice City", "keys": "Leonida Keys", "gellhorn": "Port Gellhorn", "hamlet": "Hamlet",
    "ambrosia": "Ambrosia", "capri": "Capri", "watson": "Watson Bay", "kalaga": "Mount Kalaga",
    "grassrivers": "Grassrivers", "leonard": "Leonard County", "lummox": "Lummox County",
    "mariana": "Mariana County", "kelly": "Kelly County",
}


def openmap_to_gtadb(x: float, y: float) -> tuple[float, float]:
    return OPENMAP_SCALE * (x - OPENMAP_CENTER), OPENMAP_SCALE * (OPENMAP_CENTER - y)


def _is_openmap(raw) -> bool:
    return (isinstance(raw, list) and raw and isinstance(raw[0], dict)
            and {"id", "kind", "x", "y"} <= raw[0].keys())


def _from_openmap(raw: list) -> list[dict]:
    places = []
    for it in raw:
        x, y = _to_float(it.get("x")), _to_float(it.get("y"))
        if x is None or y is None:
            x = y = None
        else:
            x, y = openmap_to_gtadb(x, y)
        kind = str(it.get("kind") or "other")
        areas = [a.strip() for a in str(it.get("area") or "").split(",") if a.strip()]
        region = OPENMAP_REGIONS.get(str(it.get("region") or ""), "")
        if region and region not in areas:
            areas.append(region)
        tags = [f"k:{kind}"]
        desc = str(it.get("description") or "").strip()
        if kind == "other" and it.get("type"):  # senza categoria precisa il tipo e' l'unica info
            desc = f"{it['type']}. {desc}".strip(". ") if desc else str(it["type"])
        name = str(it.get("name") or it.get("type") or kind)
        places.append(
            _place(
                id=str(it.get("id", "")),
                name=name,
                address=", ".join([name] + areas),
                category=category_label(tags),
                tags=tags,
                region=areas[-1] if areas else "",
                areas=areas,
                desc=desc,
                x=x,
                y=y,
                lang="en",
            )
        )
    return places


def load_places(paths, fields: Fields | None = None) -> list[dict]:
    """paths: un percorso, una lista, o una stringa con percorsi separati da virgola."""
    if isinstance(paths, (str, Path)):
        paths = [p.strip() for p in str(paths).split(",") if p.strip()]
    places: list[dict] = []
    for path in paths:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(raw, dict) and isinstance(raw.get("landmarks"), list):
            part, fmt = _from_gtadb(raw), "gtadb"
        elif _is_openmap(raw):
            part, fmt = _from_openmap(raw), "open gta 6 map"
        else:
            part, fmt = _from_generic(raw, fields or Fields()), "generico"
        unknown = sum(1 for p in part if p["x"] is None)
        log.info("Caricati %d luoghi (%s, %d senza posizione) da %s", len(part), fmt, unknown, path)
        places.extend(part)
    return places
