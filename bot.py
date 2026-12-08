"""Bot Telegram per la mappa di Leonida (GTA 6) con AI locale via Ollama.

Idea: la ricerca nel dataset e' deterministica (rapidfuzz, cartella leonida/). L'AI riceve
solo i risultati trovati e li riformula in italiano. Cosi' funziona anche con modelli
piccoli (3B) su un MacBook M1 con 8 GB e l'AI non inventa luoghi.
"""
import logging
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, MenuButtonWebApp, Update, WebAppInfo
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from leonida.completion import Completion
from leonida.data import Fields, load_places
from leonida.mapimg import GTADB_BOUNDS, render_map
from leonida.miniapp_export import miniapp_link
from leonida.search import PlaceIndex, Result, format_list_for_user, format_result
from leonida.sources import SOURCES
from leonida.translate import Translator

load_dotenv()
# LOG_FILE serve quando il bot gira senza console (pythonw, avvio automatico di Windows)
_log_file = os.getenv("LOG_FILE", "")
if _log_file:
    from logging.handlers import RotatingFileHandler

    Path(_log_file).parent.mkdir(parents=True, exist_ok=True)
    _handlers = [RotatingFileHandler(_log_file, maxBytes=1_000_000, backupCount=3, encoding="utf-8")]
else:
    _handlers = None
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=_handlers)
logging.getLogger("httpx").setLevel(logging.WARNING)  # non loggare l'URL col token
log = logging.getLogger("leonida-bot")

# ---------- Configurazione (tutto da .env, cosi' PC e M1 usano lo stesso codice) ----------
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "2048"))  # basso = meno RAM
KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE", "10m")  # quanto resta il modello in memoria
USE_LLM = os.getenv("USE_LLM", "1") != "0"  # 0 = risposte solo deterministiche
# Modelli con "ragionamento" (qwen3, qwen3.5): OLLAMA_THINK=0 li fa rispondere subito.
# Vuoto = non inviare il parametro (alcuni modelli lo rifiutano).
THINK = {"0": False, "1": True}.get(os.getenv("OLLAMA_THINK", ""))
# piu' file separati da virgola: luoghi GTADB + collezionabili/attivita' Open GTA 6 Map
DATA_FILE = os.getenv("DATA_FILE", "data/places.sample.json")
COMPLETION_FILE = os.getenv("COMPLETION_FILE", "")  # soglie per il 100% (GTA6Maps)
# Traduzione delle descrizioni inglesi: cache su file + traduzione al volo di quelle mancanti
TRANSLATIONS_FILE = os.getenv("TRANSLATIONS_FILE", "data/translations-it.json")
TRANSLATE_LIVE = os.getenv("TRANSLATE_LIVE", "1") != "0"  # 0 = usa solo la cache (es. sull'M1)
TRANSLATE_MODEL = os.getenv("TRANSLATE_MODEL", "")  # vuoto = stesso modello di OLLAMA_MODEL
MAP_IMAGE = os.getenv("MAP_IMAGE", "")  # percorso immagine mappa, opzionale
# gtadb = unita' GTADB (dati Atlas) | normalized = 0-1 | pixels = pixel dell'immagine
COORDS_MODE = os.getenv("COORDS_MODE", "normalized")
MAP_BOUNDS = tuple(float(v) for v in os.getenv("MAP_BOUNDS", ",".join(map(str, GTADB_BOUNDS))).split(","))
MAP_CROP = int(os.getenv("MAP_CROP", "800"))  # lato del ritaglio in pixel della mappa
# Mini App (pagina su GitHub Pages, vedi README). Vuoto = niente /mappa ne' bottoni.
MINIAPP_URL = os.getenv("MINIAPP_URL", "").strip()
ALLOWED = {int(x) for x in os.getenv("ALLOWED_USER_IDS", "").split(",") if x.strip()}

# Nomi dei campi per dataset generici (il formato GTADB/Atlas e' riconosciuto da solo)
FIELDS = Fields(
    name=os.getenv("FIELD_NAME", "name"),
    category=os.getenv("FIELD_CATEGORY", "category"),
    region=os.getenv("FIELD_REGION", "region"),
    x=os.getenv("FIELD_X", "x"),
    y=os.getenv("FIELD_Y", "y"),
    desc=os.getenv("FIELD_DESC", "description"),
)

SYSTEM_PROMPT = (
    "Sei un assistente per la mappa di Leonida di GTA 6. Rispondi in italiano, "
    "breve e diretto. Usa SOLO i dati forniti. Se i dati non rispondono alla domanda, dillo. "
    "Se un luogo ha 'posizione sconosciuta', scrivi che la posizione e' sconosciuta. "
    "Non inventare luoghi, coordinate, distanze o fatti. Mantieni l'ordine dei dati: "
    "se c'e' un elenco per distanza, il primo e' il piu' vicino; riporta le distanze "
    "e ricorda che sono approssimative. Se qualche descrizione e' in inglese traducila in "
    "italiano, ma lascia invariati i nomi propri."
)

PLACES = load_places(DATA_FILE, FIELDS)
INDEX = PlaceIndex(PLACES, units_to_metres=2.0 if COORDS_MODE == "gtadb" else None)
COMPLETION = Completion.load(COMPLETION_FILE)
TRANSLATOR = Translator(TRANSLATIONS_FILE, OLLAMA_URL, TRANSLATE_MODEL or MODEL, live=TRANSLATE_LIVE and USE_LLM)
# Risposte solo deterministiche: niente da riformulare, numeri che l'AI potrebbe alterare,
# o elenchi (i modelli da 3-4B saltano voci e lasciano le descrizioni in inglese).
NO_LLM = {"empty", "anchor_missing", "count", "completion", "list"}
UNITS = "m" if COORDS_MODE == "gtadb" else "unita"


# ---------- AI locale ----------
async def ask_llm(question: str, context_lines: list[str]) -> str:
    payload = {
        "model": MODEL,
        "stream": False,
        "keep_alive": KEEP_ALIVE,
        "options": {"num_ctx": NUM_CTX, "temperature": 0.2, "num_predict": 300},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Dati:\n" + "\n".join(context_lines) + f"\n\nDomanda: {question}"},
        ],
    }
    if THINK is not None:
        payload["think"] = THINK
    async with httpx.AsyncClient(timeout=180) as client:
        r = await client.post(f"{OLLAMA_URL}/api/chat", json=payload)
        r.raise_for_status()
        return r.json()["message"]["content"].strip()


def plain_answer(res: Result, lines: list[str]) -> str:
    """Risposta senza AI: usata se Ollama e' spento, se USE_LLM=0 o se non c'e' nulla da riformulare."""
    if res.kind == "empty":
        return ("Non ho trovato nulla nei dati. Prova con il nome del luogo, una categoria "
                "(es. \"negozio di armi\", \"benzinaio\") o una zona (es. \"a Vice City\").")
    if res.kind == "anchor_missing":
        return ("Non ho capito rispetto a quale luogo cercare. Esempio: "
                "\"il benzinaio piu' vicino a Vice Regal Hotel\".")
    if res.kind == "list" or (res.kind == "match" and len(res.items) > 1):
        return format_list_for_user(res)
    return "\n".join(lines)


# ---------- Telegram ----------
def allowed(update: Update) -> bool:
    return not ALLOWED or bool(update.effective_user and update.effective_user.id in ALLOWED)


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not allowed(update):
        return
    await update.message.reply_text(
        "Ciao! Chiedimi un luogo di Leonida, per esempio:\n"
        "- dov'e' il Vice Regal Hotel?\n"
        "- negozio di armi a Vice City\n"
        "- il benzinaio piu' vicino a Vice Regal Hotel\n"
        "- quanti fenicotteri ci sono?\n"
        "- il fenicottero piu' vicino al Vice Regal Hotel\n"
        "- caccia pantere / gare a Mount Kalaga\n"
        "/completamento per le soglie del 100%, /fonti per le fonti dei dati.\n"
        + ("/mappa apre la mappa interattiva (filtri e collezionabili trovati).\n" if MINIAPP_URL else "")
        + f"Il tuo ID Telegram e': {update.effective_user.id}"
    )


def map_button(text: str, place_id: str | None = None) -> InlineKeyboardMarkup | None:
    if not MINIAPP_URL:
        return None
    return InlineKeyboardMarkup([[InlineKeyboardButton(text, web_app=WebAppInfo(miniapp_link(MINIAPP_URL, place_id)))]])


async def mappa(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not allowed(update):
        return
    if not MINIAPP_URL:
        await update.message.reply_text("Mappa non configurata: metti l'indirizzo della pagina in MINIAPP_URL nel .env.")
        return
    await update.message.reply_text("Mappa di Leonida: filtri, ricerca e collezionabili trovati.",
                                    reply_markup=map_button("Apri la mappa"))


async def fonti(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if allowed(update):
        await update.message.reply_text(SOURCES)


async def translate_result(res: Result) -> None:
    """Sostituisce le descrizioni inglesi con quelle italiane (cache, poi Ollama se manca)."""
    shown = [p for p in res.items + [res.anchor] if p and p.get("lang") == "en" and p.get("desc")]
    await TRANSLATOR.ensure([p["desc"] for p in shown])
    res.items = [TRANSLATOR.apply(p) for p in res.items]
    res.anchor = TRANSLATOR.apply(res.anchor)


async def completamento(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if allowed(update):
        await update.message.reply_text("\n".join(format_result(Result("completion"), UNITS, COMPLETION)))


async def handle_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not allowed(update):
        return
    q = update.message.text
    await ctx.bot.send_chat_action(update.effective_chat.id, "typing")
    res = INDEX.search(q)
    await translate_result(res)
    lines = format_result(res, UNITS, COMPLETION)
    answer = plain_answer(res, lines)
    if USE_LLM and res.kind not in NO_LLM and not (res.kind == "match" and len(res.items) > 1):
        try:
            answer = await ask_llm(q, lines)
        except Exception:
            log.exception("Errore Ollama, rispondo senza AI")
            answer = "(AI locale non raggiungibile, ecco i dati grezzi)\n" + answer
    await update.message.reply_text(answer)

    target = res.items[0] if res.items else res.anchor
    if target:
        img = render_map(target, MAP_IMAGE, COORDS_MODE, MAP_BOUNDS, crop=MAP_CROP)
        if img:
            await update.message.reply_photo(img, caption=f"{target['name']} (posizione approssimativa)",
                                             reply_markup=map_button("Apri nella mappa", target.get("id")))


async def set_menu_button(app) -> None:
    """Bottone "Mappa" accanto al campo di testo (solo se MINIAPP_URL e' impostato)."""
    if MINIAPP_URL:
        await app.bot.set_chat_menu_button(menu_button=MenuButtonWebApp("Mappa", WebAppInfo(MINIAPP_URL)))


def main():
    token = os.environ.get("TELEGRAM_TOKEN", "")
    if not token or token.startswith("INSERISCI"):
        raise SystemExit("Manca TELEGRAM_TOKEN nel file .env")
    app = ApplicationBuilder().token(token).post_init(set_menu_button).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("fonti", fonti))
    app.add_handler(CommandHandler("completamento", completamento))
    app.add_handler(CommandHandler("mappa", mappa))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    log.info("Bot avviato (modello: %s, luoghi: %d)", MODEL, len(PLACES))
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
