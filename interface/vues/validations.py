"""
File de validation : le conseiller relit, corrige puis approuve
ou refuse chaque action préparée par l'agent.
"""

import streamlit as st

from agent.validations import executer_validation
from database.database import lister_validations, obtenir_conversation
from interface.commun import (
    CATEGORIES,
    TYPES_ACTION,
    date_lisible,
    formater_creneau,
    nom_conseiller,
    obtenir_service_gmail_ou_erreur,
)
from interface.style import (
    badge,
    carte_bien,
    e,
    email,
    entete,
    html,
    liste_creneaux,
    montant,
    vide,
)


STATUTS = {
    "approuvee": ("Approuvée", "vert"),
    "refusee": ("Refusée", "rouge"),
    "erreur": ("Non exécutée", "sable"),
    "en_attente": ("En attente", "sable"),
    "en_cours": ("En cours", "bleu"),
}


def _details_visite(donnees):
    bien = donnees.get("bien") or {}
    lignes = [
        ("🗓️ Créneau", formater_creneau(donnees["debut"], donnees.get("fin"))),
        ("🧑‍💼 Conseiller", nom_conseiller(donnees.get("numero_conseiller"))),
        ("👤 Client", donnees.get("nom_client")),
        ("📍 Adresse", donnees.get("adresse_bien")),
    ]
    if bien:
        lignes.append((
            "🏠 Logement",
            f"{bien.get('type_bien')} · {bien.get('nombre_pieces')} pièces · "
            f"{montant(bien.get('loyer'))} / mois",
        ))
    html(
        '<div class="sk-carte" style="border-left:4px solid #0F7A67">'
        + "".join(
            f'<div style="display:flex;gap:10px;padding:4px 0">'
            f'<span class="sk-muet" style="min-width:120px">{e(libelle)}</span>'
            f'<b style="font-size:.9rem">{e(valeur)}</b></div>'
            for libelle, valeur in lignes
        )
        + "</div>"
    )


def _carte_action(validation):
    donnees = validation.get("donnees") or {}
    icone, libelle_type, couleur = TYPES_ACTION[validation["type_action"]]
    categorie = donnees.get("categorie")
    id_validation = validation["id"]

    with st.container(border=True):
        badges = badge(f"{icone} {libelle_type}", couleur)
        if categorie in CATEGORIES:
            texte, couleur_cat = CATEGORIES[categorie]
            badges += " " + badge(texte, couleur_cat)
        if validation.get("resultat"):
            badges += " " + badge("Nouvelle tentative", "sable")

        html(
            f'<div style="display:flex;justify-content:space-between;align-items:center;gap:12px">'
            f"<div>{badges}</div>"
            f'<span class="sk-muet">#{id_validation} · {e(date_lisible(validation["cree_le"]))}</span></div>'
            f'<div style="font-weight:800;font-size:1.12rem;margin:10px 0 4px 0">{e(validation["titre"])}</div>'
        )

        if validation.get("resultat"):
            st.warning(validation["resultat"], icon="⚠️")

        gauche, droite = st.columns([5, 6], gap="large")

        with gauche:
            html('<div class="sk-titre-section" style="font-size:.92rem">Message du client</div>')
            html(email(
                donnees.get("expediteur"),
                donnees.get("sujet"),
                donnees.get("message_client") or "—",
            ))

            if validation["type_action"] == "creation_visite":
                html('<div class="sk-titre-section" style="font-size:.92rem;margin-top:16px">Visite à inscrire</div>')
                _details_visite(donnees)

            if donnees.get("creneaux"):
                html('<div class="sk-titre-section" style="font-size:.92rem;margin-top:16px">Créneaux proposés (Google Calendar)</div>')
                html(liste_creneaux(donnees["creneaux"], formater_creneau))

            if donnees.get("biens"):
                with st.expander(f"🏘️ {len(donnees['biens'])} logement(s) du catalogue"):
                    for bien in donnees["biens"]:
                        html(carte_bien(bien))

            if validation["type_action"] == "transfert_conseiller":
                transfert = donnees.get("transfert", {})
                html(
                    '<div class="sk-carte" style="border-left:4px solid #6D28D9;margin-top:14px">'
                    f'<b>Motif :</b> {e(donnees.get("motif"))}<br>'
                    f'<b>Destinataire :</b> {e(nom_conseiller(transfert.get("numero_conseiller")))} '
                    f'<span class="sk-muet">({e(transfert.get("destinataire"))})</span><br>'
                    '<span class="sk-muet">Aucune réponse automatique n\'est envoyée au client.</span></div>'
                )

        with droite:
            titre_texte = (
                "Email transmis au conseiller"
                if validation["type_action"] == "transfert_conseiller"
                else "Email qui sera envoyé au client"
            )
            html(f'<div class="sk-titre-section" style="font-size:.92rem">{titre_texte}</div>')

            modifiable = validation["type_action"] != "transfert_conseiller"
            texte = st.text_area(
                titre_texte,
                value=validation.get("contenu") or "",
                height=340,
                key=f"texte_{id_validation}",
                label_visibility="collapsed",
                disabled=not modifiable,
                help="Vous pouvez corriger le texte avant de l'approuver."
                if modifiable else None,
            )

            libelle_ok = {
                "reponse_client": "Approuver et envoyer",
                "transfert_conseiller": "Transmettre au conseiller",
                "creation_visite": "Créer la visite et confirmer",
            }[validation["type_action"]]

            bouton_ok, bouton_non = st.columns([3, 2])

            with bouton_ok:
                approuver = st.button(
                    f"✅ {libelle_ok}", key=f"ok_{id_validation}",
                    type="primary", width="stretch",
                )
            with bouton_non:
                refuser = st.button(
                    "✖ Refuser", key=f"non_{id_validation}",
                    width="stretch",
                )

        if approuver or refuser:
            service = obtenir_service_gmail_ou_erreur()
            if service is None:
                return

            with st.spinner("Exécution de votre décision…"):
                resultat = executer_validation(
                    service,
                    id_validation,
                    approuve=bool(approuver),
                    texte_modifie=texte if modifiable else None,
                )

            st.session_state["sk_dernier_resultat"] = resultat
            st.rerun()


def _historique(validations):
    if not validations:
        st.caption("Aucune décision enregistrée pour l'instant.")
        return

    for validation in validations:
        icone, libelle_type, couleur = TYPES_ACTION[validation["type_action"]]
        statut, couleur_statut = STATUTS.get(
            validation["statut"], (validation["statut"], "gris")
        )
        conversation = obtenir_conversation(validation["thread_id"]) or {}

        with st.expander(
            f"{icone} #{validation['id']} · {validation['titre']} — {statut}"
        ):
            html(
                f"{badge(libelle_type, couleur)} {badge(statut, couleur_statut)} "
                f'<span class="sk-muet">Préparée le {e(date_lisible(validation["cree_le"]))}'
                f' · décidée le {e(date_lisible(validation.get("decide_le")))}</span>'
            )
            if validation.get("resultat"):
                st.caption(validation["resultat"])
            visite = conversation.get("visite") or {}
            if validation["type_action"] == "creation_visite" and visite.get("lien"):
                st.link_button("Ouvrir dans Google Agenda", visite["lien"])
            st.text(validation.get("contenu") or "")


def afficher():
    entete(
        "Validation humaine",
        "File de validation",
        "Rien ne part sans vous : relisez, corrigez si besoin, puis "
        "approuvez ou refusez chaque action préparée par l'agent.",
    )

    resultat = st.session_state.pop("sk_dernier_resultat", None)
    if resultat:
        message = resultat.get("message", "")
        if resultat["statut"] == "approuvee":
            st.success(message, icon="✅")
            st.toast(message, icon="✅")
        elif resultat["statut"] == "refusee":
            st.info("Action refusée : le brouillon a été supprimé, rien n'a été envoyé.", icon="🗑️")
        elif resultat["statut"] == "creneau_indisponible":
            st.warning(message, icon="⚠️")
        else:
            st.error(message, icon="🚫")

    en_attente = lister_validations("en_attente")
    toutes = lister_validations()
    decidees = [v for v in toutes if v["statut"] not in ("en_attente", "en_cours")]

    onglet_attente, onglet_historique = st.tabs([
        f"⏳ En attente ({len(en_attente)})",
        f"🗂️ Historique ({len(decidees)})",
    ])

    with onglet_attente:
        if not en_attente:
            vide(
                "🎉", "Tout est à jour",
                "Aucune action n'attend votre validation. Les nouvelles "
                "demandes apparaîtront ici après le relevé de la boîte.",
            )
        else:
            filtres = st.segmented_control(
                "Filtrer",
                options=list(TYPES_ACTION),
                format_func=lambda cle: f"{TYPES_ACTION[cle][0]} {TYPES_ACTION[cle][1]}",
                selection_mode="multi",
                default=list(TYPES_ACTION),
                label_visibility="collapsed",
            )
            for validation in en_attente:
                if validation["type_action"] in (filtres or []):
                    _carte_action(validation)

    with onglet_historique:
        _historique(decidees)
