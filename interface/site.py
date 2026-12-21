"""
Site public de Sama Kër AI : recherche de logement et assistant.

Lancement, depuis la racine du projet :
    streamlit run interface/site.py

L'espace des conseillers (validations, traces…) reste une application
séparée : streamlit run interface/app.py
"""

import sys
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

import streamlit as st  # noqa: E402

ASSETS = Path(__file__).resolve().parent / "assets"

st.set_page_config(
    page_title="Sama Kër AI · Trouvez votre prochain chez-vous",
    page_icon=str(ASSETS / "logo_icone.svg"),
    layout="wide",
    initial_sidebar_state="collapsed",
)

from interface.site_donnees import email_agence, informations_agence  # noqa: E402
from interface.site_ui import appliquer_style, e, html  # noqa: E402
from interface.site_vues import accueil, assistant, fiche, logements  # noqa: E402


appliquer_style()

st.logo(
    str(ASSETS / "logo.svg"),
    size="large",
)

pages = [
    st.Page(accueil.afficher, title="Accueil", url_path="accueil", default=True),
    st.Page(logements.afficher, title="Logements", url_path="logements"),
    st.Page(assistant.afficher, title="Assistant IA", url_path="assistant"),
    st.Page(fiche.afficher, title="Logement", url_path="logement", visibility="hidden"),
]

st.session_state["pages_site"] = {page.url_path: page for page in pages}

navigation = st.navigation(pages, position="top")
navigation.run()


def pied_de_page():
    infos = informations_agence()
    horaires = "".join(f"<li>{e(h)}</li>" for h in infos.get("Horaires de visite", []))
    conditions = "".join(f"<li>{e(c)}</li>" for c in infos.get("Conditions de location", []))
    adresse = email_agence()
    contact = (
        f'<a href="mailto:{e(adresse)}">✉️ {e(adresse)}</a>'
        if adresse else '<p>Écrivez-nous depuis la fiche d\'un logement.</p>'
    )

    html(
        '<div class="sk-pied" role="contentinfo">'
        '<div class="sk-pied-grille">'
        '<div><div class="sk-marque">'
        '<svg width="40" height="40" viewBox="0 0 48 48" aria-hidden="true"><rect x="2" y="2" width="44" height="44" rx="13" fill="#1C3A5C"/>'
        '<path d="M12 25 L24 14 L36 25 V35 a2 2 0 0 1 -2 2 H14 a2 2 0 0 1 -2 -2 Z" fill="#159B83"/>'
        '<path d="M20.5 37 v-7 a3.5 3.5 0 0 1 7 0 v7" fill="#1C3A5C"/><circle cx="35" cy="13" r="4" fill="#D5AE70"/></svg>'
        "<b>Sama Kër AI</b></div>"
        "<p>Agence de location à Dakar. Un assistant intelligent qui répond à partir "
        "de notre catalogue et de l'agenda de nos conseillers, et un conseiller qui "
        "valide chaque réponse et chaque visite.</p></div>"
        '<div><h5>Explorer</h5><a href="/" target="_self">Accueil</a>'
        '<a href="/logements" target="_self">Tous les logements</a>'
        '<a href="/assistant" target="_self">Assistant IA</a></div>'
        f"<div><h5>Horaires de visite</h5><ul>{horaires}</ul></div>"
        f"<div><h5>Conditions de location</h5><ul>{conditions}</ul>"
        f'<h5 style="margin-top:18px">Contact</h5>{contact}</div>'
        "</div>"
        f'<div class="sk-pied-bas"><span>© {date.today().year} Sama Kër Immobilier · Dakar, Sénégal</span>'
        "<span>Aucun email n'est envoyé et aucune visite n'est créée sans l'accord d'un conseiller.</span></div>"
        "</div>"
    )


pied_de_page()
