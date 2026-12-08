import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from leonida.data import load_places  # noqa: E402
from leonida.search import PlaceIndex  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "gtadb_mini.json"


@pytest.fixture
def places():
    return load_places(FIXTURE)


@pytest.fixture
def index(places):
    return PlaceIndex(places, units_to_metres=2.0)
