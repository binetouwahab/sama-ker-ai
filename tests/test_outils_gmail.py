
from unittest.mock import Mock

import agent.outils_gmail as outils_gmail


def test_refuser_envoi_email(monkeypatch):
    # Simuler le refus de validation humaine.
    monkeypatch.setattr(
        outils_gmail,
        "interrupt",
        lambda message: {"approuve": False}
    )

    envoyer = Mock()
    monkeypatch.setattr(
        outils_gmail,
        "envoyer_brouillon_valide",
        envoyer
    )

    resultat = outils_gmail.envoyer_reponse_avec_validation.invoke(
        {"id_brouillon": "brouillon-123"}
    )

    assert "refusé" in resultat.lower()
    envoyer.assert_not_called()


def test_envoyer_email_apres_validation(monkeypatch):
    # Simuler l'approbation humaine.
    monkeypatch.setattr(
        outils_gmail,
        "interrupt",
        lambda message: {"approuve": True}
    )

    service = Mock()
    envoyer = Mock(return_value={"id": "message-456"})

    monkeypatch.setattr(
        outils_gmail,
        "obtenir_service_gmail",
        lambda: service
    )
    monkeypatch.setattr(
        outils_gmail,
        "envoyer_brouillon_valide",
        envoyer
    )

    resultat = outils_gmail.envoyer_reponse_avec_validation.invoke(
        {"id_brouillon": "brouillon-123"}
    )

    envoyer.assert_called_once_with(
        service,
        "brouillon-123",
        validation_humaine=True
    )

    assert "envoyé avec succès" in resultat.lower()
