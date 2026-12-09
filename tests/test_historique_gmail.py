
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
