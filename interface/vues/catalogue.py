"""Catalogue : les 30 biens de l'agence, filtrables."""

import pandas as pd
import streamlit as st

from interface.commun import biens_catalogue
from interface.style import carte_bien, entete, html, kpi, montant, vide


def afficher():
    entete(
        "Serveur MCP · base SQLite",
        "Catalogue des biens",
        "La seule source utilisée par l'agent pour proposer des logements.",
    )

    biens = biens_catalogue()

    if not biens:
        vide("🏚️", "Catalogue vide",
             "Lancez `python -m database.initialiser_catalogue` pour créer les 30 biens.")
        return

    loyers = [b["loyer"] for b in biens]

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([1.2, 2, 2.2, 1.2])
        with c1:
            types = st.multiselect("Type", ["Appartement", "Maison"],
                                   default=["Appartement", "Maison"])
        with c2:
            quartiers = st.multiselect(
                "Quartier", sorted({b["quartier"] for b in biens}),
                placeholder="Tous les quartiers",
            )
        with c3:
            budget = st.slider(
                "Loyer maximum (FCFA / mois)",
                min_value=0, max_value=max(loyers), value=max(loyers),
                step=25_000, format="%d",
            )
        with c4:
            pieces = st.selectbox(
                "Pièces", ["Toutes"] + sorted({b["nombre_pieces"] for b in biens}),
                format_func=lambda v: v if v == "Toutes" else f"F{v}",
            )
        disponibles_seuls = st.toggle("Afficher uniquement les biens disponibles", value=True)

    filtres = [
        b for b in biens
        if b["type_bien"] in types
        and (not quartiers or b["quartier"] in quartiers)
        and b["loyer"] <= budget
        and (pieces == "Toutes" or b["nombre_pieces"] == pieces)
        and (b["disponible"] or not disponibles_seuls)
    ]

    st.write("")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        html(kpi("Biens correspondants", len(filtres), "🏘️", f"sur {len(biens)} au catalogue"))
    with k2:
        html(kpi("Loyer le plus bas",
                 montant(min((b["loyer"] for b in filtres), default=None)), "⬇️"))
    with k3:
        html(kpi("Loyer médian",
                 montant(pd.Series([b["loyer"] for b in filtres]).median()
                         if filtres else None), "≈"))
    with k4:
        html(kpi("Quartiers", len({b["quartier"] for b in filtres}), "📍"))

    st.write("")
    vue = st.segmented_control(
        "Affichage", ["Cartes", "Tableau"], default="Cartes",
        label_visibility="collapsed",
    )

    if not filtres:
        vide("🔍", "Aucun bien ne correspond",
             "C'est exactement ce que l'agent répond dans ce cas : il n'invente rien.")
        return

    if vue == "Tableau":
        tableau = pd.DataFrame(filtres).rename(columns={
            "id": "Réf.", "type_bien": "Type", "quartier": "Quartier",
            "adresse": "Adresse", "loyer": "Loyer (FCFA)",
            "nombre_pieces": "Pièces", "disponible": "Disponible",
        })
        st.dataframe(
            tableau, hide_index=True, width="stretch",
            column_config={
                "Loyer (FCFA)": st.column_config.NumberColumn(format="%d"),
                "Disponible": st.column_config.CheckboxColumn(),
            },
        )
        return

    colonnes = st.columns(3)
    for index, bien in enumerate(sorted(filtres, key=lambda b: b["loyer"])):
        with colonnes[index % 3]:
            html(carte_bien(bien))
