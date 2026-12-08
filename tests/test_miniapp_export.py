import json
import re
from pathlib import Path

import pytest

from leonida.completion import Completion
from leonida.data import load_places
from leonida.miniapp_export import (
    TRACKABLE_KINDS,
    build_counters,
    build_payload,
    check_ids,
    export_points,
    manifest,
    miniapp_link,
)
from leonida.translate import Translator

FIX = Path(__file__).parent / "fixtures"
BOUNDS = (-16000.0, 4000.0, -8000.0, 12000.0)


@pytest.fixture
def places():
    return load_places([FIX / "gtadb_mini.json", FIX / "openmap_mini.json"])


@pytest.fixture
def completion():
    return Completion.load(FIX / "completion_mini.json")


def _by_id(points):
    return {p["i"]: p for p in points}


def test_export_keeps_unknown_position(places):
    pts = _by_id(export_points(places, None))
    assert pts["L5"]["x"] is None and pts["L5"]["y"] is None
    assert pts["L1"]["x"] == 1000.0 and pts["L1"]["y"] == 3000.0


def test_export_applies_translation(places, tmp_path):
    cache = tmp_path / "tr.json"
    cache.write_text(json.dumps({"Behind the test bush": "Dietro il cespuglio"}), encoding="utf-8")
    tr = Translator(cache, live=False)
    assert _by_id(export_points(places, tr))["f-1"]["d"] == "Dietro il cespuglio"
    assert _by_id(export_points(places, None))["f-1"]["d"] == "Behind the test bush"


def test_trackable_flag(places):
    pts = _by_id(export_points(places, None))
    assert pts["f-1"]["t"] is True and pts["f-1"]["k"] == "flamingo"
    assert "t" not in pts["L1"] and pts["L1"]["k"] == ""
    assert "t" not in pts["v-1"]  # veicoli: non tracciabili


def test_uncertain_name_flag(places):
    pts = _by_id(export_points(places, None))
    assert pts["L7"]["u"] is True
    assert "u" not in pts["L1"]


def test_counters_stunts_total(places, completion):
    counters, _ = build_counters(export_points(places, None), completion)
    by_key = {c["key"]: c for c in counters}
    acro = by_key["acrobazie"]
    assert set(acro["kinds"]) == {"stunt", "basejump", "knife", "bridge"}
    assert len(acro["thresholds"]) == 1 and "30 su 40" in acro["thresholds"][0]
    assert by_key["salti"]["thresholds"] == []
    assert by_key["fenicotteri"]["total"] == 2


def test_other_thresholds(places, completion):
    _, other = build_counters(export_points(places, None), completion)
    text = "\n".join(other)
    assert "missioni della storia" in text and "veicoli scansionati" in text
    assert "fenicotteri" not in text


def test_kinds_are_storage_safe():
    assert TRACKABLE_KINDS and all(re.fullmatch(r"[a-z]+", k) for k in TRACKABLE_KINDS)


def test_build_payload(places, completion):
    data = build_payload(places, completion, None, BOUNDS)
    assert data["v"] == 1 and data["bounds"] == list(BOUNDS)
    assert "CC BY 4.0" in data["sources"] and "example.test" in data["completion_source"]
    assert len(data["points"]) == len(places)
    assert build_payload(places, Completion.load(None), None, BOUNDS)["completion_source"] == ""


def test_check_ids():
    old = {"a": ["A", 0.0, 0.0], "b": ["B", 0.0, 0.0], "c": ["C", None, None]}
    assert len(check_ids(old, {"a": ["Altro", 0.0, 0.0]})) == 1
    assert len(check_ids(old, {"a": ["A", 100.0, 0.0]})) == 1
    assert check_ids(old, {"a": ["A", 10.0, 0.0]}) == []
    assert check_ids(old, {"z": ["Z", 1.0, 1.0]}) == []  # a,b spariti, z nuovo
    assert check_ids(old, {"c": ["C", 5.0, 5.0]}) == []  # posizione trovata dopo


def test_manifest(places):
    m = manifest(export_points(places, None))
    assert m["L1"] == ["Test Grand Hotel", 1000.0, 3000.0, ""]
    assert m["f-1"][3] == "flamingo"


def test_check_ids_kind_change():
    # stesso id, stessi nome e posizione, ma categoria diversa: i "trovato" finirebbero nel contatore sbagliato
    old = {"a": ["A", 0.0, 0.0, "stunt"]}
    assert len(check_ids(old, {"a": ["A", 0.0, 0.0, "basejump"]})) == 1
    assert check_ids(old, {"a": ["A", 0.0, 0.0, "stunt"]}) == []
    assert check_ids({"a": ["A", 0.0, 0.0]}, {"a": ["A", 0.0, 0.0, "stunt"]}) == []  # manifest vecchio senza kind


def test_miniapp_link():
    assert miniapp_link("https://a.io/L/", "f-1") == "https://a.io/L/?p=f-1"
    assert miniapp_link("https://a.io/L/?v=2", "f-1") == "https://a.io/L/?v=2&p=f-1"
    assert miniapp_link("https://a.io/L/", "a b") == "https://a.io/L/?p=a%20b"
    assert miniapp_link("https://a.io/L/", None) == "https://a.io/L/"


def test_sources_text():
    from leonida.sources import SOURCES
    assert "CC BY 4.0" in SOURCES and "Open GTA 6 Map" in SOURCES
