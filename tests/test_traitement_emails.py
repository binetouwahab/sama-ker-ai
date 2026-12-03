import json
import pytest

from agent import traitement_emails


class FauxModele:
    """Simule une réponse du modèle Groq sans appeler l'API."""

    def __init__(self, contenu):
        self.contenu = contenu

    def invoke(self, messages):
        class Reponse:
            pass

        reponse = Reponse()
        reponse.content = self.contenu
        return reponse


def test_extraire_criteres_valides(monkeypatch):
    donnees = {
        "type_bien": "appartement",
        "quartier": "Almadies",
        "loyer_max": 350000,
        "nombre_pieces": 3
    }

    monkeypatch.setattr(
        traitement_emails,
        "obtenir_modele",
        lambda: FauxModele(json.dumps(donnees))
    )

    resultat = traitement_emails.extraire_criteres_demande(
        "Je cherche un appartement F3 aux Almadies."
    )

    assert resultat == donnees


def test_rejeter_budget_invalide(monkeypatch):
    donnees = {
        "type_bien": "appartement",
        "quartier": "Almadies",
        "loyer_max": "350000",
        "nombre_pieces": 3
    }

    monkeypatch.setattr(
        traitement_emails,
        "obtenir_modele",
        lambda: FauxModele(json.dumps(donnees))
    )

    with pytest.raises(ValueError):
        traitement_emails.extraire_criteres_demande("Demande de logement")


def test_rejeter_type_bien_inconnu(monkeypatch):
    donnees = {
        "type_bien": "villa",
        "quartier": "Almadies",
        "loyer_max": 350000,
        "nombre_pieces": 3
    }

    monkeypatch.setattr(
        traitement_emails,
        "obtenir_modele",
        lambda: FauxModele(json.dumps(donnees))
    )

    with pytest.raises(ValueError):
        traitement_emails.extraire_criteres_demande("Demande de logement")





from database.database import creer_tables, ajouter_bien


def test_rechercher_logements_correspondants():
    creer_tables()

    ajouter_bien(
        type_bien="appartement",
        quartier="Almadies",
        adresse="Route des Almadies",
        loyer=350000,
        nombre_pieces=3,
        disponible=1
    )

    ajouter_bien(
        type_bien="appartement",
        quartier="Mermoz",
        adresse="Rue MZ 12",
        loyer=300000,
        nombre_pieces=3,
        disponible=1
    )

    criteres = {
        "type_bien": "appartement",
        "quartier": "Almadies",
        "loyer_max": 350000,
        "nombre_pieces": 3
    }

    resultats = traitement_emails.rechercher_logements_pour_demande(
        criteres
    )

    assert len(resultats) == 1
    assert resultats[0]["quartier"] == "Almadies"
    assert resultats[0]["loyer"] == 350000


def test_ne_pas_retourner_logement_indisponible():
    creer_tables()

    ajouter_bien(
        type_bien="appartement",
        quartier="Almadies",
        adresse="Route des Almadies",
        loyer=350000,
        nombre_pieces=3,
        disponible=0
    )

    criteres = {
        "type_bien": "appartement",
        "quartier": "Almadies",
        "loyer_max": 350000,
        "nombre_pieces": 3
    }

    resultats = traitement_emails.rechercher_logements_pour_demande(
        criteres
    )

    assert resultats == []