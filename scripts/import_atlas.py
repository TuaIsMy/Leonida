"""Scarica i dati (versioni fissate) e prepara la mappa nella cartella data/.

Uso:  python scripts/import_atlas.py            -> scarica tutto in data/
      python scripts/import_atlas.py --size 8192  (mappa piu' dettagliata, piu' RAM)

Fonti (vedi README, sezione "Fonti e licenze"), tutte CC BY 4.0:
- Luoghi: GTADB / Map GTA contributors, snapshot normalizzato dal Leonida Atlas.
- Collezionabili, attivita', caccia, gare: Open GTA 6 Map (fbritoferreira).
- Soglie per il 100%: GTA6Maps (gta6maps.io), mirror duanhesen/gta6-leonida-map-data.
- Mappa: Yanis v16 GTA VI Community Map via GTADB, ricolorata dal Leonida Atlas.
"""
import argparse
import hashlib
import io
import sys
import urllib.request
from pathlib import Path

from PIL import Image

# Commit verificati l'8/12/2026. Fissarli rende i dati riproducibili: per aggiornare,
# cambia il commit, rilancia lo script e aggiorna l'hash che stampa.
ATLAS_COMMIT = "1929fd5b78842ea3a9272a07bd2b4bdfa3be57ab"
OPENMAP_COMMIT = "0ff21776fda949ffa03cb9ce90a425747e25693d"
GTA6MAPS_COMMIT = "1c5977bb9c40401667a192f14239beebbde54211"

ATLAS = f"https://raw.githubusercontent.com/navanem/gta6-leonida-atlas/{ATLAS_COMMIT}/public/assets"
# (url, file di destinazione, sha256 atteso). Il campo source.sha256 dentro lo snapshot GTADB
# riguarda il JSON GTADB originale, non il file scaricato qui.
FILES = [
    (f"{ATLAS}/street-leonida/maps/gtadb-landmarks-7c64dae.json", "gtadb-landmarks.json",
     "5dc76980c49568f3da3c96b1b16d1eb435d145477d7b41cb51e6b3bdee09fc96"),
    (f"https://raw.githubusercontent.com/fbritoferreira/gta6/{OPENMAP_COMMIT}/public/data/locations.json",
     "opengta6-locations.json", "41f129ff809cec4b903d5c134231a0724d2ec6e504a57d1637ba99355729609b"),
    (f"https://raw.githubusercontent.com/duanhesen/gta6-leonida-map-data/{GTA6MAPS_COMMIT}"
     "/data/completion-100-thresholds.json", "completion-100.json",
     "26fa9949a610f9128c75cf1ee063b90ae9fe212953982a906f354aee4c11c9bb"),
]
BASEMAP_URL = f"{ATLAS}/gta6-leonida-atlas/basemap.webp"

Image.MAX_IMAGE_PIXELS = 120_000_000  # la mappa sorgente e' 10000x10000


def fetch(url: str) -> bytes:
    print(f"Scarico {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "leonida-bot-import"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data")
    ap.add_argument("--size", type=int, default=4096, help="lato della mappa in pixel")
    ap.add_argument("--no-map", action="store_true")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    for url, name, expected in FILES:
        raw = fetch(url)
        digest = hashlib.sha256(raw).hexdigest()
        if expected and digest != expected:
            print(f"ATTENZIONE: {name} ha un hash diverso dal previsto ({digest})", file=sys.stderr)
            return 1
        (out / name).write_bytes(raw)
        print(f"Salvato {out / name} (sha256 {digest})")

    if not args.no_map:
        img = Image.open(io.BytesIO(fetch(BASEMAP_URL))).convert("RGB")
        if img.size[0] != img.size[1]:
            print("ATTENZIONE: la mappa non e' quadrata, controlla i bounds", file=sys.stderr)
        img = img.resize((args.size, args.size), Image.LANCZOS)
        dest = out / "leonida-map.jpg"
        img.save(dest, format="JPEG", quality=88)
        print(f"Salvata {dest} ({args.size}x{args.size})")
    print("Fatto. Nel .env:\n"
          "DATA_FILE=data/gtadb-landmarks.json,data/opengta6-locations.json\n"
          "COMPLETION_FILE=data/completion-100.json\n"
          "MAP_IMAGE=data/leonida-map.jpg\nCOORDS_MODE=gtadb")
    return 0


if __name__ == "__main__":
    sys.exit(main())
