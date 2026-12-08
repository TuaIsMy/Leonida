"""Genera il sito statico della Mini App in build/miniapp/ (fuori da git).

Uso:  python scripts/build_miniapp.py [--out build/miniapp]

Legge dal .env gli stessi file del bot (DATA_FILE, COMPLETION_FILE, TRANSLATIONS_FILE, MAP_IMAGE,
MAP_BOUNDS) e richiede COORDS_MODE=gtadb. Le descrizioni usano solo la cache delle traduzioni.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from leonida.completion import Completion  # noqa: E402
from leonida.data import load_places  # noqa: E402
from leonida.miniapp_export import build_payload, manifest  # noqa: E402
from leonida.translate import Translator  # noqa: E402

SOURCE_DIR = ROOT / "miniapp"


def build(out_dir: Path, data_file: str, completion_file: str, translations_file: str,
          map_image: str, bounds: tuple[float, float, float, float]) -> dict:
    out_dir = Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    shutil.copytree(SOURCE_DIR, out_dir)
    places = load_places(data_file)
    translator = Translator(translations_file or None, live=False)
    payload = build_payload(places, Completion.load(completion_file or None), translator, bounds)
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    (out_dir / "points.json").write_text(text, encoding="utf-8")
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest(payload["points"]), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    shutil.copyfile(map_image, out_dir / "map.jpg")
    (out_dir / ".nojekyll").write_text("")  # GitHub Pages: servi i file cosi' come sono
    # versione negli URL (?v=...): dopo una pubblicazione Telegram non usa file vecchi dalla cache
    pages = [f for f in sorted(out_dir.rglob("*")) if f.suffix in (".html", ".js", ".css") and "vendor" not in f.parts]
    h = hashlib.sha256(text.encode("utf-8"))
    for f in pages:
        h.update(f.read_bytes())
    version = h.hexdigest()[:10]
    for f in pages:
        f.write_text(f.read_text(encoding="utf-8").replace("__BUILD__", version), encoding="utf-8")
    pts = payload["points"]
    return {"version": version, "points": len(pts), "unknown": sum(1 for p in pts if p["x"] is None),
            "trackable": sum(1 for p in pts if p.get("t")), "bytes": len(text.encode("utf-8"))}


def main() -> int:
    from dotenv import load_dotenv

    os.chdir(ROOT)
    load_dotenv()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="build/miniapp")
    args = ap.parse_args()
    if os.getenv("COORDS_MODE", "normalized") != "gtadb":
        print("Serve COORDS_MODE=gtadb nel .env (la Mini App usa le coordinate GTADB).")
        return 1
    data_file = os.getenv("DATA_FILE", "")
    files = [f.strip() for f in data_file.split(",") if f.strip()]
    map_image = os.getenv("MAP_IMAGE", "")
    completion_file = os.getenv("COMPLETION_FILE", "")
    missing = [f for f in files + [map_image] + ([completion_file] if completion_file else [])
               if not f or not Path(f).exists()]
    if not files or missing:
        print("File mancanti (esegui scripts/import_atlas.py e controlla il .env):", missing or "DATA_FILE")
        return 1
    bounds = tuple(float(v) for v in os.getenv("MAP_BOUNDS", "-16000,4000,-8000,12000").split(","))
    stats = build(Path(args.out), data_file, completion_file,
                  os.getenv("TRANSLATIONS_FILE", ""), map_image, bounds)
    print(f"Sito in {args.out}: {stats['points']} punti ({stats['unknown']} senza posizione, "
          f"{stats['trackable']} segnabili), points.json {stats['bytes'] / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
