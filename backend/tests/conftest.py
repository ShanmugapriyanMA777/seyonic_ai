"""Pytest fixtures for Seyonic AI using isolated temporary SQLite databases."""

import os
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.auth import seed_default_users  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.database import Base, build_engine, get_db  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services.scenario_service import seed_scenarios  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_seyonic.db"
    test_url = f"sqlite:///{db_file}"
    os.environ["DATABASE_URL"] = test_url
    get_settings.cache_clear()

    test_engine = build_engine(test_url)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()
    try:
        seed_default_users(db)
        seed_scenarios(db)
    finally:
        db.close()

    app = create_app()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client

    test_engine.dispose()
    get_settings.cache_clear()
