import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cookbook.run import connect  # noqa: E402


@pytest.fixture(scope="session")
def con():
    return connect()
