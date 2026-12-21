"""Tableau de bord : vue d'ensemble de l'activité de l'agence."""

import json

import altair as alt
import pandas as pd
import streamlit as st

from agent.creneaux import maintenant_dakar, JOURS, MOIS
from database.database import (
    ETATS_CONVERSATION,
    lister_traces,
    statistiques_pipeline,
)
from interface.commun import ETAPES_LISIBLES, aller_a, date_lisible
from interface.style import SERIE, e, hero, html, kpi


ETAPES_PIPELINE = [
    ("01", "Email reçu", "Lecture Gmail", False),
    ("02", "Compréhension", "Classification + critères", False),
    ("03", "Catalogue", "Serveur MCP · SQLite", False),
    ("04", "Créneaux", "Google Calendar", False),
    ("05", "Brouillon", "Réponse dans le fil", False),
    ("06", "Validation", "Accord du conseiller", True),
    ("07", "Visite", "Agenda + confirmation", True),
]


def _salutation():
    heure = maintenant_dakar().hour
    if heure < 12:
        return "Bonjour"
    if heure < 18:
        return "Bon après-midi"
    return "Bonsoir"


def _resume_trace(trace):
    details = trace.get("details") or {}
    if not isinstance(details, dict):
        return ""
    if "erreur" in details:
        return str(details["erreur"])[:140]
    morceaux = []
    for cle in ("categorie", "sujet", "decision", "type", "biens", "creneaux"):
        if cle in details and details[cle] not in (None, [], ""):
            valeur = details[cle]
            if isinstance(valeur, list):
                valeur = f"{len(valeur)} élément(s)"
            morceaux.append(f"{cle} : {valeur}")
    return " · ".join(morceaux)[:160] or json.dumps(details, ensure_ascii=False)[:120]


def afficher():
    aujourd_hui = maintenant_dakar()
    date_texte = (
        f"{JOURS[aujourd_hui.weekday()].capitalize()} {aujourd_hui.day} "
        f"{MOIS[aujourd_hui.month - 1]} {aujourd_hui.year}"
    )

    stats = statistiques_pipeline()

    hero(
        f"{date_texte} · Sama Kër Immobilier",
        f"{_salutation()} 👋",
        "L'agent lit les demandes, cherche dans le catalogue, consulte "
        "l'agenda et prépare les réponses. Vous gardez la main sur "
        "chaque envoi et chaque visite.",
    )

    en_attente = stats["validations_en_attente"]

    colonnes = st.columns(4)
    tuiles = [
        kpi("Actions à valider", en_attente, "⏳",
            "Votre accord est attendu" if en_attente else "Rien en attente",
            alerte=en_attente > 0),
        kpi("Visites confirmées", stats["visites_confirmees"], "📅",
            "Inscrites dans l'agenda"),
        kpi("Emails traités", stats["emails_traites"], "✉️",
            f"{stats['emails_erreur']} en erreur, repris automatiquement"
            if stats["emails_erreur"] else "Aucune erreur en cours"),
        kpi("Biens disponibles", stats["biens_disponibles"], "🏘️",
            f"sur {stats['biens_total']} biens au catalogue"),
    ]
    for colonne, tuile in zip(colonnes, tuiles):
        with colonne:
            html(tuile)

    if en_attente:
        st.write("")
        colonne_texte, colonne_bouton = st.columns([4, 1])
        with colonne_texte:
            st.info(
                f"**{en_attente} action(s)** attendent votre validation : "
                "réponses aux clients, transferts ou créations de visite.",
                icon="✋",
            )
        with colonne_bouton:
            if st.button("Ouvrir la file ➜", type="primary",
                         width="stretch"):
                aller_a("validations")

    st.write("")
    html('<div class="sk-titre-section">Le parcours d\'une demande</div>')
    html(
        '<div class="sk-etapes">'
        + "".join(
            f'<div class="sk-etape{" humain" if humain else ""}">'
            f'<div class="sk-etape-num">ÉTAPE {num}{" · HUMAIN" if humain else ""}</div>'
            f'<div class="sk-etape-nom">{e(nom)}</div>'
            f'<div class="sk-etape-desc">{e(desc)}</div></div>'
            for num, nom, desc, humain in ETAPES_PIPELINE
        )
        + "</div>"
    )

    st.write("")
    gauche, droite = st.columns([3, 2], gap="large")

    with gauche:
        html('<div class="sk-titre-section">Conversations par étape</div>')
        par_etat = stats["conversations_par_etat"]

        if not par_etat:
            st.caption(
                "Aucune conversation pour l'instant. Relevez la boîte de "
                "réception pour traiter les premières demandes."
            )
        else:
            donnees = pd.DataFrame([
                {"Étape": libelle, "Conversations": par_etat.get(cle, 0)}
                for cle, libelle in ETATS_CONVERSATION.items()
                if par_etat.get(cle, 0) > 0
            ])

            graphique = (
                alt.Chart(donnees)
                .mark_bar(color=SERIE, cornerRadiusEnd=4, height=18)
                .encode(
                    x=alt.X("Conversations:Q", title=None,
                            axis=alt.Axis(tickMinStep=1, grid=True,
                                          gridColor="#EEF2F6", domain=False,
                                          labelColor="#64748B")),
                    y=alt.Y("Étape:N", sort="-x", title=None,
                            axis=alt.Axis(labelColor="#334155", labelFontSize=12,
                                          domain=False, ticks=False,
                                          labelLimit=220)),
                    tooltip=[alt.Tooltip("Étape:N"),
                             alt.Tooltip("Conversations:Q")],
                )
                .properties(height=max(140, 38 * len(donnees)))
                .configure_view(strokeWidth=0)
            )

            with st.container(border=True):
                st.altair_chart(graphique, width="stretch")
                with st.expander("Voir les chiffres"):
                    st.dataframe(donnees, hide_index=True,
                                 width="stretch")

    with droite:
        html('<div class="sk-titre-section">Activité récente</div>')
        dernieres = lister_traces(limite=12)

        with st.container(border=True, height=430):
            if not dernieres:
                st.caption("Le journal est vide pour le moment.")
            else:
                html(
                    '<div class="sk-frise">'
                    + "".join(
                        f'<div class="sk-frise-el{" erreur" if t["statut"] == "erreur" else ""}">'
                        f'<div class="sk-frise-titre">{e(ETAPES_LISIBLES.get(t["etape"], t["etape"]))}</div>'
                        f'<div class="sk-frise-meta">{e(date_lisible(t["horodatage"]))}'
                        f'{" · " + e(t["duree_ms"]) + " ms" if t.get("duree_ms") is not None else ""}</div>'
                        f'<div class="sk-frise-detail">{e(_resume_trace(t))}</div></div>'
                        for t in dernieres
                    )
                    + "</div>"
                )

