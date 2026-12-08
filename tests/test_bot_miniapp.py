"""Bot senza Telegram vero: import di bot.py con variabili d'ambiente e Update finti (vedi CLAUDE.md)."""
import asyncio
import importlib
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from leonida.miniapp_export import miniapp_link

FIX = Path(__file__).parent / "fixtures"
URL = "https://example.test/Leonida/"


def _load_bot(monkeypatch, tmp_path, miniapp_url):
    img = tmp_path / "map.jpg"
    Image.new("RGB", (1000, 1000), "white").save(img)
    env = {"TELEGRAM_TOKEN": "x", "ALLOWED_USER_IDS": "", "USE_LLM": "0", "LOG_FILE": "",
           "DATA_FILE": str(FIX / "gtadb_mini.json"), "COMPLETION_FILE": "", "TRANSLATIONS_FILE": "",
           "TRANSLATE_LIVE": "0", "MAP_IMAGE": str(img), "COORDS_MODE": "gtadb",
           "MAP_BOUNDS": "-16000,4000,-8000,12000", "MINIAPP_URL": miniapp_url}
    for k, v in env.items():
        monkeypatch.setenv(k, v)  # il .env reale non sovrascrive variabili gia' presenti
    sys.modules.pop("bot", None)
    return importlib.import_module("bot")


class FakeMessage:
    def __init__(self, text):
        self.text = text
        self.texts, self.photos = [], []

    async def reply_text(self, text, **kw):
        self.texts.append((text, kw))

    async def reply_photo(self, photo, **kw):
        self.photos.append(kw)


def _update(text):
    msg = FakeMessage(text)
    upd = SimpleNamespace(message=msg, effective_user=SimpleNamespace(id=1), effective_chat=SimpleNamespace(id=1))

    async def _noop(*a, **k):
        return None

    ctx = SimpleNamespace(bot=SimpleNamespace(send_chat_action=_noop))
    return upd, ctx, msg


def test_photo_has_open_in_map_button(monkeypatch, tmp_path):
    bot = _load_bot(monkeypatch, tmp_path, URL)
    upd, ctx, msg = _update("dov'e' il Test Grand Hotel?")
    asyncio.run(bot.handle_text(upd, ctx))
    assert len(msg.photos) == 1
    button = msg.photos[0]["reply_markup"].inline_keyboard[0][0]
    assert button.web_app.url == miniapp_link(URL, "L1")


def test_no_button_without_url(monkeypatch, tmp_path):
    bot = _load_bot(monkeypatch, tmp_path, "")
    upd, ctx, msg = _update("dov'e' il Test Grand Hotel?")
    asyncio.run(bot.handle_text(upd, ctx))
    assert len(msg.photos) == 1 and msg.photos[0].get("reply_markup") is None


def test_mappa_command(monkeypatch, tmp_path):
    bot = _load_bot(monkeypatch, tmp_path, URL)
    upd, ctx, msg = _update("/mappa")
    asyncio.run(bot.mappa(upd, ctx))
    assert msg.texts[0][1]["reply_markup"].inline_keyboard[0][0].web_app.url == URL


def test_mappa_command_without_url(monkeypatch, tmp_path):
    bot = _load_bot(monkeypatch, tmp_path, "")
    upd, ctx, msg = _update("/mappa")
    asyncio.run(bot.mappa(upd, ctx))
    assert "MINIAPP_URL" in msg.texts[0][0] and msg.texts[0][1].get("reply_markup") is None


@pytest.fixture(autouse=True)
def _cleanup():
    yield
    sys.modules.pop("bot", None)
