"""Données réelles utilisées par le site public."""

import os
import re
from datetime import timedelta
from urllib.parse import quote

import streamlit as st
from dotenv import load_dotenv

from agent.calendar_service import BASE_DIR
from interface.commun import biens_catalogue

load_dotenv(BASE_DIR / ".env")


@st.cache_data(ttl=60, show_spinner=False)
def catalogue():
    return biens_catalogue()


def bien_par_id(identifiant):
    try:
        identifiant = int(identifiant)
    except (TypeError, ValueError):
        return None
    return next((b for b in catalogue() if b["id"] == identifiant), None)


@st.cache_data(show_spinner=False)
def informations_agence():
    """
    Lire la ressource MCP « agence://informations » (horaires,
    zones couvertes, conditions) : la même source que l'agent.
    """

    from mcp_server.server import informations_agence as ressource

    texte = ressource()
    sections, courante = {}, None

    for ligne in texte.splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.isupper():
            continue
        if ligne.endswith(":"):
            courante = ligne[:-1].strip()
            sections[courante] = []
        elif courante:
            sections[courante].append(ligne.lstrip("- ").strip())

    zones = " ".join(sections.get("Zones couvertes", []))
    sections["Zones couvertes"] = [
        z.strip().rstrip(".") for z in re.split(r",| et ", zones) if z.strip()
    ]
    return sections


def email_agence():
    adresse = (os.getenv("AGENCE_EMAIL") or "").strip()
    return adresse if "@" in adresse else None


def lien_demande_visite(bien, creneau=None):
    """
    Email pré-rempli vers la boîte de l'agence : il entre dans le
    pipeline réel (lecture, proposition de créneaux, validation).
    """

    adresse = email_agence()
    if not adresse:
        return None

    sujet = f"Demande de visite - {bien['type_bien']} {bien['quartier']} (réf. {bien['id']})"
    corps = (
        "Bonjour,\n\n"
        f"Je souhaite visiter le logement réf. {bien['id']} : {bien['type_bien'].lower()} "
        f"de {bien['nombre_pieces']} pièces à {bien['quartier']} ({bien['adresse']}), "
        f"loyer de {bien['loyer']} FCFA par mois.\n\n"
        + (f"Je serais disponible le {creneau}.\n\n" if creneau else
           "Mes disponibilités : \n\n")
        + "Nom : \nTéléphone : \n\nMerci."
    )
    return f"mailto:{adresse}?subject={quote(sujet)}&body={quote(corps)}"


@st.cache_data(ttl=120, show_spinner=False)
def prochaines_disponibilites(jours=6, nombre=6):
    """
    Créneaux de visite réellement libres dans Google Calendar,
    tous conseillers confondus. Retourne None si l'agenda n'est
    pas accessible.

    L'agenda n'est consulté que si un jeton OAuth existe déjà :
    sinon la fenêtre d'autorisation Google bloquerait la page.
    """

    from agent.calendar_service import FICHIER_TOKEN, lister_creneaux_libres
    from agent.creneaux import choisir_creneaux, maintenant_dakar

    if not FICHIER_TOKEN.exists():
        return None

    debut = maintenant_dakar().date() + timedelta(days=1)
    tous = {}

    try:
        for numero in (1, 2, 3):
            libres = lister_creneaux_libres(debut, debut + timedelta(days=jours), numero)
            for creneau in choisir_creneaux(libres, nombre=nombre):
                tous.setdefault(creneau["debut"], creneau)
    except Exception:
        return None

    return [tous[cle] for cle in sorted(tous)][:nombre]


def lien_carte(bien):
    requete = quote(f"{bien['adresse']}, {bien['quartier']}, Dakar, Sénégal")
    return f"https://www.google.com/maps/search/?api=1&query={requete}"
