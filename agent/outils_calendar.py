
from datetime import date

from langchain_core.tools import tool
from langgraph.types import interrupt
from agent.calendar_service import (
    creer_rendez_vous,
    lister_creneaux_libres,
    modifier_rendez_vous,
    annuler_rendez_vous,
    rechercher_rendez_vous
)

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



@tool
def rechercher_rendez_vous_visite(
    numero_conseiller: int,
    date_debut: str,
    date_fin: str,
    nom_client: str = ""
) -> list:
    """
    Rechercher les rendez-vous d'un conseiller sur une période.

    Le nom du client est facultatif.
    Les dates doivent contenir un fuseau horaire.
    """

    return rechercher_rendez_vous(
        numero_conseiller=numero_conseiller,
        date_debut=date_debut,
        date_fin=date_fin,
        nom_client=nom_client or None
    )


@tool
def modifier_visite_avec_validation(
    numero_conseiller: int,
    event_id: str,
    nouveau_debut: str
) -> str:
    """
    Demander une validation humaine avant de déplacer
    un rendez-vous existant dans Google Calendar.
    """

    # 1. Mettre l'agent en pause pour demander l'autorisation
    decision = interrupt({
        "message": "Une modification de rendez-vous est demandée.",
        "conseiller": numero_conseiller,
        "identifiant_rendez_vous": event_id,
        "nouveau_debut": nouveau_debut,
        "question": "Autorisez-vous le déplacement de ce rendez-vous ?"
    })

    # 2. Vérifier la décision humaine
    if not isinstance(decision, dict) or decision.get("approuve") is not True:
        return (
            "La modification a été refusée. "
            "Le rendez-vous reste inchangé."
        )

    # 3. Modifier uniquement après approbation
    resultat = modifier_rendez_vous(
        numero_conseiller=numero_conseiller,
        event_id=event_id,
        nouveau_debut=nouveau_debut
    )

    return (
        f"Rendez-vous modifié avec succès : {resultat['titre']}. "
        f"Nouveau début : {resultat['debut']}. "
        f"Nouvelle fin : {resultat['fin']}."
    )


@tool
def annuler_visite_avec_validation(
    numero_conseiller: int,
    event_id: str
) -> str:
    """
    Demander une validation humaine avant d'annuler
    un rendez-vous dans Google Calendar.
    """

    # 1. Demander l'autorisation humaine
    decision = interrupt({
        "message": "Une annulation de rendez-vous est demandée.",
        "conseiller": numero_conseiller,
        "identifiant_rendez_vous": event_id,
        "question": "Autorisez-vous l'annulation de ce rendez-vous ?"
    })

    # 2. Vérifier la décision
    if not isinstance(decision, dict) or decision.get("approuve") is not True:
        return (
            "L'annulation a été refusée. "
            "Le rendez-vous reste inchangé."
        )

    # 3. Annuler uniquement après approbation
    resultat = annuler_rendez_vous(
        numero_conseiller=numero_conseiller,
        event_id=event_id
    )

    return (
        f"Rendez-vous annulé avec succès : {resultat['titre']}."
    )