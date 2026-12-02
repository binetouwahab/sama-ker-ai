
from langchain_core.tools import tool
from langgraph.types import interrupt

from agent.calendar_service import creer_rendez_vous

from datetime import date

from agent.calendar_service import lister_creneaux_libres

@tool
def reserver_visite_avec_validation(
    numero_conseiller: int,
    debut: str,
    nom_client: str,
    adresse_bien: str
) -> str:
    """
    Demander l'autorisation humaine avant de réserver
    une visite immobilière dans Google Calendar.
    """

    # 1. Mettre l'agent en pause et demander une autorisation
    decision = interrupt({
        "message": "Une réservation de visite est demandée.",
        "conseiller": numero_conseiller,
        "debut": debut,
        "client": nom_client,
        "adresse": adresse_bien,
        "question": "Autorisez-vous la création de ce rendez-vous ?"
    })

    # 2. Vérifier la réponse humaine
    if not isinstance(decision, dict) or decision.get("approuve") is not True:
        return "La réservation a été refusée. Aucun rendez-vous n'a été créé."

    # 3. Créer le rendez-vous uniquement après approbation
    resultat = creer_rendez_vous(
        numero_conseiller=numero_conseiller,
        debut=debut,
        nom_client=nom_client,
        adresse_bien=adresse_bien
    )

    return (
        f"Rendez-vous créé avec succès : {resultat['titre']}. "
        f"Début : {resultat['debut']}. "
        f"Fin : {resultat['fin']}."
    )




@tool
def rechercher_creneaux_visite(
    date_debut: str,
    date_fin: str,
    numero_conseiller: int
) -> list:
    """
    Rechercher les créneaux libres d'un conseiller
    entre deux dates au format AAAA-MM-JJ.
    """

    debut = date.fromisoformat(date_debut)
    fin = date.fromisoformat(date_fin)

    return lister_creneaux_libres(
        date_debut=debut,
        date_fin=fin,
        numero_conseiller=numero_conseiller
    )
