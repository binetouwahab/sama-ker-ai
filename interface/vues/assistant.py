"""
Assistant IA : discussion avec l'agent LangGraph, branché sur le
serveur MCP du catalogue et sur Google Calendar.

Les actions sensibles (réservation, déplacement, annulation, envoi)
mettent l'agent en pause : le conseiller approuve ou refuse ici.
"""

import asyncio
import uuid

import httpx
import streamlit as st

from interface.style import e, entete, html


EXEMPLES = [
    "Un F3 à Mermoz à moins de 400 000 F",
    "Quelles maisons avez-vous à Saly ?",
    "Créneaux libres de Mamadou jeudi prochain en fin d'après-midi",
    "Un appartement à Ngor pour 150 000 F",
]


def _serveur_mcp_actif() -> bool:
    from agent.graph import URL_SERVEUR_MCP

    try:
        httpx.get(URL_SERVEUR_MCP, timeout=1.5)
        return True
    except httpx.HTTPError:
        return False


def _executer(**arguments):
    from agent.graph import executer_agent

    return asyncio.run(executer_agent(st.session_state["sk_fil_agent"], **arguments))


def _afficher_resultat(resultat):
    """Ajouter la réponse de l'agent à l'historique de la discussion."""

    if resultat["statut"] == "validation_requise":
        st.session_state["sk_validation_agent"] = resultat["demande"]
    else:
        st.session_state.pop("sk_validation_agent", None)
        texte = resultat.get("reponse") or resultat.get("message") or ""
        st.session_state["sk_messages_agent"].append({
            "role": "assistant", "contenu": texte,
            "erreur": resultat["statut"] == "erreur",
        })


def afficher():
    entete(
        "LangGraph · MCP · Groq",
        "Assistant IA",
        "Interrogez l'agent en langage naturel. Il ne répond qu'à partir "
        "du catalogue et de l'agenda, et s'arrête avant toute action sensible.",
    )

    st.session_state.setdefault("sk_fil_agent", f"interface-{uuid.uuid4()}")
    st.session_state.setdefault("sk_messages_agent", [])

    actif = _serveur_mcp_actif()

    c1, c2 = st.columns([4, 1], vertical_alignment="center")
    with c1:
        if actif:
            st.success("Serveur MCP du catalogue connecté (127.0.0.1:8000).", icon="🟢")
        else:
            st.warning(
                "Le serveur MCP n'est pas démarré. Dans un autre terminal : "
                "`python mcp_server/server.py --transport streamable-http`",
                icon="🟠",
            )
    with c2:
        if st.button("🧹 Nouvelle discussion", width="stretch"):
            st.session_state["sk_fil_agent"] = f"interface-{uuid.uuid4()}"
            st.session_state["sk_messages_agent"] = []
            st.session_state.pop("sk_validation_agent", None)
            st.rerun()

    messages = st.session_state["sk_messages_agent"]

    if not messages:
        st.write("")
        html('<div class="sk-titre-section">Essayez par exemple</div>')
        colonnes = st.columns(len(EXEMPLES))
        for colonne, exemple in zip(colonnes, EXEMPLES):
            with colonne:
                if st.button(exemple, width="stretch", disabled=not actif):
                    st.session_state["sk_question_agent"] = exemple
                    st.rerun()

    for message in messages:
        avatar = "🧑‍💼" if message["role"] == "user" else "🏡"
        with st.chat_message(message["role"], avatar=avatar):
            if message.get("erreur"):
                st.error(message["contenu"])
            else:
                st.markdown(message["contenu"])

    demande = st.session_state.get("sk_validation_agent")

    if demande:
        with st.chat_message("assistant", avatar="✋"):
            details = {
                cle: valeur for cle, valeur in demande.items()
                if cle not in ("message", "question")
            }
            html(
                '<div class="sk-carte" style="border-left:4px solid #E9A23B">'
                f'<b>{e(demande.get("message"))}</b><br>'
                + "".join(
                    f'<span class="sk-muet">{e(cle)} :</span> {e(valeur)}<br>'
                    for cle, valeur in details.items()
                )
                + f'<div style="margin-top:8px;font-weight:700">{e(demande.get("question"))}</div></div>'
            )
            oui, non, _ = st.columns([1.3, 1, 3])
            with oui:
                approuver = st.button("✅ Approuver", type="primary", width="stretch")
            with non:
                refuser = st.button("✖ Refuser", width="stretch")

            if approuver or refuser:
                with st.spinner("L'agent reprend…"):
                    _afficher_resultat(_executer(approbation=bool(approuver)))
                st.rerun()

    question = st.chat_input(
        "Posez votre question à l'agent…",
        disabled=not actif or bool(demande),
    ) or st.session_state.pop("sk_question_agent", None)

    if question:
        messages.append({"role": "user", "contenu": question})
        with st.chat_message("user", avatar="🧑‍💼"):
            st.markdown(question)
        with st.chat_message("assistant", avatar="🏡"):
            with st.spinner("L'agent consulte le catalogue et l'agenda…"):
                resultat = _executer(question=question)
        _afficher_resultat(resultat)
        st.rerun()
