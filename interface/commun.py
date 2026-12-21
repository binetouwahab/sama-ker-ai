"""Fonctions partagées par les pages de l'interface."""

from datetime import datetime

import streamlit as st

from agent.calendar_service import TIMEZONE
from agent.creneaux import formater_creneau, nom_conseiller, NOMS_CONSEILLERS
from database.database import (
    ETATS_CONVERSATION,
    creer_tables,
    obtenir_tous_les_biens,
)


TYPES_ACTION = {
    "reponse_client": ("✉️", "Réponse au client", "bleu"),
    "transfert_conseiller": ("🧑‍💼", "Transfert à un conseiller", "violet"),
    "creation_visite": ("📅", "Création de visite", "vert"),
}

COULEURS_ETAT = {
    "reponse_a_valider": "sable",
    "proposition_envoyee": "bleu",
    "confirmation_a_valider": "sable",
    "visite_confirmee": "vert",
    "precision_demandee": "gris",
    "repondu": "gris",
    "transfert_a_valider": "sable",
    "transmise_conseiller": "violet",
    "refusee": "rouge",
}

CATEGORIES = {
    "recherche_logement": ("Recherche de logement", "bleu"),
    "confirmation_visite": ("Confirmation de visite", "vert"),
    "demande_conseiller": ("Demande pour un conseiller", "violet"),
    "hors_perimetre": ("Hors périmètre", "rouge"),
    "conversation_incomplete": ("Demande incomplète", "gris"),
    "creneau_indisponible": ("Créneau indisponible", "sable"),
    "precision_creneau": ("Précision du créneau", "gris"),
    "precision_bien": ("Précision du logement", "gris"),
}

ETAPES_LISIBLES = {
    "email_recu": "Email reçu",
    "historique": "Lecture du fil Gmail",
    "analyse_confirmation": "Analyse de la réponse du client",
    "classification": "Classification de la demande",
    "extraction_criteres": "Extraction des critères",
    "recherche_catalogue": "Recherche dans le catalogue (MCP)",
    "preference_creneau": "Compréhension de la préférence horaire",
    "recherche_creneaux": "Recherche de créneaux (Google Calendar)",
    "verification_creneau": "Vérification du créneau choisi",
    "redaction_reponse": "Rédaction de la réponse",
    "creation_brouillon": "Brouillon Gmail créé",
    "creation_transfert": "Brouillon de transfert créé",
    "validation_demandee": "Validation demandée au conseiller",
    "decision_conseiller": "Décision du conseiller",
    "creation_visite": "Visite inscrite dans l'agenda",
    "action_executee": "Action exécutée",
    "traitement_termine": "Traitement terminé",
}


@st.cache_resource(show_spinner=False)
def initialiser_base():
    creer_tables()
    return True


@st.cache_resource(show_spinner="Connexion à Gmail…")
def service_gmail():
    from agent.gmail_service import obtenir_service_gmail
    return obtenir_service_gmail()


def obtenir_service_gmail_ou_erreur():
    """Retourner le service Gmail, ou afficher une aide claire."""

    try:
        return service_gmail()
    except FileNotFoundError:
        st.error(
            "Le fichier `credentials/credentials.json` est introuvable. "
            "Suivez la section « Configuration des accès Google » du README."
        )
    except Exception as erreur:
        st.error(f"Connexion à Gmail impossible : {erreur}")
    return None


def biens_catalogue():
    initialiser_base()
    return [
        {
            "id": ligne[0],
            "type_bien": ligne[1],
            "quartier": ligne[2],
            "adresse": ligne[3],
            "loyer": ligne[4],
            "nombre_pieces": ligne[5],
            "disponible": bool(ligne[6]),
        }
        for ligne in obtenir_tous_les_biens()
    ]


def libelle_etat(etat):
    return ETATS_CONVERSATION.get(etat, etat or "—")


def date_lisible(horodatage: str | None) -> str:
    """Horodatage ISO (UTC) affiché à l'heure de Dakar."""

    if not horodatage:
        return "—"
    try:
        moment = datetime.fromisoformat(horodatage)
    except ValueError:
        return horodatage
    if moment.tzinfo is None:
        return moment.strftime("%d/%m/%Y %H:%M")
    return moment.astimezone(TIMEZONE).strftime("%d/%m/%Y à %H:%M")


def aller_a(nom_page: str):
    """Ouvrir une autre page de la navigation (voir interface/app.py)."""

    page = st.session_state.get("pages_sk", {}).get(nom_page)
    if page is not None:
        st.switch_page(page)


__all__ = [
    "aller_a",
    "CATEGORIES", "COULEURS_ETAT", "ETAPES_LISIBLES", "NOMS_CONSEILLERS",
    "TYPES_ACTION", "biens_catalogue", "date_lisible", "formater_creneau",
    "initialiser_base", "libelle_etat", "nom_conseiller",
    "obtenir_service_gmail_ou_erreur",
]
