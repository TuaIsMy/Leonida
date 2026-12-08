"""Ricerca deterministica (niente AI): sinonimi, filtri per categoria/regione e "il piu' vicino a X"."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from rapidfuzz import fuzz, process

from .synonyms import CATEGORIES, matches_category, norm, translate_animals

STOPWORDS = set(
    """il lo la i gli le un uno una di a da in con su per tra fra e o ed dove dov'e dove'
    dov e' cosa che come quale quali trovo trova trovare trovami mi puoi puo dimmi mostrami
    c'e ce ci sono se sta stanno si trova trovano posizione luogo luoghi mappa gta gta6 vi
    del della dello dei degli delle al alla allo ai agli alle nel nella nello nei negli nelle
    sul sulla sullo sui sugli sulle l' all' dell' nell' sull' qual'e qual e c'e' cerco cerca
    elenca elencami lista tutti tutte qualche alcuni alcune vicino vicina vicini vicine zona
    posso possiamo voglio vorrei andare andarci serve servirebbe c'e' sai sapresti
    where is are the a an of in and find show me list any some nearby
    quanti quante quanto quanta ne servono servo bisogna totale totali tutto 100 completamento
    completare cento percento platino how many much total for need
    trovare catturare uccidere prendere raccogliere """.split()
)
COUNT_RE = re.compile(r"\b(?:quant[iea]|how many|totale|totali|100|completamento|completare|"
                      r"cento per cento|platino)\b")
# "Leonida" compare in molti indirizzi GTADB ma e' anche il nome dello stato: non e' un filtro utile.
REGION_BLACKLIST = {"leonida"}

NEAR_PATTERNS = [
    # "benzinaio piu' vicino a Vice Regal Hotel", "il negozio di armi vicino al porto"
    re.compile(r"^(?P<target>.*?)\s*\b(?:piu\s+)?vicin[oaie]\s+"
               r"(?:all'|alla|allo|agli|alle|al|ai|ad|da|a)(?:\s+|(?<='))(?P<anchor>.+)$"),
    # "nearest gun store to Vice Regal Hotel"
    re.compile(r"^.*?\b(?:nearest|closest)\s+(?P<target>.+?)\s+(?:to|from)\s+(?P<anchor>.+)$"),
    re.compile(r"^(?P<target>.+?)\s+near\s+(?P<anchor>.+)$"),
]


@dataclass
class Result:
    # "match" | "list" | "nearest" | "anchor_unknown" | "anchor_missing" | "count" | "completion" | "empty"
    kind: str
    items: list[dict] = field(default_factory=list)
    anchor: dict | None = None
    distances: list[float] = field(default_factory=list)  # metri approssimati (o unita' dati)
    category: str | None = None
    region: str | None = None
    total: int = 0  # luoghi che rispettano i filtri (prima del limite)
    positioned: int = 0  # di questi, quanti hanno una posizione (solo per "count")


def _score(query: str, choice: str, **_) -> float:
    """token_set_ratio ("vice regal" trova "Vice Regal Hotel", tollera refusi) moltiplicato
    per la quota di parole della domanda presenti nel nome: cosi' "Hidden Bay Lighthouse"
    non trova un qualsiasi "Lighthouse". (WRatio dava falsi positivi tipo "Ca Ca".)"""
    q_words = query.split()
    if not q_words:
        return 0.0
    c_words = choice.split()
    # soglia 60: "grnad" ~ "grand" vale 60 (l'inversione conta due modifiche)
    found = sum(1 for w in q_words if any(fuzz.ratio(w, c) >= 60 for c in c_words))
    return fuzz.token_set_ratio(query, choice) * found / len(q_words)


def distance(a: dict, b: dict) -> float | None:
    if a["x"] is None or b["x"] is None:
        return None
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


class PlaceIndex:
    def __init__(self, places: list[dict], units_to_metres: float | None = None):
        self.places = places
        self.units_to_metres = units_to_metres
        self.names = [norm(p["name"]) for p in places]
        self.addresses = [norm(p["address"]) for p in places]
        areas: dict[str, str] = {}
        for p in places:
            for a in p["areas"]:
                n = norm(a)
                if len(n) >= 4 and n not in REGION_BLACKLIST:
                    areas.setdefault(n, a)
        self.areas = sorted(areas.items(), key=lambda t: -len(t[0]))
        self.phrases = sorted(
            {(norm(ph), k) for k, c in CATEGORIES.items() for ph in c["phrases"]},
            key=lambda t: -len(t[0]),
        )

    # ---------- parsing ----------
    @staticmethod
    def _take(text: str, phrase: str) -> tuple[bool, str]:
        pat = re.compile(rf"(?:(?<=\s)|^)(?:\w+')?{re.escape(phrase)}(?=\s|$)")
        if pat.search(text):
            return True, " ".join(pat.sub(" ", text, count=1).split())
        return False, text

    def parse(self, text: str) -> tuple[list[str], str | None, str | None, str | None]:
        """Restituisce (parole libere, chiave categoria, frase di categoria, regione)."""
        t = norm(text)
        region = None
        for n, orig in self.areas:
            found, t2 = self._take(t, n)
            if found:
                region, t = orig, t2
                break
        category = phrase = None
        for ph, key in self.phrases:
            found, t2 = self._take(t, ph)
            if found:
                category, phrase, t = key, ph, t2
                break
        words = translate_animals([w for w in t.split() if w not in STOPWORDS and w.strip("'")])
        return words, category, phrase, region

    def _resolve(self, words, category, phrase, region, limit, cutoff=75) -> tuple[list[int], int, str | None]:
        """Applica il testo libero. Ritorna (indici, totale, categoria usata come filtro).

        1. Categoria + parole ("caccia pantere"): cerca le parole in nome, descrizione e zona
           dei luoghi di quella categoria.
        2. Altrimenti il testo e' un nome: la parola di categoria torna nel testo e non filtra
           ("Vice Regal Hotel" si cerca per intero; un luogo con tag mancante non si perde)."""
        if category:
            idx = self._words_in(words, self._filtered(category, region))
            if idx:
                return idx[:limit], len(idx), category
        text = " ".join(words + ([phrase] if phrase else []))
        hits = self._fuzzy(text, self._filtered(None, region), limit, cutoff)
        return hits, len(hits), None

    def _words_in(self, words: list[str], idx: list[int]) -> list[int]:
        out = []
        for i in idx:
            p = self.places[i]
            hay = norm(f"{p['name']} {p['desc']} {p['address']}").split()
            # soglia 90: con 85 "panther" ~ "another" (85,7) faceva passare una lince
            if all(any(h.startswith(w) or (len(w) > 4 and fuzz.ratio(w, h) >= 90) for h in hay)
                   for w in words):
                out.append(i)
        # prima chi ha le parole nel nome ("Vice Regal Hotel" prima di "Top Fun Drones - Vice Regal Hotel")
        text = " ".join(words)
        return sorted(self._sorted(out), key=lambda i: (-_score(text, self.names[i]),
                                                        -fuzz.QRatio(text, self.names[i])))

    def _sorted(self, idx: list[int]) -> list[int]:
        return sorted(idx, key=lambda i: (not self.places[i]["known_name"], self.places[i]["x"] is None,
                                          self.places[i]["name"].lower()))

    # ---------- filtri ----------
    def _filtered(self, category: str | None, region: str | None) -> list[int]:
        idx = range(len(self.places))
        if region:
            r = norm(region)
            idx = [i for i in idx if r in (norm(a) for a in self.places[i]["areas"])]
        if category:
            idx = [i for i in idx if matches_category(self.places[i], category)]
        return list(idx)

    def _fuzzy(self, text: str, idx: list[int], limit: int, cutoff: float) -> list[int]:
        if not idx:
            return []
        choices = {i: self.names[i] for i in idx}
        hits = process.extract(text, choices, scorer=_score,
                               limit=max(limit * 10, 50), score_cutoff=cutoff)
        # a parita': nome piu' simile per intero, poi nomi noti (GTADB usa "?" per i nomi incerti)
        hits.sort(key=lambda h: (-h[1], -fuzz.QRatio(text, h[0]), not self.places[h[2]]["known_name"]))
        return [h[2] for h in hits[:limit]]

    # ---------- API ----------
    def search(self, query: str, limit: int = 5) -> Result:
        nq = norm(query)
        for pat in NEAR_PATTERNS:
            m = pat.match(nq)
            if m and m.group("anchor").strip():
                return self._nearest(m.group("target"), m.group("anchor"), limit)

        words, category, phrase, region = self.parse(query)
        if COUNT_RE.search(nq):
            if not (category or region or words):
                return Result("completion")
            idx = self._filtered(category, region)
            if words and category:
                idx = self._words_in(words, idx)
            return Result("count", category=category, region=region, total=len(idx),
                          positioned=sum(1 for i in idx if self.places[i]["x"] is not None))
        if words:
            hits, total, used = self._resolve(words, category, phrase, region, limit)
            # nome specifico non trovato: meglio "non trovato" che una lista non richiesta
            kind = ("list" if total > len(hits) else "match") if hits else "empty"
            return Result(kind, [self.places[i] for i in hits], category=used, region=region, total=total)
        if not (category or region):
            return Result("empty")
        idx = self._sorted(self._filtered(category, region))
        return Result("list", [self.places[i] for i in idx[:limit]],
                      category=category, region=region, total=len(idx))

    def _nearest(self, target: str, anchor_text: str, limit: int) -> Result:
        a_words, a_cat, a_phrase, a_reg = self.parse(anchor_text)
        if a_words:
            hits, _, _ = self._resolve(a_words, a_cat, a_phrase, a_reg, 1, cutoff=70)
        elif a_cat:
            # es. "vicino all'aeroporto di Vice City": primo luogo di quella categoria/zona con
            # posizione e nome noti. La risposta dice sempre quale punto di partenza ha usato.
            hits = [i for i in self._filtered(a_cat, a_reg)
                    if self.places[i]["x"] is not None and self.places[i]["known_name"]][:1]
        else:
            hits = []
        if not hits:
            hits = self._fuzzy(norm(anchor_text), list(range(len(self.places))), 1, cutoff=70)
        if not hits:
            return Result("anchor_missing")
        anchor = self.places[hits[0]]
        words, category, phrase, region = self.parse(target)
        if anchor["x"] is None:
            return Result("anchor_unknown", anchor=anchor, category=category, region=region)
        if not (words or category or region):
            return Result("anchor_missing", anchor=anchor)
        pos = {i for i in range(len(self.places)) if self.places[i]["x"] is not None}
        pos.discard(hits[0])
        if words and category:
            idx = [i for i in self._words_in(words, self._filtered(category, region)) if i in pos]
            if not idx:  # le parole erano un nome
                idx = [i for i in self._fuzzy(" ".join(words + [phrase]), sorted(pos), 50, 75)]
                category = None
        elif words:
            idx = self._fuzzy(" ".join(words), [i for i in self._filtered(None, region) if i in pos], 50, 75)
        else:
            idx = [i for i in self._filtered(category, region) if i in pos]
        idx.sort(key=lambda i: distance(anchor, self.places[i]))
        items = [self.places[i] for i in idx[:limit]]
        k = self.units_to_metres or 1.0
        return Result("nearest", items, anchor=anchor,
                      distances=[distance(anchor, p) * k for p in items],
                      category=category, region=region, total=len(idx))


def describe(p: dict) -> str:
    """Riga sintetica per il prompt dell'AI e per la risposta senza AI."""
    pos = "posizione sconosciuta" if p["x"] is None else "posizione approssimativa nota"
    bits = [p["address"]]
    if p["category"]:
        bits.append(p["category"])
    bits.append(pos)
    if p["desc"]:
        d = p["desc"]
        bits.append(d if len(d) <= 160 else d[:157] + "...")  # il contesto dell'AI e' piccolo
    if not p["known_name"]:
        bits.append("nome incerto")
    return " | ".join(bits)


def format_result(res: Result, units: str = "m", completion=None) -> list[str]:
    """Righe di contesto (corte: con num_ctx 2048 il prompt deve restare piccolo).
    completion: oggetto leonida.completion.Completion, per le domande sul 100%."""
    from .synonyms import CATEGORIES as C

    lines = []
    cat = C[res.category]["label"] if res.category else None
    if res.kind == "completion":
        if completion:
            lines += completion.overview()
            lines.append(f"Fonte: {completion.source}.")
        else:
            lines.append("Dati sul completamento al 100% non disponibili (manca COMPLETION_FILE).")
    elif res.kind == "count":
        filt = ", ".join(x for x in (cat, res.region) if x) or "tutti"
        lines.append(f"Nei dati della community ({filt}): {res.total} punti, "
                     f"di cui {res.positioned} con posizione nota. I dati possono essere incompleti.")
        extra = completion.for_category(res.category) if completion else []
        if extra and not res.region:
            lines += [f"Secondo {completion.source}: {e}." for e in extra]
    elif res.kind == "nearest":
        lines.append(f"Punto di partenza: {describe(res.anchor)}")
        lines.append(f"Luoghi in ordine di distanza ({cat or 'filtro'}, solo con posizione nota, in linea d'aria):")
        for n, (p, d) in enumerate(zip(res.items, res.distances), 1):
            tag = " <- IL PIU' VICINO" if n == 1 else ""
            lines.append(f"{n}. {describe(p)} | circa {_fmt_dist(d, units)}{tag}")
        if not res.items:
            lines.append("- nessuno con posizione nota")
    elif res.kind == "anchor_unknown":
        lines.append(f"Punto di partenza: {describe(res.anchor)}")
        lines.append("Impossibile calcolare distanze: la posizione del punto di partenza e' sconosciuta.")
    elif res.kind == "anchor_missing":
        lines.append("Punto di partenza non trovato nei dati.")
    elif res.kind in ("match", "list"):
        filt = ", ".join(x for x in (cat, res.region) if x)
        if res.kind == "list":
            lines.append(f"Trovati {res.total} luoghi ({filt}); primi {len(res.items)}:")
        for p in res.items:
            lines.append(f"- {describe(p)}")
    return lines


def format_list_for_user(res: Result) -> str:
    """Elenco leggibile in chat, senza AI (i modelli piccoli saltano voci nelle liste lunghe)."""
    from .synonyms import CATEGORIES as C

    filt = ", ".join(x for x in ((C[res.category]["label"] if res.category else None), res.region) if x)
    head = f"Trovati {res.total}" + (f" ({filt})" if filt else "") + ":"
    if res.total > len(res.items):
        head = head[:-1] + f", ecco i primi {len(res.items)}:"
    out = [head]
    for p in res.items:
        zone = ", ".join(a for a in p["areas"] if a not in p["name"])
        bits = [p["name"]] + ([zone] if zone else [])
        desc = p["desc"]
        if desc.startswith(p["name"]):
            desc = desc[len(p["name"]):].strip()
        line = "• " + " - ".join(bits)
        if desc:
            line += f": {desc if len(desc) <= 160 else desc[:157] + '...'}"
        if p["x"] is None:
            line += " (posizione sconosciuta)"
        if not p["known_name"]:
            line += " (nome incerto)"
        out.append(line)
    if res.total > len(res.items):
        out.append("Per restringere aggiungi una zona (es. \"a Vice City\") o chiedi \"il piu' vicino a ...\".")
    out.append("Posizioni approssimative della community.")
    return "\n".join(out)


def _fmt_dist(d: float, units: str) -> str:
    if units == "m":
        return f"{d / 1000:.1f} km" if d >= 1000 else f"{round(d, -1):.0f} m"
    return f"{d:.0f} unita'"
