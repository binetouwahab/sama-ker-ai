"""Boîte de réception : relever Gmail et lancer le traitement par l'agent."""

import time

import streamlit as st

from agent.traitement_emails import traiter_emails_en_attente
from interface.commun import (
    CATEGORIES,
    aller_a,
    formater_creneau,
    nom_conseiller,
    obtenir_service_gmail_ou_erreur,
)
from interface.style import badge, e, entete, html, vide


def _carte_resultat(resultat):
    statut = resultat.get("statut")
    categorie = resultat.get("categorie")

    if statut == "erreur":
        etiquette = badge("Erreur · sera repris au prochain relevé", "rouge")
    elif statut == "ignore_deja_traite":
        etiquette = badge("Déjà traité", "gris")
    else:
        etiquette = badge("En attente de validation", "sable")

    if categorie in CATEGORIES:
        texte, couleur = CATEGORIES[categorie]
        etiquette = badge(texte, couleur) + " " + etiquette

    lignes = []

    if resultat.get("logements") is not None:
        lignes.append(f"🏘️ {len(resultat['logements'])} logement(s) trouvé(s) dans le catalogue")

    if resultat.get("creneaux"):
        premier = resultat["creneaux"][0]
        lignes.append(
            f"📅 {len(resultat['creneaux'])} créneau(x) libre(s) avec "
            f"{nom_conseiller(premier['conseiller'])}, dès le "
            f"{formater_creneau(premier['debut'])}"
        )
    elif resultat.get("logements"):
        lignes.append("📅 Aucun créneau trouvé : un conseiller recontactera le client")

    if resultat.get("creneau"):
        lignes.append(f"🗓️ Créneau choisi : {formater_creneau(resultat['creneau']['debut'])}")

    if resultat.get("numero_conseiller") and categorie in ("hors_perimetre", "demande_conseiller"):
        lignes.append(f"🧑‍💼 Transmis à {nom_conseiller(resultat['numero_conseiller'])} après validation")

    if resultat.get("message"):
        lignes.append(f"ℹ️ {resultat['message']}")

    html(
        '<div class="sk-carte">'
        f'<div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap">'
        f'<b>{e(resultat.get("sujet") or "(sans objet)")}</b><div>{etiquette}</div></div>'
        f'<div class="sk-muet" style="margin:2px 0 8px 0">{e(resultat.get("expediteur") or resultat.get("id"))}</div>'
        + "".join(f'<div class="sk-sous">{e(ligne)}</div>' for ligne in lignes)
        + "</div>"
    )


def afficher():
    entete(
        "Gmail · libellé « à traiter »",
        "Boîte de réception",
        "Relevez les nouvelles demandes : l'agent les comprend, cherche "
        "les biens et les créneaux, puis prépare des brouillons à valider.",
    )

    with st.container(border=True):
        texte, bouton = st.columns([3, 1.2], vertical_alignment="center")
        with texte:
            html(
                "<b>Ce que fait l'agent à chaque relevé</b>"
                '<div class="sk-sous">Lecture des emails marqués « à traiter » et des '
                "nouvelles réponses dans les fils suivis · classification · "
                "recherche dans le catalogue · créneaux réellement libres · "
                "brouillon dans le bon fil. <b>Aucun envoi automatique.</b></div>"
            )
        with bouton:
            lancer = st.button(
                "📥 Relever et traiter", type="primary", width="stretch"
            )

    if lancer:
        service = obtenir_service_gmail_ou_erreur()
        if service is not None:
            debut = time.perf_counter()
            with st.status("Traitement des nouvelles demandes…", expanded=True) as statut:
                st.write("📬 Lecture de la boîte Gmail")
                try:
                    resultats = traiter_emails_en_attente(service)
                except Exception as erreur:
                    statut.update(label="Relevé impossible", state="error")
                    st.error(f"Le relevé a échoué : {erreur}")
                    resultats = None

                if resultats is not None:
                    duree = time.perf_counter() - debut
                    st.write(f"✅ {len(resultats)} email(s) traité(s) en {duree:.1f} s")
                    statut.update(
                        label=f"{len(resultats)} email(s) traité(s)",
                        state="complete", expanded=False,
                    )
                    st.session_state["sk_resultats_releve"] = resultats

    resultats = st.session_state.get("sk_resultats_releve")

    if resultats is None:
        vide(
            "📭", "Pas encore de relevé",
            "Cliquez sur « Relever et traiter » pour lire les nouvelles demandes.",
        )
        return

    if not resultats:
        vide("✨", "Aucune nouvelle demande", "La boîte est à jour.")
        return

    a_valider = sum(1 for r in resultats if r.get("statut") == "en attente de validation")
    erreurs = sum(1 for r in resultats if r.get("statut") == "erreur")

    c1, c2, c3 = st.columns(3)
    c1.metric("Emails lus", len(resultats))
    c2.metric("Actions à valider", a_valider)
    c3.metric("Erreurs (reprises au prochain relevé)", erreurs)

    if a_valider:
        if st.button("Aller à la file de validation ➜", type="primary"):
            aller_a("validations")

    st.write("")
    for resultat in resultats:
        _carte_resultat(resultat)
