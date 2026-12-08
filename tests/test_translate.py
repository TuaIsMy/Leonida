import asyncio
import json

import httpx

from leonida.translate import Translator, valid


def test_valid_rejects_bad_outputs():
    assert valid("Code: 8880", "Codice: 8880")
    assert not valid("Code: 8880", "Codice: 888")  # numero perso
    assert not valid("Hello", "")
    assert not valid("Hello", "Ecco la traduzione: Ciao")
    assert not valid("Hi", "x" * 200)


def test_cache_apply_and_save(tmp_path):
    cache = tmp_path / "tr.json"
    cache.write_text(json.dumps({"In the water.": "Nell'acqua."}), encoding="utf-8")
    tr = Translator(cache, live=False)
    p = {"name": "Albino Alligator", "desc": "In the water.", "lang": "en"}
    assert tr.apply(p)["desc"] == "Nell'acqua."
    assert p["desc"] == "In the water."  # l'originale non cambia
    assert tr.apply({"desc": "non confermato", "lang": "it"})["desc"] == "non confermato"
    assert tr.apply({"desc": "Not cached", "lang": "en"})["desc"] == "Not cached"


def test_live_translation_with_fake_ollama(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        text = body["messages"][-1]["content"]
        out = {"Spawns at night.": "Compare di notte.", "Code 12": "Ecco: codice 12"}[text]
        return httpx.Response(200, json={"message": {"content": out}})

    tr = Translator(tmp_path / "tr.json", "http://ollama.test", "fake")

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
            assert await tr.translate_one(c, "Spawns at night.") == "Compare di notte."
            assert await tr.translate_one(c, "Code 12") is None  # scartata, resta in inglese
        tr.save()

    asyncio.run(run())
    saved = json.loads((tmp_path / "tr.json").read_text(encoding="utf-8"))
    assert saved == {"Spawns at night.": "Compare di notte."}
