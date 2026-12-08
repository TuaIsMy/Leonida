"""Collezionabili, caccia, gare (formato Open GTA 6 Map) e soglie per il 100%."""
from pathlib import Path

import pytest

from leonida.completion import Completion
from leonida.data import load_places, openmap_to_gtadb
from leonida.search import PlaceIndex, Result, format_result

FIX = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture
def merged():
    places = load_places([FIX / "gtadb_mini.json", FIX / "openmap_mini.json"])
    return PlaceIndex(places, units_to_metres=2.0)


@pytest.fixture
def completion():
    return Completion.load(FIX / "completion_mini.json")


def names(res):
    return [p["name"] for p in res.items]


def test_openmap_conversion():
    # trasformazione ricavata dal fit: centro del quadrato 1024 = origine GTADB, 32 unita' per unita'
    assert openmap_to_gtadb(512, 512) == (0, 0)
    assert openmap_to_gtadb(547, 416) == (1120, 3072)  # vicino al "Test Grand Hotel" (1000, 3000)


def test_openmap_loader():
    p = load_places(FIX / "openmap_mini.json")
    assert len(p) == 7
    fl = p[0]
    assert fl["tags"] == ["k:flamingo"] and fl["category"] == "fenicottero della cocaina"
    assert "Vice City" in fl["areas"]
    assert p[6]["x"] is None  # posizione sconosciuta resta sconosciuta


def test_comma_separated_paths():
    p = load_places(f"{FIX / 'gtadb_mini.json'},{FIX / 'openmap_mini.json'}")
    assert len(p) == 15


def test_count_and_completion(merged, completion):
    res = merged.search("quanti fenicotteri ci sono?")
    assert res.kind == "count" and res.total == 2 and res.positioned == 2
    text = "\n".join(format_result(res, "m", completion))
    assert "ne servono 10 su 12" in text and "example.test" in text


def test_count_unknown_positions(merged):
    res = merged.search("quante scoperte subacquee ci sono")
    assert res.total == 1 and res.positioned == 0


def test_completion_overview(merged, completion):
    res = merged.search("completamento 100%")
    assert res.kind == "completion"
    text = "\n".join(format_result(res, "m", completion))
    assert "Test Trophy" in text and "trofeo a 25" in text and "salti 20" in text


def test_completion_missing_file():
    assert "non disponibili" in format_result(Result("completion"), "m", Completion.load(None))[0]


def test_hunting_by_italian_animal(merged):
    res = merged.search("dove caccio le pantere")
    assert names(res) == ["Swamp Hunting Spot"]  # trovata nella descrizione, "pantere" -> panther
    assert names(merged.search("alligatore albino"))[0] == "Albino Alligator"


def test_similar_word_is_not_a_match(index):
    # "panther" e "another" sono simili all'85%: non deve bastare
    from leonida.data import load_places

    extra = [{"id": "b", "kind": "hunting", "x": 1, "y": 1, "name": "Black Bobcat",
              "description": "If it is not black, come back another day."}]
    import json, tempfile, os
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(extra, f)
    try:
        idx = PlaceIndex(load_places(f.name))
        assert idx.search("caccia pantere").kind != "list" or names(idx.search("caccia pantere")) == []
    finally:
        os.unlink(f.name)


def test_race_by_region(merged):
    res = merged.search("gare a Mount Kalaga")
    assert res.category == "gare" and names(res) == ["Test Mountain - Cycling Trial"]


def test_nearest_collectible_across_datasets(merged):
    res = merged.search("il fenicottero più vicino al Test Grand Hotel")
    assert res.kind == "nearest" and res.anchor["name"] == "Test Grand Hotel"
    assert res.items[0]["id"] == "f-1"
    assert round(res.distances[0]) == round(2 * ((1120 - 1000) ** 2 + (3072 - 3000) ** 2) ** 0.5)


def test_specific_kind_not_matched_by_name(merged):
    # "Canis Gunrunner" e' un veicolo: non deve comparire tra i negozi di armi
    assert "Canis Gunrunner" not in names(merged.search("negozio di armi"))
