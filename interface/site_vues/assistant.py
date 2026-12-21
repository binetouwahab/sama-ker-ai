"""
Assistant conversationnel du site public.

Il utilise l'agent LangGraph du projet, branché sur le serveur MCP
du catalogue. Les logements affichés en cartes sont les résultats
réels des outils, pas une interprétation du texte du modèle.

Le site public ne peut jamais approuver une action sensible :
si l'agent demande une validation (réservation, déplacement,
annulation, envoi), rien n'est exécuté et le client est orienté
vers la demande de visite, traitée par un conseiller.
"""

import asyncio
import uuid
from pathlib import Path

import httpx
import streamlit as st

from interface.site_ui import carte_logement, e, html

AVATAR_AGENT = str(Path(__file__).resolve().parent.parent / "assets" / "logo_icone.svg")
AVATAR_CLIENT = "🙂"

SUGGESTIONS = [
    ("🏢", "Un F3 à Mermoz à moins de 400 000 F"),
    ("🌊", "Une maison à Ngor ou aux Almadies"),
    ("💰", "Un appartement à moins de 200 000 F"),
    ("📅", "Comment organiser une visite ?"),
]

MESSAGE_VALIDATION = (
    "Pour fixer ou modifier une visite, l'accord d'un conseiller est obligatoire : "
    "**rien n'a été réservé**. Ouvrez la fiche du logement et cliquez sur "
    "**« Demander une visite »** : un conseiller vous répondra avec des créneaux "
    "disponibles et confirmera le rendez-vous."
)

MESSAGE_ERREUR = (
    "Je n'ai pas pu terminer cette recherche. Pouvez-vous reformuler votre demande, "
    "en précisant par exemple le quartier, le type de logement ou le budget ?"
)


@st.cache_data(ttl=15, show_spinner=False)
def serveur_disponible() -> bool:
    from agent.graph import URL_SERVEUR_MCP

    try:
        httpx.get(URL_SERVEUR_MCP, timeout=1.5)
        return True
    except httpx.HTTPError:
        return False


def _nouvelle_conversation():
    st.session_state["fil_site"] = f"site-{uuid.uuid4()}"
    st.session_state["conversation_site"] = []


def _interroger(question):
    from agent.graph import executer_agent

    try:
        return asyncio.run(executer_agent(st.session_state["fil_site"], question=question))
    except Exception:
        return {"statut": "erreur"}


def _afficher_message(message):
    avatar = AVATAR_AGENT if message["role"] == "assistant" else AVATAR_CLIENT
    with st.chat_message(message["role"], avatar=avatar):
        if message.get("type") == "validation":
            html(f'<div class="sk-note">🔒 {e("Validation par un conseiller requise")}</div>')
        st.markdown(message["contenu"])

        biens = message.get("biens") or []
        if biens:
            visibles = biens[:4]
            html(
                '<div style="margin-top:10px">'
                + "".join(carte_logement(b, mini=True, nouvel_onglet=True) for b in visibles)
                + "</div>"
            )
            if len(biens) > len(visibles):
                st.caption(f"+ {len(biens) - len(visibles)} autre(s) logement(s) — voir la page Logements.")


def _repondre(question):
    conversation = st.session_state["conversation_site"]
    conversation.append({"role": "user", "contenu": question})
    _afficher_message(conversation[-1])

    with st.chat_message("assistant", avatar=AVATAR_AGENT):
        attente = st.empty()
        attente.markdown(
            '<div class="sk-ecrit" aria-label="L\'assistant consulte le catalogue"><i></i><i></i><i></i></div>'
            '<span style="color:#5B6673;font-size:.85rem;margin-left:10px">Je consulte le catalogue…</span>',
            unsafe_allow_html=True,
        )
        resultat = _interroger(question)
        attente.empty()

    statut = resultat.get("statut")

    if statut == "termine":
        conversation.append({
            "role": "assistant",
            "contenu": resultat.get("reponse") or MESSAGE_ERREUR,
            "biens": resultat.get("biens") or [],
        })
    elif statut == "validation_requise":
        conversation.append({"role": "assistant", "type": "validation", "contenu": MESSAGE_VALIDATION})
        # L'action reste en suspens côté agent : on repart sur un nouveau fil
        # pour que le client puisse continuer à poser des questions.
        st.session_state["fil_site"] = f"site-{uuid.uuid4()}"
    else:
        conversation.append({"role": "assistant", "contenu": MESSAGE_ERREUR})

    st.rerun()


def afficher():
    if "conversation_site" not in st.session_state:
        _nouvelle_conversation()

    en_ligne = serveur_disponible()
    conversation = st.session_state["conversation_site"]

    _, centre, _ = st.columns([1, 6, 1])

    with centre:
        statut = (
            '<span class="sk-statut ok"><i></i>Assistant en ligne</span>' if en_ligne
            else '<span class="sk-statut ko"><i></i>Assistant momentanément indisponible</span>'
        )

        if not conversation:
            html(
                '<div class="sk-accueil-chat sk-apparait">'
                '<div class="sk-orbe"><span style="color:#D5AE70" aria-hidden="true">✦</span></div>'
                f"{statut}"
                '<h1 style="font-size:clamp(1.9rem,4vw,2.7rem);margin:14px 0 8px 0;font-weight:600">'
                "Que recherchez-vous&nbsp;?</h1>"
                '<p class="sk-chapo" style="margin:0 auto">Décrivez le logement idéal : quartier, budget, '
                "type, nombre de pièces. Je réponds uniquement à partir du catalogue de l'agence.</p></div>"
            )
            st.write("")
            colonnes = st.columns(2)
            for index, (icone, suggestion) in enumerate(SUGGESTIONS):
                with colonnes[index % 2]:
                    if st.button(f"{icone}  {suggestion}", key=f"suggestion_{index}",
                                 width="stretch", disabled=not en_ligne):
                        st.session_state["question_assistant"] = suggestion
                        st.rerun()
        else:
            haut_g, haut_d = st.columns([3, 1], vertical_alignment="center")
            with haut_g:
                html(statut)
            with haut_d:
                if st.button("↺ Nouvelle conversation", width="stretch"):
                    _nouvelle_conversation()
                    st.rerun()

        if not en_ligne:
            html(
                '<div class="sk-note" style="margin-top:16px">L\'assistant ne répond pas pour le moment. '
                'Vous pouvez parcourir les <a href="/logements" target="_self">logements disponibles</a> '
                "et demander une visite depuis leur fiche.</div>"
            )

        for message in conversation:
            _afficher_message(message)

        question = st.session_state.pop("question_assistant", None) if en_ligne else None
        saisie = st.chat_input(
            "Ex. : un appartement de 3 pièces à Sacré-Cœur, 250 000 F maximum",
            disabled=not en_ligne,
        )
        question = saisie or question

        if question:
            _repondre(question)

        html(
            '<p style="text-align:center;color:#5B6673;font-size:.78rem;margin-top:10px">'
            "Réponses fondées sur le catalogue de l'agence · aucune visite n'est fixée sans un conseiller</p>"
        )
