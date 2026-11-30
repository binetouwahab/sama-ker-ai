from database.database import creer_tables, ajouter_bien
from agent.outils import rechercher_biens, detail_bien


def test_rechercher_biens_agent():
    creer_tables()

    ajouter_bien(
        "Appartement",
        "Almadies",
        "Route des Almadies",
        350000,
        3
    )

    resultats = rechercher_biens(
        type_bien="Appartement",
        quartier="Almadies",
        loyer_max=350000
    )

    assert len(resultats) == 1
    assert resultats[0][1] == "Appartement"


def test_detail_bien_agent():
    creer_tables()

    ajouter_bien(
        "Maison",
        "Mermoz",
        "Rue MZ 12",
        500000,
        5
    )

    bien = detail_bien(1)

    assert bien is not None
    assert bien[1] == "Maison"
    assert bien[2] == "Mermoz"



def test_erreur_recherche_biens(monkeypatch):
    def simuler_erreur(**kwargs):
        raise Exception("Erreur SQLite simulée")

    monkeypatch.setattr(
        "agent.outils.rechercher_biens_db",
        simuler_erreur
    )

    resultat = rechercher_biens()

    assert resultat["erreur"] == "ECHEC_RECHERCHE"
    assert "Erreur SQLite simulée" in resultat["message"]
