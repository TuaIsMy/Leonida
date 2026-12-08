"""Traduzione in italiano delle descrizioni inglesi, con cache su disco.

Ogni testo si traduce una sola volta (con Ollama) e si salva in un file JSON. Conviene
riempire la cache in anticipo sul PC con un modello grande (scripts/translate_descriptions.py):
poi il bot, anche sul MacBook, legge solo la cache e resta veloce.
"""
from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path

import httpx

log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "Sei un traduttore. Traduci in italiano il testo che ricevi, preso da una guida al videogioco "
    "GTA 6. Rispondi SOLO con la traduzione, senza note, virgolette o spiegazioni. "
    "Non tradurre nomi propri di luoghi, persone, negozi, armi, veicoli, carte e marchi "
    "(es. Leonida, Vice City, Grassrivers, Shrewsbury SM-69, Bret Vogel, WAiNK). "
    "Mantieni identici numeri, codici, orari e prezzi. "
    "Glossario: panther = pantera, bobcat = lince rossa, boar / hog = cinghiale, "
    "turkey = tacchino, deer = cervo, buck = cervo maschio, doe = cerva, fox = volpe, "
    "bear = orso, alligator = alligatore, crocodile = coccodrillo, flamingo = fenicottero, "
    "safe = cassaforte, spawn = compare, den = tana, hotspot = punto di pesca, "
    "pelt = pelliccia, pristine = perfetta, stunt jump = salto acrobatico, "
    "collectible = collezionabile, meteorite fragment = frammento di meteorite."
)

_NUM = re.compile(r"\d+")


def valid(src: str, out: str) -> bool:
    """Scarta risposte vuote, troppo lunghe, con commenti o che perdono numeri/codici."""
    if not out or len(out) > 3 * len(src) + 60:
        return False
    if out.lower().startswith(("ecco", "traduzione", "here is", "sure")):
        return False
    return sorted(_NUM.findall(src)) == sorted(_NUM.findall(out))


class Translator:
    def __init__(self, cache_path: str | Path | None, ollama_url: str = "", model: str = "",
                 live: bool = True, num_ctx: int = 1024):
        self.path = Path(cache_path) if cache_path else None
        self.url, self.model, self.live, self.num_ctx = ollama_url, model, live, num_ctx
        self.cache: dict[str, str] = {}
        self._dirty = 0
        if self.path and self.path.exists():
            self.cache = json.loads(self.path.read_text(encoding="utf-8"))
            log.info("Traduzioni in cache: %d", len(self.cache))

    def get(self, text: str) -> str | None:
        return self.cache.get(text.strip())

    async def translate_one(self, client: httpx.AsyncClient, text: str) -> str | None:
        text = text.strip()
        if not text:
            return None
        if text in self.cache:
            return self.cache[text]
        r = await client.post(f"{self.url}/api/chat", json={
            "model": self.model, "stream": False, "keep_alive": "10m",
            "options": {"temperature": 0, "num_ctx": self.num_ctx, "num_predict": 400},
            "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                         {"role": "user", "content": text}],
        })
        r.raise_for_status()
        out = " ".join(r.json()["message"]["content"].split()).strip('"“” ')
        if not valid(text, out):
            log.warning("Traduzione scartata: %r -> %r", text[:60], out[:60])
            return None
        self.cache[text] = out
        self._dirty += 1
        return out

    async def ensure(self, texts: list[str], timeout: float = 60) -> None:
        """Traduce i testi che mancano in cache (se live). Gli errori non bloccano il bot."""
        missing = [t for t in dict.fromkeys(t.strip() for t in texts) if t and t not in self.cache]
        if not missing or not self.live or not self.model:
            return
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                for t in missing:
                    await self.translate_one(client, t)
        except Exception:
            log.exception("Traduzione non riuscita, resto in inglese")
        self.save()

    def save(self) -> None:
        if not self.path or not self._dirty:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.cache, ensure_ascii=False, indent=0), encoding="utf-8")
        os.replace(tmp, self.path)  # scrittura atomica: un crash non rovina la cache
        self._dirty = 0

    def apply(self, place: dict | None) -> dict | None:
        """Copia del luogo con la descrizione tradotta, se disponibile."""
        if not place or place.get("lang") != "en" or not place.get("desc"):
            return place
        it = self.get(place["desc"])
        return {**place, "desc": it, "lang": "it"} if it else place
