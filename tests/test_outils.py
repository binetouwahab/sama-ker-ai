
import database.database as database
import mcp_server.server as serveur


def preparer_base_test(monkeypatch, tmp_path):
    """Créer une base SQLite temporaire pour le test."""
    chemin_base = tmp_path / "test.db"

    monkeypatch.setattr(database, "DB_PATH", chemin_base)

    database.creer_tables()


def test_rechercher_biens_agent(monkeypatch, tmp_path):
    preparer_base_test(monkeypatch, tmp_path)

    database.ajouter_bien(
        "Appartement",
        "Almadies",
        "Route des Almadies",
        350000,
        3
    )

    resultats = serveur.rechercher_biens(
        type_bien="Appartement",
        quartier="Almadies",
        loyer_max=350000
    )

    assert len(resultats) == 1
    assert resultats[0]["type_bien"] == "Appartement"
    assert resultats[0]["quartier"] == "Almadies"


def test_detail_bien_agent(monkeypatch, tmp_path):
    preparer_base_test(monkeypatch, tmp_path)

    database.ajouter_bien(
        "Maison",
        "Mermoz",
        "Rue MZ 12",
        500000,
        5
    )

    resultats = serveur.rechercher_biens(quartier="Mermoz")
    id_bien = resultats[0]["id"]

    bien = serveur.detail_bien(id_bien)

    assert bien is not None
    assert bien["type_bien"] == "Maison"
    assert bien["quartier"] == "Mermoz"


def test_erreur_recherche_biens(monkeypatch, tmp_path):
    preparer_base_test(monkeypatch, tmp_path)

    def simuler_erreur(**kwargs):
        raise Exception("Erreur SQLite simulée")

    monkeypatch.setattr(
        serveur,
        "rechercher_biens_db",
        simuler_erreur
    )

    resultat = serveur.rechercher_biens()

    assert resultat["erreur"] == "ECHEC_RECHERCHE"
    assert "Erreur SQLite simulée" in resultat["message"]



