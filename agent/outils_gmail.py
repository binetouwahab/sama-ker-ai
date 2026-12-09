
from langchain_core.tools import tool
from langgraph.types import interrupt

from agent.gmail_service import (
    obtenir_service_gmail,
    envoyer_brouillon_valide
)


@tool
def envoyer_reponse_avec_validation(id_brouillon: str) -> str:
    """
    Envoyer une réponse Gmail uniquement après
    une validation humaine explicite.
    """

    # 1. Demander l'autorisation humaine.
    decision = interrupt({
        "message": "Un email est prêt à être envoyé.",
        "id_brouillon": id_brouillon,
        "question": "Autorisez-vous l'envoi de cette réponse au client ?"
    })

    # 2. Vérifier la décision.
    if (
        not isinstance(decision, dict)
        or decision.get("approuve") is not True
    ):
        return (
            "Envoi refusé. "
            "Le brouillon Gmail n'a pas été envoyé."
        )

    # 3. Envoyer uniquement après approbation.
    service = obtenir_service_gmail()

    resultat = envoyer_brouillon_valide(
        service,
        id_brouillon,
        validation_humaine=True
    )

    return (
        "Email envoyé avec succès. "
        f"Identifiant du message envoyé : {resultat['id']}."
    )
