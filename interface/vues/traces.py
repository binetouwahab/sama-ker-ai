"""Traces : le journal de chaque étape du pipeline."""

import json

import pandas as pd
import streamlit as st

from database.database import lister_traces
from interface.commun import ETAPES_LISIBLES, date_lisible
from interface.style import entete, kpi, html, vide


def afficher():
    entete(
        "Observabilité",
        "Traces et journal",
        "Chaque étape est consignée : outil appelé, résultat, durée et erreurs.",
    )

    traces = lister_traces(limite=2000)

    if not traces:
        vide("🧾", "Journal vide", "Les traces apparaîtront dès le premier traitement.")
        return

    erreurs = [t for t in traces if t["statut"] == "erreur"]
    fils = {t["thread_id"] for t in traces if t["thread_id"]}
    durees = [
        t["duree_ms"] for t in traces
        if t["etape"] == "traitement_termine" and t.get("duree_ms") is not None
    ]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        html(kpi("Étapes consignées", len(traces), "🧾"))
    with c2:
        html(kpi("Fils Gmail suivis", len(fils), "🧵"))
    with c3:
        html(kpi("Erreurs", len(erreurs), "⚠️", alerte=bool(erreurs)))
    with c4:
        html(kpi(
            "Temps moyen par email",
            f"{sum(durees) / len(durees) / 1000:.1f} s" if durees else "—",
            "⏱️",
        ))

    st.write("")

    with st.container(border=True):
        f1, f2, f3 = st.columns(3)
        with f1:
            fil = st.selectbox("Fil Gmail", ["Tous"] + sorted(fils))
        with f2:
            etapes = st.multiselect(
                "Étapes", sorted({t["etape"] for t in traces}),
                format_func=lambda cle: ETAPES_LISIBLES.get(cle, cle),
                placeholder="Toutes les étapes",
            )
        with f3:
            erreurs_seules = st.toggle("Erreurs uniquement")

    filtrees = [
        t for t in traces
        if (fil == "Tous" or t["thread_id"] == fil)
        and (not etapes or t["etape"] in etapes)
        and (not erreurs_seules or t["statut"] == "erreur")
    ]

    tableau = pd.DataFrame([
        {
            "Horodatage": date_lisible(t["horodatage"]),
            "Étape": ETAPES_LISIBLES.get(t["etape"], t["etape"]),
            "Statut": "❌ erreur" if t["statut"] == "erreur" else "✅ ok",
            "Durée (ms)": t.get("duree_ms"),
            "Fil": t.get("thread_id"),
            "Détails": json.dumps(t.get("details"), ensure_ascii=False)
            if t.get("details") is not None else "",
        }
        for t in filtrees
    ])

    st.dataframe(
        tableau, hide_index=True, width="stretch", height=480,
        column_config={
            "Détails": st.column_config.TextColumn(width="large"),
            "Durée (ms)": st.column_config.NumberColumn(format="%d"),
        },
    )

    st.download_button(
        "⬇️ Exporter les traces (JSON)",
        data=json.dumps(filtrees, ensure_ascii=False, indent=2, default=str),
        file_name="traces_sama_ker.json",
        mime="application/json",
    )
