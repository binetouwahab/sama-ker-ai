
from agent.gmail_service import obtenir_historique_conversation


class ReponseSimulee:
    """Simuler la réponse de l'API Gmail."""

    def __init__(self, donnees):
        self.donnees = donnees

    def execute(self):
        return self.donnees


class ThreadsSimules:
    """Simuler l'accès aux conversations Gmail."""

    def __init__(self, conversation):
        self.conversation = conversation

    def get(self, userId, id, format):
        assert userId == "me"
        assert id == "thread_001"
        assert format == "full"

        return ReponseSimulee(self.conversation)


class UsersSimules:
    def __init__(self, conversation):
        self.conversation = conversation

    def threads(self):
        return ThreadsSimules(self.conversation)


class ServiceGmailSimule:
    def __init__(self, conversation):
        self.conversation = conversation

    def users(self):
        return UsersSimules(self.conversation)


from agent.gmail_service import obtenir_historique_conversation


class ReponseSimulee:
    def __init__(self, donnees):
        self.donnees = donnees

    def execute(self):
        return self.donnees


class ThreadsSimules:
    def __init__(self, conversation):
        self.conversation = conversation

    def get(self, userId, id, format):
        assert userId == "me"
        assert id == "thread_001"
        assert format == "full"
        return ReponseSimulee(self.conversation)


class UsersSimules:
    def __init__(self, conversation):
        self.conversation = conversation

    def threads(self):
        return ThreadsSimules(self.conversation)


class ServiceGmailSimule:
    def __init__(self, conversation):
        self.conversation = conversation

    def users(self):
        return UsersSimules(self.conversation)


def test_obtenir_historique_conversation():
    """Vérifier l'ordre chronologique et l'exclusion du message actuel."""

    conversation = {
        "messages": [
            {
                "id": "message_002",
                "internalDate": "2000",
                "payload": {
                    "mimeType": "text/plain",
                    "headers": [
                        {"name": "From", "value": "client@email.com"},
                        {"name": "Date", "value": "2 décembre 2026"},
                    ],
                    "body": {"data": "TWVzc2FnZSAy"},
                },
            },
            {
                "id": "message_001",
                "internalDate": "1000",
                "payload": {
                    "mimeType": "text/plain",
                    "headers": [
                        {"name": "From", "value": "agence@email.com"},
                        {"name": "Date", "value": "1 décembre 2026"},
                    ],
                    "body": {"data": "TWVzc2FnZSAx"},
                },
            },
            {
                "id": "message_actuel",
                "internalDate": "3000",
                "payload": {
                    "mimeType": "text/plain",
                    "headers": [
                        {"name": "From", "value": "client@email.com"},
                    ],
                    "body": {"data": "TWVzc2FnZUg="},
                },
            },
        ]
    }

    service = ServiceGmailSimule(conversation)

    historique = obtenir_historique_conversation(
        service,
        "thread_001",
        "message_actuel",
    )

    # Vérifier l'ordre chronologique.
    assert historique.index("Message 1") < historique.index("Message 2")

    # Vérifier que les deux anciens messages sont présents.
    assert "Message 1" in historique
    assert "Message 2" in historique

    # Vérifier que le message actuel est exclu.
    assert "MessageH" not in historique




from agent import gmail_service


class FauxReponseGmail:
    def __init__(self, donnees):
        self.donnees = donnees

    def execute(self):
        return self.donnees


class FauxMessagesGmail:
    def list(self, **kwargs):
        # Aucun nouveau message avec le libellé « à traiter ».
        return FauxReponseGmail({"messages": []})


class FauxThreadsGmail:
    def __init__(self, conversation):
        self.conversation = conversation

    def get(self, **kwargs):
        return FauxReponseGmail(self.conversation)


class FauxUsersGmail:
    def __init__(self, conversation):
        self.conversation = conversation

    def messages(self):
        return FauxMessagesGmail()

    def threads(self):
        return FauxThreadsGmail(self.conversation)


class FauxServiceGmail:
    def __init__(self, conversation):
        self.conversation = conversation

    def users(self):
        return FauxUsersGmail(self.conversation)


def test_detecter_nouvelle_reponse_sans_retraiter_anciens_messages(
    monkeypatch
):
    import base64

    # Simuler les données déjà enregistrées dans SQLite.
    monkeypatch.setattr(
        gmail_service,
        "obtenir_messages_suivis",
        lambda: [
            {
                "id_message": "ancien_message",
                "thread_id": "thread_001"
            }
        ]
    )

    # Simuler la création ou récupération du libellé Gmail.
    monkeypatch.setattr(
        gmail_service,
        "obtenir_ou_creer_libelle",
        lambda service, nom: "label_001"
    )

    def creer_message(id_message, expediteur, contenu, libelles):
        contenu_encode = base64.urlsafe_b64encode(
            contenu.encode("utf-8")
        ).decode("utf-8")

        return {
            "id": id_message,
            "threadId": "thread_001",
            "labelIds": libelles,
            "payload": {
                "mimeType": "text/plain",
                "headers": [
                    {
                        "name": "From",
                        "value": expediteur
                    }
                ],
                "body": {
                    "data": contenu_encode
                }
            }
        }

    conversation = {
        "messages": [
            # Ancien message déjà enregistré : à ignorer.
            creer_message(
                "ancien_message",
                "client@email.com",
                "Je cherche un appartement.",
                ["INBOX"]
            ),

            # Nouvelle réponse du client : à récupérer.
            creer_message(
                "nouvelle_reponse",
                "client@email.com",
                "Mon budget est de 400000 FCFA.",
                ["INBOX"]
            ),

            # Message envoyé par l'agence : à ignorer.
            creer_message(
                "message_agence",
                "agence@email.com",
                "Voici notre réponse.",
                ["SENT"]
            )
        ]
    }

    service = FauxServiceGmail(conversation)

    demandes = gmail_service.lister_demandes_a_traiter(service)

    assert len(demandes) == 1
    assert demandes[0]["id"] == "nouvelle_reponse"
    assert demandes[0]["thread_id"] == "thread_001"
    assert "400000 FCFA" in demandes[0]["contenu"]



def test_recuperer_email_en_erreur_pour_une_nouvelle_tentative(
    monkeypatch
):
    import base64

    # Simuler un email déjà enregistré avec le statut "erreur".
    monkeypatch.setattr(
        gmail_service,
        "obtenir_messages_suivis",
        lambda: [
            {
                "id_message": "email_en_erreur",
                "thread_id": "thread_002",
                "statut": "erreur"
            }
        ]
    )

    monkeypatch.setattr(
        gmail_service,
        "obtenir_ou_creer_libelle",
        lambda service, nom: "label_001"
    )

    contenu = "Je cherche un appartement à Mermoz."

    contenu_encode = base64.urlsafe_b64encode(
        contenu.encode("utf-8")
    ).decode("utf-8")

    message = {
        "id": "email_en_erreur",
        "threadId": "thread_002",
        "labelIds": ["INBOX"],
        "payload": {
            "mimeType": "text/plain",
            "headers": [
                {
                    "name": "From",
                    "value": "client@email.com"
                }
            ],
            "body": {
                "data": contenu_encode
            }
        }
    }

    conversation = {
        "messages": [message]
    }

    service = FauxServiceGmail(conversation)

    demandes = gmail_service.lister_demandes_a_traiter(service)

    # L'email en erreur doit être récupéré.
    assert len(demandes) == 1
    assert demandes[0]["id"] == "email_en_erreur"
    assert demandes[0]["thread_id"] == "thread_002"
    assert "appartement à Mermoz" in demandes[0]["contenu"]
