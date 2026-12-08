import io

import pytest
from PIL import Image

from leonida.mapimg import GTADB_BOUNDS, render_map, to_pixels


@pytest.fixture
def blank_map(tmp_path):
    p = tmp_path / "map.png"
    Image.new("RGB", (1000, 1000), "white").save(p)
    return str(p)


def test_gtadb_transform():
    # angoli e centro dei bounds Atlas (ovest -16000, est 4000, sud -8000, nord 12000)
    assert to_pixels(-16000, 12000, (1000, 1000), "gtadb") == (0, 0)
    assert to_pixels(4000, -8000, (1000, 1000), "gtadb") == (1000, 1000)
    assert to_pixels(-6000, 2000, (1000, 1000), "gtadb") == (500, 500)


def test_other_modes():
    assert to_pixels(0.25, 0.5, (800, 400), "normalized") == (200, 200)
    assert to_pixels(10, 20, (800, 400), "pixels") == (10, 20)


def _red(px):
    r, g, b = px
    return r > 150 and g < 90 and b < 110


def test_pin_drawn_at_right_place(blank_map):
    place = {"x": -6000.0, "y": 2000.0}  # centro mappa -> pixel (500, 500)
    data = render_map(place, blank_map, "gtadb", GTADB_BOUNDS, crop=400)
    img = Image.open(io.BytesIO(data)).convert("RGB")
    assert img.size == (400, 400)
    # ritaglio centrato: la punta del pin e' in (200, 200), la testa poco sopra
    assert _red(img.getpixel((200, 196)))
    assert not _red(img.getpixel((50, 50)))
    assert not _red(img.getpixel((200, 260)))  # sotto la punta niente rosso


def test_pin_near_edge_keeps_crop_inside(blank_map):
    data = render_map({"x": -15990.0, "y": 11990.0}, blank_map, "gtadb", crop=400)
    assert Image.open(io.BytesIO(data)).size == (400, 400)


def test_no_image_when_position_unknown_or_outside(blank_map):
    assert render_map({"x": None, "y": None}, blank_map) is None
    assert render_map({"x": -6000.0, "y": -9000.0}, blank_map) is None  # a sud dei bounds
    assert render_map({"x": 0.0, "y": 0.0}, "") is None
    assert render_map({"x": 0.0, "y": 0.0}, "manca.jpg") is None
