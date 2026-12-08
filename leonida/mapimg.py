"""Ritaglio della mappa con un pin disegnato con Pillow (niente sendLocation: Leonida non e' reale)."""
from __future__ import annotations

import io
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Estensione della mappa del Leonida Atlas in unita' GTADB (CANONICAL_BOUNDS nel repo Atlas,
# coerente con metadata.json: viewBox -32000 -24000 40000 40000 in unita' mondo = GTADB*2, y invertita).
GTADB_BOUNDS = (-16000.0, 4000.0, -8000.0, 12000.0)  # ovest, est, sud, nord

ATTRIBUTION = "Mappa: Yanis v16 / GTADB (CC BY 4.0) via Leonida Atlas - posizione approssimativa"


@lru_cache(maxsize=2)
def _load(path: str) -> Image.Image:
    img = Image.open(path)
    img.load()
    return img.convert("RGB")


def to_pixels(x: float, y: float, size: tuple[int, int], mode: str,
              bounds: tuple[float, float, float, float] = GTADB_BOUNDS) -> tuple[float, float]:
    w, h = size
    if mode == "normalized":
        return x * w, y * h
    if mode == "pixels":
        return x, y
    if mode == "gtadb":
        west, east, south, north = bounds
        return (x - west) / (east - west) * w, (north - y) / (north - south) * h
    raise ValueError(f"COORDS_MODE sconosciuto: {mode}")


def render_map(place: dict, map_image: str, mode: str = "gtadb",
               bounds: tuple[float, float, float, float] = GTADB_BOUNDS,
               crop: int = 900, out_max: int = 1280) -> bytes | None:
    """JPEG del ritaglio con il pin, oppure None se manca la posizione o l'immagine."""
    if not map_image or place.get("x") is None or place.get("y") is None:
        return None
    if not Path(map_image).exists():
        return None
    img = _load(str(Path(map_image).resolve()))
    w, h = img.size
    px, py = to_pixels(place["x"], place["y"], img.size, mode, bounds)
    if not (0 <= px < w and 0 <= py < h):
        return None  # fuori dalla mappa disponibile: meglio nessuna immagine che un pin sbagliato

    half = min(crop, w, h) // 2
    left = int(min(max(px - half, 0), w - 2 * half))
    top = int(min(max(py - half, 0), h - 2 * half))
    tile = img.crop((left, top, left + 2 * half, top + 2 * half))  # copia: l'originale in cache resta pulito
    cx, cy = px - left, py - top

    d = ImageDraw.Draw(tile)
    r = max(10, tile.width // 45)
    # goccia: cerchio + punta verso il punto esatto, con bordo bianco per il contrasto
    for color, grow in (("white", 3), ("#d7263d", 0)):
        rr = r + grow
        d.polygon([(cx, cy), (cx - rr * 0.75, cy - rr * 1.6), (cx + rr * 0.75, cy - rr * 1.6)], fill=color)
        d.ellipse([cx - rr, cy - 2.2 * r - rr, cx + rr, cy - 2.2 * r + rr], fill=color)
    d.ellipse([cx - r / 2.5, cy - 2.2 * r - r / 2.5, cx + r / 2.5, cy - 2.2 * r + r / 2.5], fill="white")

    if tile.width > out_max:
        tile = tile.resize((out_max, out_max), Image.LANCZOS)
    _caption(tile)
    buf = io.BytesIO()
    tile.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def _caption(img: Image.Image) -> None:
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default(size=max(12, img.width // 70))
    except TypeError:  # Pillow < 10.1
        font = ImageFont.load_default()
    x0, y0, x1, y1 = d.textbbox((0, 0), ATTRIBUTION, font=font)
    pad = 4
    d.rectangle([0, img.height - (y1 - y0) - 2 * pad, x1 - x0 + 2 * pad, img.height], fill=(0, 0, 0))
    d.text((pad - x0, img.height - (y1 - y0) - pad - y0), ATTRIBUTION, fill="white", font=font)
