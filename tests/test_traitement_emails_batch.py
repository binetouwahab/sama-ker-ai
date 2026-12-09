
import agent.traitement_emails as traitement_emails


def preparer_simulations(monkeypatch, demandes):
    """Simuler Gmail et le suivi SQLite pour les tests."""

    monkeypatch.setattr(
        traitement_emails,
        "lister_demandes_a_traiter",
        lambda service: demandes
    )

    monkeypatch.setattr(
        traitement_emails,
        "revendiquer_email",
        lambda id_message, thread_id: True
    )

    monkeypatch.setattr(
        traitement_emails,
        "terminer_traitement_email",
        lambda id_message: True
    )

    monkeypatch.setattr(
        traitement_emails,
        "marquer_email_en_erreur",
        lambda id_message: True
    )


def test_traiter_emails_en_attente_traite_toutes_les_demandes(monkeypatch):
    demandes = [
        {
            "id": "1",
            "thread_id": "thread_001",
            "sujet": "Recherche appartement",
            "contenu": "Email 1"
        },
        {
            "id": "2",
            "thread_id": "thread_002",
            "sujet": "Demande conseiller",
            "contenu": "Email 2"
        },
    ]

    appels = []

    def simuler_traitement(service, demande):
        appels.append(demande["id"])
        return {"statut": "en attente de validation"}

    preparer_simulations(monkeypatch, demandes)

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
        {
            "id": "1",
            "thread_id": "thread_001",
            "sujet": "Email en erreur",
            "contenu": "Email 1"
        },
        {
            "id": "2",
            "thread_id": "thread_002",
            "sujet": "Email correct",
            "contenu": "Email 2"
        },
    ]

    def simuler_traitement(service, demande):
        if demande["id"] == "1":
            raise ValueError("Erreur de traitement")

        return {"statut": "en attente de validation"}

    preparer_simulations(monkeypatch, demandes)

    monkeypatch.setattr(
        traitement_emails,
        "traiter_demande_email",
        simuler_traitement
    )

    resultats = traitement_emails.traiter_emails_en_attente(object())

    assert resultats[0]["statut"] == "erreur"
    assert resultats[1]["statut"] == "en attente de validation"
