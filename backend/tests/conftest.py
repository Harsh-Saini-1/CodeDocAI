import pytest
from app.database import database

@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL",raising=False)
    monkeypatch.delenv("SUPABASE_URL",raising=False)
    monkeypatch.setenv("APP_MODE","local")
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "isolated.db")
    database.initialize_database()
