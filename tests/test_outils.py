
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





def test_extraire_biens_trouves_par_les_outils_du_catalogue():
    import json
    from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
    from agent.graph import extraire_biens_trouves

    bien = {"id": 24, "type_bien": "Appartement", "quartier": "Mermoz",
            "adresse": "Cité Keur Gorgui", "loyer": 400000,
            "nombre_pieces": 3, "disponible": True}

    messages = [
        HumanMessage(content="Ancienne question"),
        ToolMessage(content=json.dumps([{**bien, "id": 1}]),
                    name="rechercher_biens", tool_call_id="a"),
        HumanMessage(content="Un F3 à Mermoz ?"),
        ToolMessage(content=[{"type": "text", "text": json.dumps([bien])}],
                    name="rechercher_biens", tool_call_id="b"),
        ToolMessage(content=json.dumps(bien), name="detail_bien",
                    tool_call_id="c"),
        ToolMessage(content="[]", name="rechercher_creneaux_visite",
                    tool_call_id="d"),
        AIMessage(content="Voici le logement."),
    ]

    # Seuls les biens de la dernière question, sans doublon.
    assert extraire_biens_trouves(messages) == [bien]


def test_zones_couvertes_suivent_le_catalogue(monkeypatch, tmp_path):
    """La ressource agence://informations liste les quartiers du catalogue."""
    preparer_base_test(monkeypatch, tmp_path)

    database.ajouter_bien("Appartement", "Sacré-Cœur", "Rue SC 15", 250000, 3)
    database.ajouter_bien("Maison", "Rufisque", "Cité Tacko", 175000, 3)
    database.ajouter_bien("Appartement", "Almadies", "Route des Almadies", 350000, 3)
    database.ajouter_bien("Maison", "Almadies", "Virage", 500000, 5, disponible=0)

    assert serveur.zones_couvertes() == "Almadies, Rufisque et Sacré-Cœur."
    assert "Almadies, Rufisque et Sacré-Cœur." in serveur.informations_agence()


def test_zones_couvertes_catalogue_vide(monkeypatch, tmp_path):
    preparer_base_test(monkeypatch, tmp_path)

    assert "Consultez le catalogue" in serveur.zones_couvertes()
