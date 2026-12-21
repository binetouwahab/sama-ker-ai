"""Conversations : l'état de chaque fil Gmail, d'un message à l'autre."""

import streamlit as st

from database.database import (
    ETATS_CONVERSATION,
    lister_conversations,
    lister_traces,
)
from interface.commun import (
    COULEURS_ETAT,
    ETAPES_LISIBLES,
    date_lisible,
    formater_creneau,
    libelle_etat,
    nom_conseiller,
)
from interface.style import (
    badge,
    carte_bien,
    e,
    email,
    entete,
    html,
    liste_creneaux,
    vide,
)


def _frise(thread_id):
    etapes = list(reversed(lister_traces(thread_id, limite=200)))
    if not etapes:
        st.caption("Aucune trace pour ce fil.")
        return

    html(
        '<div class="sk-frise">'
        + "".join(
            f'<div class="sk-frise-el{" erreur" if t["statut"] == "erreur" else ""}">'
            f'<div class="sk-frise-titre">{e(ETAPES_LISIBLES.get(t["etape"], t["etape"]))}</div>'
            f'<div class="sk-frise-meta">{e(date_lisible(t["horodatage"]))}'
            f'{" · " + e(t["duree_ms"]) + " ms" if t.get("duree_ms") is not None else ""}</div>'
            + (
                f'<div class="sk-frise-detail">{e((t.get("details") or {}).get("erreur"))}</div>'
                if t["statut"] == "erreur" else ""
            )
            + "</div>"
            for t in etapes
        )
        + "</div>"
    )


def _detail(conversation):
    visite = conversation.get("visite") or {}
    demande = conversation.get("derniere_demande") or {}

    html(
        f'<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">'
        f'{badge(libelle_etat(conversation["etat"]), COULEURS_ETAT.get(conversation["etat"], "gris"))}'
        + (
            badge(f"Conseiller : {nom_conseiller(conversation['numero_conseiller'])}", "violet")
            if conversation.get("numero_conseiller") else ""
        )
        + f'<span class="sk-muet">Mis à jour le {e(date_lisible(conversation["maj_le"]))}</span></div>'
    )
    st.write("")

    if visite:
        html(
            '<div class="sk-carte" style="border-left:4px solid #0E7C66">'
            "<b>📅 Visite confirmée</b><br>"
            f'{e(formater_creneau(visite["debut"], visite.get("fin")))}<br>'
            f'<span class="sk-sous">📍 {e(visite.get("adresse"))} · avec '
            f'{e(nom_conseiller(visite.get("numero_conseiller")))}</span></div>'
        )
        if visite.get("lien"):
            st.link_button("Ouvrir dans Google Agenda", visite["lien"])

    gauche, droite = st.columns([3, 2], gap="large")

    with gauche:
        if demande:
            html('<div class="sk-titre-section" style="font-size:.95rem">Dernier message du client</div>')
            html(email(demande.get("expediteur"), demande.get("sujet"),
                       demande.get("contenu") or "—", demande.get("date")))

        criteres = conversation.get("criteres") or {}
        if any(criteres.values()):
            html('<div class="sk-titre-section" style="font-size:.95rem;margin-top:14px">Critères compris</div>')
            etiquettes = {
                "type_bien": "Type", "quartier": "Quartier",
                "loyer_max": "Budget max", "nombre_pieces": "Pièces",
            }
            html(" ".join(
                f'<span class="sk-pilule">{e(etiquettes[cle])} : {e(valeur)}</span>'
                for cle, valeur in criteres.items() if valeur is not None
            ))

        if conversation.get("creneaux"):
            html('<div class="sk-titre-section" style="font-size:.95rem;margin-top:14px">Créneaux proposés</div>')
            html(liste_creneaux(
                conversation["creneaux"], formater_creneau, choisi=visite.get("debut")
            ))

        if conversation.get("biens"):
            html('<div class="sk-titre-section" style="font-size:.95rem;margin-top:14px">Logements proposés</div>')
            colonnes = st.columns(2)
            for index, bien in enumerate(conversation["biens"]):
                with colonnes[index % 2]:
                    html(carte_bien(bien))

    with droite:
        html('<div class="sk-titre-section" style="font-size:.95rem">Trace du traitement</div>')
        with st.container(border=True, height=520):
            _frise(conversation["thread_id"])


def afficher():
    entete(
        "Suivi des fils Gmail",
        "Conversations",
        "L'état de chaque échange est conservé d'un message à l'autre : "
        "biens proposés, créneaux, conseiller et visite.",
    )

    conversations = lister_conversations()

    if not conversations:
        vide("💬", "Aucune conversation",
             "Les échanges apparaîtront ici après le premier relevé de la boîte.")
        return

    filtre = st.pills(
        "Étape",
        options=list(ETATS_CONVERSATION),
        format_func=lambda cle: ETATS_CONVERSATION[cle],
        selection_mode="multi",
        label_visibility="collapsed",
    )

    if filtre:
        conversations = [c for c in conversations if c["etat"] in filtre]

    if not conversations:
        st.caption("Aucune conversation à cette étape.")
        return

    options = {
        c["thread_id"]: (
            f"{c.get('nom_client') or c.get('expediteur') or 'Client'} — "
            f"{c.get('sujet') or '(sans objet)'} · {libelle_etat(c['etat'])}"
        )
        for c in conversations
    }

    choix = st.selectbox(
        "Conversation",
        options=list(options),
        format_func=options.get,
    )

    conversation = next(c for c in conversations if c["thread_id"] == choix)

    with st.container(border=True):
        _detail(conversation)
