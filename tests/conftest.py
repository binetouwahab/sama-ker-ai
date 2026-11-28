
import pytest


@pytest.fixture(autouse=True)
def utiliser_base_de_donnees_temporaire(tmp_path, monkeypatch):
    """Utiliser une base SQLite temporaire pour chaque test."""

    chemin_test = tmp_path / "sama_ker_test.db"

    monkeypatch.setattr(
        "database.database.DB_PATH",
        chemin_test
    )
