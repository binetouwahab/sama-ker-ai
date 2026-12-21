"""Catalogue des logements, avec filtres."""

import streamlit as st

from interface.site_donnees import catalogue
from interface.site_ui import e, grille_cartes, entete_section, espace, etat_vide, html, montant


TRIS = {
    "Loyer croissant": (lambda b: b["loyer"], False),
    "Loyer décroissant": (lambda b: b["loyer"], True),
    "Plus de pièces": (lambda b: b["nombre_pieces"], True),
    "Quartier (A → Z)": (lambda b: b["quartier"], False),
}


def _parametre_entier(nom):
    try:
        return int(st.query_params.get(nom))
    except (TypeError, ValueError):
        return None


def _filtres(biens):
    """Filtres initialisés depuis l'URL (recherche de la page d'accueil)."""

    quartiers = sorted({b["quartier"] for b in biens})
    loyer_max = max(b["loyer"] for b in biens)

    # Une nouvelle recherche depuis l'accueil réinitialise les filtres.
    recherche = repr(sorted(st.query_params.to_dict().items()))
    if st.session_state.get("filtres_initialises") != recherche:
        quartier = st.query_params.get("quartier")
        st.session_state["f_quartiers"] = [quartier] if quartier in quartiers else []
        type_url = st.query_params.get("type")
        st.session_state["f_types"] = [type_url] if type_url in ("Appartement", "Maison") else ["Appartement", "Maison"]
        st.session_state["f_budget"] = min(_parametre_entier("budget") or loyer_max, loyer_max)
        pieces = _parametre_entier("pieces")
        st.session_state["f_pieces"] = pieces if pieces in (2, 3, 4, 5) else "Toutes"
        st.session_state["f_dispo"] = True
        st.session_state["filtres_initialises"] = recherche

    with st.container(border=True, key="filtres"):
        c1, c2, c3 = st.columns([2.2, 2, 1.4])
        with c1:
            st.multiselect("📍 Localisation", quartiers, key="f_quartiers",
                           placeholder="Tous les quartiers")
        with c2:
            st.slider("💰 Budget mensuel maximum", min_value=100_000, max_value=loyer_max,
                      step=25_000, key="f_budget", format="%d F")
        with c3:
            st.pills("🏠 Type", ["Appartement", "Maison"], selection_mode="multi", key="f_types")

        c4, c5, c6, c7 = st.columns([2.2, 1.2, 1.4, .8], vertical_alignment="bottom")
        with c4:
            st.segmented_control("▦ Nombre de pièces (minimum)", ["Toutes", 2, 3, 4, 5], key="f_pieces",
                                 format_func=lambda p: p if p == "Toutes" else f"{p}+")
        with c5:
            st.toggle("Disponibles uniquement", key="f_dispo")
        with c6:
            tri = st.selectbox("Trier par", list(TRIS), label_visibility="collapsed")
        with c7:
            if st.button("Effacer", width="stretch", help="Réinitialiser tous les filtres"):
                del st.session_state["filtres_initialises"]
                st.query_params.clear()
                st.rerun()

    s = st.session_state
    pieces_min = s["f_pieces"] if isinstance(s["f_pieces"], int) else 0
    resultats = [
        b for b in biens
        if (not s["f_quartiers"] or b["quartier"] in s["f_quartiers"])
        and b["loyer"] <= s["f_budget"]
        and (not s["f_types"] or b["type_bien"] in s["f_types"])
        and b["nombre_pieces"] >= pieces_min
        and (b["disponible"] or not s["f_dispo"])
    ]
    cle, inverse = TRIS[tri]
    return sorted(resultats, key=cle, reverse=inverse)


def afficher():
    biens = catalogue()

    entete_section(
        "Catalogue",
        "Les logements de l'agence",
        "Filtrez par quartier, budget et type de logement. Chaque fiche présente les "
        "informations du catalogue, sans approximation.",
    )
    espace(16)

    if not biens:
        etat_vide("🏚️", "Catalogue indisponible", "Le catalogue n'a pas encore été initialisé.")
        return

    resultats = _filtres(biens)
    espace(8)

    if not resultats:
        etat_vide(
            "🔍", "Aucun logement ne correspond",
            "Essayez d'élargir le budget ou de retirer un quartier. Vous pouvez aussi "
            "décrire votre besoin à l'assistant.",
        )
        espace(12)
        _, milieu, _ = st.columns([1, 1, 1])
        with milieu:
            st.page_link(st.session_state["pages_site"]["assistant"], label="✦ Demander à l'assistant")
        return

    html(
        f'<p style="color:#5B6673;margin:4px 0 16px 0"><b style="color:#142B45">{len(resultats)}</b> '
        f'logement{"s" if len(resultats) > 1 else ""} · loyers de '
        f'<b style="color:#142B45">{e(montant(min(b["loyer"] for b in resultats)))}</b> à '
        f'<b style="color:#142B45">{e(montant(max(b["loyer"] for b in resultats)))}</b></p>'
    )

    grille_cartes(resultats)
