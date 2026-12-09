
import pytest
from unittest.mock import MagicMock

from agent.gmail_service import (
    obtenir_email_conseiller,
    creer_brouillon_transfert,
    envoyer_transfert_valide,
)


@pytest.fixture
def faux_service_gmail():
    """Créer un faux service Gmail pour les tests."""

    service = MagicMock()

    service.users().labels().list().execute.return_value = {
        "labels": [
            {"id": "label-a-traiter", "name": "à traiter"},
            {
                "id": "label-attente",
                "name": "en attente de validation",
            },
            {
                "id": "label-transmis",
                "name": "transmis à un conseiller",
            },
        ]
    }

    service.users().drafts().create().execute.return_value = {
        "id": "draft-123"
    }

    service.users().drafts().send().execute.return_value = {
        "id": "message-envoye-123"
    }

    # Réinitialiser les compteurs après la préparation.
    service.reset_mock()

    return service


def test_obtenir_email_conseiller(monkeypatch):
    """Vérifier la récupération de l'adresse du conseiller."""

    monkeypatch.setenv(
        "EMAIL_CONSEILLER_1",
        "conseiller@example.com"
    )

    monkeypatch.setattr(
        "agent.gmail_service.load_dotenv",
        lambda: None
    )

    resultat = obtenir_email_conseiller(1)

    assert resultat == "conseiller@example.com"


def test_numero_conseiller_invalide():
    """Refuser un numéro de conseiller inexistant."""

    with pytest.raises(ValueError):
        obtenir_email_conseiller(4)


def test_creer_brouillon_transfert(
    faux_service_gmail,
    monkeypatch
):
    """Vérifier la création du brouillon de transfert."""

    monkeypatch.setenv(
        "EMAIL_CONSEILLER_1",
        "conseiller@example.com"
    )

    monkeypatch.setattr(
        "agent.gmail_service.load_dotenv",
        lambda: None
    )

    demande = {
        "id": "message-123",
        "expediteur": "client@example.com",
        "sujet": "Recherche appartement",
        "date": "Aujourd'hui",
        "contenu": "Je cherche un appartement à Mermoz.",
    }

    resultat = creer_brouillon_transfert(
        faux_service_gmail,
        demande,
        1
    )

    assert resultat["id_brouillon"] == "draft-123"
    assert resultat["destinataire"] == "conseiller@example.com"
    assert resultat["statut"] == "en attente de validation"

    faux_service_gmail.users().drafts().create.assert_called_once()


def test_refuser_transfert_sans_validation(
    faux_service_gmail
):
    """Vérifier qu'un transfert non validé est refusé."""

    transfert = {
        "id_brouillon": "draft-123",
        "id_message_original": "message-123",
        "destinataire": "conseiller@example.com",
    }

    with pytest.raises(PermissionError):
        envoyer_transfert_valide(
            faux_service_gmail,
            transfert,
            validation_humaine=False
        )

    faux_service_gmail.users().drafts().send.assert_not_called()


def test_envoyer_transfert_apres_validation(
    faux_service_gmail
):
    """Vérifier l'envoi d'un transfert validé."""

    faux_service_gmail.users().drafts().get().execute.return_value = {
        "message": {
            "payload": {
                "headers": [
                    {
                        "name": "To",
                        "value": "conseiller@example.com",
                    }
                ]
            }
        }
    }

    transfert = {
        "id_brouillon": "draft-123",
        "id_message_original": "message-123",
        "destinataire": "conseiller@example.com",
    }

    resultat = envoyer_transfert_valide(
        faux_service_gmail,
        transfert,
        validation_humaine=True
    )

    assert resultat["id"] == "message-envoye-123"

    faux_service_gmail.users().drafts().send.assert_called_once()
    faux_service_gmail.users().messages().modify.assert_called_once()
