
import agent.traitement_emails as traitement_emails


def test_traiter_emails_en_attente_traite_toutes_les_demandes(monkeypatch):
    demandes = [
        {"id": "1", "sujet": "Recherche appartement", "contenu": "Email 1"},
        {"id": "2", "sujet": "Demande conseiller", "contenu": "Email 2"},
    ]

    appels = []

    def simuler_traitement(service, demande):
        appels.append(demande["id"])
        return {"statut": "en attente de validation"}

    monkeypatch.setattr(
        traitement_emails,
        "lister_demandes_a_traiter",
        lambda service: demandes
    )

    monkeypatch.setattr(
        traitement_emails,
        "traiter_demande_email",
        simuler_traitement
    )

    resultats = traitement_emails.traiter_emails_en_attente(object())

    assert len(resultats) == 2
    assert appels == ["1", "2"]


def test_traiter_emails_en_attente_continue_apres_erreur(monkeypatch):
    demandes = [
        {"id": "1", "sujet": "Email en erreur", "contenu": "Email 1"},
        {"id": "2", "sujet": "Email correct", "contenu": "Email 2"},
    ]

    def simuler_traitement(service, demande):
        if demande["id"] == "1":
            raise ValueError("Erreur de traitement")

        return {"statut": "en attente de validation"}

    monkeypatch.setattr(
        traitement_emails,
        "lister_demandes_a_traiter",
        lambda service: demandes
    )

    monkeypatch.setattr(
        traitement_emails,
        "traiter_demande_email",
        simuler_traitement
    )

    resultats = traitement_emails.traiter_emails_en_attente(object())

    assert resultats[0]["statut"] == "erreur"
    assert resultats[1]["resultat"]["statut"] == "en attente de validation"
