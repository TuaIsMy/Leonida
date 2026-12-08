import importlib.util
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_build_on_fixtures(tmp_path):
    build = _load("build_miniapp").build
    img = tmp_path / "map.jpg"
    Image.new("RGB", (100, 100), "white").save(img)
    out = tmp_path / "site"
    bounds = (-16000.0, 4000.0, -8000.0, 12000.0)
    stats = build(out, f"{FIX / 'gtadb_mini.json'},{FIX / 'openmap_mini.json'}",
                  str(FIX / "completion_mini.json"), str(tmp_path / "manca.json"), str(img), bounds)
    for f in ("index.html", "points.json", "manifest.json", "map.jpg", ".nojekyll",
              "vendor/leaflet/leaflet.js", "vendor/leaflet/leaflet.css"):
        assert (out / f).exists(), f
    data = json.loads((out / "points.json").read_text(encoding="utf-8"))
    assert data["v"] == 1 and data["bounds"] == list(bounds)
    assert stats["points"] == len(data["points"]) == 15
    assert stats["unknown"] == 3 and stats["trackable"] == 6
    assert json.loads((out / "manifest.json").read_text(encoding="utf-8"))["L1"][0] == "Test Grand Hotel"
    # versione negli URL, cosi' Telegram non usa file vecchi dalla cache dopo una pubblicazione
    html = (out / "index.html").read_text(encoding="utf-8")
    app = (out / "app.js").read_text(encoding="utf-8")
    assert "__BUILD__" not in html + app
    assert f"app.js?v={stats['version']}" in html and f"progress.js?v={stats['version']}" in app


def test_build_replaces_old_output(tmp_path):
    build = _load("build_miniapp").build
    img = tmp_path / "map.jpg"
    Image.new("RGB", (10, 10)).save(img)
    out = tmp_path / "site"
    out.mkdir()
    (out / "vecchio.txt").write_text("x")
    build(out, str(FIX / "gtadb_mini.json"), "", "", str(img), (-1.0, 1.0, -1.0, 1.0))
    assert not (out / "vecchio.txt").exists()
