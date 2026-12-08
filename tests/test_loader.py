import json
from pathlib import Path

import pytest

from leonida.data import load_places

ROOT = Path(__file__).resolve().parent.parent


def test_gtadb_format(places):
    assert len(places) == 8
    hotel = places[0]
    assert hotel["name"] == "Test Grand Hotel"
    assert hotel["region"] == "Vice Beach"
    assert hotel["areas"] == ["Sea Side", "Vice Beach"]
    assert (hotel["x"], hotel["y"]) == (1000.0, 3000.0)
    assert hotel["category"] == "hotel"


def test_missing_position_stays_unknown(places):
    by_id = {p["id"]: p for p in places}
    assert by_id["L5"]["x"] is None and by_id["L5"]["y"] is None  # null
    assert by_id["L7"]["x"] is None  # lista vuota
    assert "non confermato" in by_id["L5"]["desc"]


def test_unknown_names_are_flagged(places):
    by_id = {p["id"]: p for p in places}
    assert by_id["L7"]["known_name"] is False  # contiene "?"
    assert by_id["L8"]["known_name"] is False  # nome vuoto
    assert by_id["L8"]["name"].startswith("Luogo senza nome")


def test_generic_sample_file():
    places = load_places(ROOT / "data" / "places.sample.json")
    assert len(places) == 3
    assert places[0]["x"] == 0.25
    assert places[2]["x"] is None


def test_geojson(tmp_path):
    gj = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"name": "Punto"}, "geometry": {"type": "Point", "coordinates": [0.1, 0.2]}},
        {"type": "Feature", "properties": {"name": "Senza"}, "geometry": None},
    ]}
    f = tmp_path / "p.geojson"
    f.write_text(json.dumps(gj), encoding="utf-8")
    p = load_places(f)
    assert (p[0]["x"], p[0]["y"]) == (0.1, 0.2)
    assert p[1]["x"] is None


REAL = ROOT / "data" / "gtadb-landmarks.json"


@pytest.mark.skipif(not REAL.exists(), reason="dati reali non scaricati (scripts/import_atlas.py)")
def test_real_snapshot_counts():
    raw = json.loads(REAL.read_text(encoding="utf-8"))
    places = load_places(REAL)
    assert len(places) == raw["counts"]["recordCount"]
    assert sum(p["x"] is None for p in places) == raw["counts"]["unpositionedCount"]
