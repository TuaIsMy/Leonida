"""Prova il modello Ollama del .env su domande tipiche e misura token, tempi e memoria.

Uso:  python scripts/check_llm.py                 (usa OLLAMA_MODEL e OLLAMA_NUM_CTX del .env)
      python scripts/check_llm.py gemma3:4b       (prova un altro modello)
Utile anche sul MacBook M1 per vedere se il modello sta negli 8 GB.
"""
import asyncio
import os
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
if len(sys.argv) > 1:
    os.environ["OLLAMA_MODEL"] = sys.argv[1]
os.environ.setdefault("USE_LLM", "1")

import bot  # noqa: E402  (carica .env, dati e indice)

QUESTIONS = [
    "dov'è il Vice Regal Hotel?",
    "negozio di armi a Vice City",
    "il benzinaio più vicino al Vice Regal Hotel",
    "ospedale",
    "dov'è Hidden Bay Lighthouse?",
]


async def main():
    async with httpx.AsyncClient(timeout=300) as c:
        print(f"Modello: {bot.MODEL}  num_ctx: {bot.NUM_CTX}  luoghi: {len(bot.PLACES)}\n")
        for q in QUESTIONS:
            res = bot.INDEX.search(q)
            lines = bot.format_result(res, bot.UNITS, bot.COMPLETION)
            if res.kind in bot.NO_LLM:
                print(f"> {q}\n  [senza AI] {bot.plain_answer(res, lines)}\n")
                continue
            payload = {
                "model": bot.MODEL, "stream": False, "keep_alive": "5m",
                "options": {"num_ctx": bot.NUM_CTX, "temperature": 0.2, "num_predict": 300},
                "messages": [
                    {"role": "system", "content": bot.SYSTEM_PROMPT},
                    {"role": "user", "content": "Dati:\n" + "\n".join(lines) + f"\n\nDomanda: {q}"},
                ],
            }
            if bot.THINK is not None:
                payload["think"] = bot.THINK
            t = time.perf_counter()
            r = (await c.post(f"{bot.OLLAMA_URL}/api/chat", json=payload)).json()
            dt = time.perf_counter() - t
            print(f"> {q}\n  token prompt: {r.get('prompt_eval_count')}  risposta: {r.get('eval_count')}  "
                  f"tempo: {dt:.1f}s\n  {r['message']['content'].strip()}\n")
        ps = (await c.get(f"{bot.OLLAMA_URL}/api/ps")).json()
        for m in ps.get("models", []):
            print(f"In memoria: {m['name']}  totale {m['size'] / 1e9:.2f} GB  "
                  f"(in VRAM {m.get('size_vram', 0) / 1e9:.2f} GB)  contesto {m.get('context_length')}")


asyncio.run(main())
