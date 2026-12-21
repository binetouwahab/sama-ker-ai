"""
Interface des conseillers de Sama Kër Immobilier.

Lancement, depuis la racine du projet :
    streamlit run interface/app.py
"""

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

import streamlit as st  # noqa: E402

st.set_page_config(
    page_title="Sama Kër AI · Espace conseillers",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="expanded",
)

from database.database import statistiques_pipeline  # noqa: E402
from interface.commun import initialiser_base  # noqa: E402
from interface.style import appliquer_style, html  # noqa: E402
from interface.vues import (  # noqa: E402
    agenda,
    assistant,
    boite,
    catalogue,
    conversations,
    tableau_de_bord,
    traces,
    validations,
)


appliquer_style()
initialiser_base()

en_attente = statistiques_pipeline()["validations_en_attente"]

with st.sidebar:
    html(
        '<div class="sk-logo"><div class="sk-logo-mark">🏡</div><div>'
        '<div class="sk-logo-titre">Sama Kër AI</div>'
        '<div class="sk-logo-sous">Espace conseillers · Dakar</div>'
        "</div></div>"
    )

pages = {
    "Pilotage": [
        st.Page(tableau_de_bord.afficher, title="Tableau de bord",
                icon="📊", url_path="tableau-de-bord", default=True),
        st.Page(validations.afficher,
                title=f"Validations ({en_attente})" if en_attente else "Validations",
                icon="✅", url_path="validations"),
        st.Page(boite.afficher, title="Boîte de réception",
                icon="📥", url_path="boite"),
    ],
    "Suivi": [
        st.Page(conversations.afficher, title="Conversations",
                icon="💬", url_path="conversations"),
        st.Page(agenda.afficher, title="Agenda des conseillers",
                icon="📅", url_path="agenda"),
        st.Page(traces.afficher, title="Traces et journal",
                icon="🧾", url_path="traces"),
    ],
    "Outils": [
        st.Page(catalogue.afficher, title="Catalogue",
                icon="🏘️", url_path="catalogue"),
        st.Page(assistant.afficher, title="Assistant IA",
                icon="🤖", url_path="assistant"),
    ],
}

# Permet à une page d'ouvrir une autre page (ex. : « Ouvrir la file »).
st.session_state["pages_sk"] = {
    page.url_path: page for groupe in pages.values() for page in groupe
}

navigation = st.navigation(pages)

with st.sidebar:
    html(
        '<div class="sk-regle"><b>Règles de l\'agence</b><br>'
        "Aucun email ne part et aucune visite n'est créée sans "
        "l'accord d'un conseiller. Les réponses s'appuient "
        "uniquement sur le catalogue et l'agenda.</div>"
    )

navigation.run()
