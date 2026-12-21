"""Agenda : créneaux libres et visites des conseillers (Google Calendar)."""

from datetime import datetime, time, timedelta

import streamlit as st

from agent.calendar_service import (
    TIMEZONE,
    lister_creneaux_libres,
    rechercher_rendez_vous,
)
from agent.creneaux import JOURS, MOIS, maintenant_dakar
from interface.commun import NOMS_CONSEILLERS, formater_creneau, nom_conseiller
from interface.style import badge, e, entete, html, vide


@st.cache_data(ttl=60, show_spinner=False)
def _creneaux(numero, debut, fin):
    return lister_creneaux_libres(debut, fin, numero)


@st.cache_data(ttl=60, show_spinner=False)
def _visites(numero, debut, fin):
    return rechercher_rendez_vous(
        numero,
        datetime.combine(debut, time(0, 0), tzinfo=TIMEZONE).isoformat(),
        datetime.combine(fin, time(23, 59), tzinfo=TIMEZONE).isoformat(),
    )


def _jour(jour):
    return f"{JOURS[jour.weekday()].capitalize()} {jour.day} {MOIS[jour.month - 1]}"


def afficher():
    entete(
        "Google Calendar · Africa/Dakar",
        "Agenda des conseillers",
        "Visites de 45 minutes, du lundi au vendredi de 9 h à 18 h, le samedi de 9 h à 13 h. "
        "Les créneaux affichés sont ceux que l'agent peut proposer.",
    )

    aujourd_hui = maintenant_dakar().date()

    with st.container(border=True):
        c1, c2, c3 = st.columns([2, 2, 1], vertical_alignment="bottom")
        with c1:
            numero = st.segmented_control(
                "Conseiller", list(NOMS_CONSEILLERS),
                format_func=lambda n: f"🧑‍💼 {NOMS_CONSEILLERS[n]}",
                default=1,
            ) or 1
        with c2:
            periode = st.date_input(
                "Période",
                value=(aujourd_hui, aujourd_hui + timedelta(days=6)),
                min_value=aujourd_hui,
                max_value=aujourd_hui + timedelta(days=60),
                format="DD/MM/YYYY",
            )
        with c3:
            if st.button("🔄 Actualiser", width="stretch"):
                _creneaux.clear()
                _visites.clear()

    if not isinstance(periode, (list, tuple)) or len(periode) != 2:
        st.info("Choisissez une date de début et une date de fin.")
        return

    debut, fin = periode

    try:
        with st.spinner("Lecture de Google Calendar…"):
            libres = _creneaux(numero, debut, fin)
            visites = _visites(numero, debut, fin)
    except FileNotFoundError:
        st.error("Accès Google non configuré : voir la section « Configuration des accès Google » du README.")
        return
    except Exception as erreur:
        st.error(f"Google Calendar est indisponible : {erreur}")
        return

    gauche, droite = st.columns([3, 2], gap="large")

    with gauche:
        html(f'<div class="sk-titre-section">Créneaux libres de {e(nom_conseiller(numero))}</div>')

        maintenant = maintenant_dakar()
        par_jour = {}
        for creneau in libres:
            moment = datetime.fromisoformat(creneau["debut"])
            if moment < maintenant:
                continue
            par_jour.setdefault(moment.date(), []).append(moment)

        if not par_jour:
            vide("📭", "Aucun créneau libre", "Essayez une autre période ou un autre conseiller.")
        for jour, debuts in par_jour.items():
            with st.container(border=True):
                html(
                    f'<div style="display:flex;justify-content:space-between">'
                    f"<b>{e(_jour(jour))}</b>{badge(f'{len(debuts)} départs possibles', 'vert')}</div>"
                    '<div style="margin-top:8px">'
                    + "".join(
                        f'<span class="sk-pilule">{d.hour} h {d.minute:02d}</span>'
                        for d in debuts
                    )
                    + "</div>"
                )

    with droite:
        html('<div class="sk-titre-section">Visites planifiées</div>')
        if not visites:
            vide("🗓️", "Aucune visite", "Rien n'est prévu sur cette période.")
        for visite in visites:
            html(
                '<div class="sk-carte" style="border-left:4px solid #0F7A67">'
                f'<b>{e(visite["titre"])}</b><br>'
                f'<span class="sk-sous">🕒 {e(formater_creneau(visite["debut"], visite.get("fin")))}</span><br>'
                f'<span class="sk-muet">📍 {e(visite.get("adresse") or "Adresse non renseignée")}</span></div>'
            )
