"""Traduce in anticipo tutte le descrizioni inglesi e le salva nella cache.

Uso:  python scripts/translate_descriptions.py              (modello: TRANSLATE_MODEL o OLLAMA_MODEL)
      python scripts/translate_descriptions.py gemma3:12b   (consigliato sul PC)
      python scripts/translate_descriptions.py --limit 50   (prova su pochi testi)

Si puo' interrompere con Ctrl+C e rilanciare: riparte da dove era arrivato.
Poi copia data/translations-it.json sul MacBook: li' il bot usa la cache senza tradurre.
"""
import argparse
import asyncio
import os
import sys
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
load_dotenv()

from leonida.data import load_places  # noqa: E402
from leonida.translate import Translator  # noqa: E402


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("model", nargs="?", default=os.getenv("TRANSLATE_MODEL") or os.getenv("OLLAMA_MODEL", "gemma3:4b"))
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    places = load_places(os.getenv("DATA_FILE", "data/opengta6-locations.json"))
    tr = Translator(os.getenv("TRANSLATIONS_FILE", "data/translations-it.json"),
                    os.getenv("OLLAMA_URL", "http://localhost:11434"), args.model)
    texts = list(dict.fromkeys(p["desc"].strip() for p in places if p.get("lang") == "en" and p["desc"].strip()))
    todo = [t for t in texts if t not in tr.cache]
    print(f"Modello {args.model}: {len(texts)} testi, {len(texts) - len(todo)} gia' tradotti, {len(todo)} da fare")
    if args.limit:
        todo = todo[: args.limit]
    start, failed = time.time(), 0
    async with httpx.AsyncClient(timeout=180) as client:
        try:
            for n, t in enumerate(todo, 1):
                if await tr.translate_one(client, t) is None:
                    failed += 1
                if n % 25 == 0 or n == len(todo):
                    tr.save()
                    eta = (time.time() - start) / n * (len(todo) - n)
                    print(f"{n}/{len(todo)}  scartate {failed}  mancano ~{eta / 60:.0f} min", flush=True)
        finally:
            tr.save()
    print(f"Fatto: {len(tr.cache)} traduzioni in cache, {failed} scartate (restano in inglese).")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
