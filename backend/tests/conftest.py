# Shared test setup: point the database at a temporary file and add the backend to the path
# BEFORE importing any backend module (config reads DB_PATH at import time).
import os
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
os.environ["DB_PATH"] = str(Path(tempfile.gettempdir()) / "osint_test.db")

# Start each test run with a clean database
_db = Path(os.environ["DB_PATH"])
if _db.exists():
    _db.unlink()

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from main import app
    return TestClient(app)
