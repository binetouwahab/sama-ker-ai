"""Fiche détaillée d'un logement."""

from datetime import datetime

import streamlit as st

from agent.creneaux import JOURS, MOIS

MOIS_COURTS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
               "juil.", "août", "sept.", "oct.", "nov.", "déc."]
from agent.calendar_service import TIMEZONE
from interface.illustrations import src_visuel
from interface.site_donnees import (
    bien_par_id,
    catalogue,
    informations_agence,
    lien_carte,
    lien_demande_visite,
    prochaines_disponibilites,
)
from interface.site_ui import e, espace, etat_vide, grille_cartes, html, montant


def _galerie(bien):
    vues = [("jour", "Façade"), ("crepuscule", "En soirée"), ("interieur", "Pièce de vie")]
    figures = []
    for ambiance, legende in vues:
        src, photo = src_visuel(bien, ambiance)
        nature = "Photo" if photo else "Illustration"
        figures.append(
            f'<figure><img src="{src}" alt="{e(nature)} : {e(legende.lower())} du logement {e(bien["id"])}">'
            f"<figcaption>{e(nature)} · {e(legende)}</figcaption></figure>"
        )
    html(f'<div class="sk-galerie sk-apparait">{"".join(figures)}</div>')


def _creneau_court(creneau):
    debut = datetime.fromisoformat(creneau["debut"]).astimezone(TIMEZONE)
    return (
        f"{JOURS[debut.weekday()][:3].capitalize()}. {debut.day} {MOIS_COURTS[debut.month - 1]}",
        f"{debut.hour} h {debut.minute:02d}",
        f"{JOURS[debut.weekday()]} {debut.day} {MOIS[debut.month - 1]} à {debut.hour} h {debut.minute:02d}",
    )


def _panneau_visite(bien):
    with st.container(key="panneau_visite"):
        dispo = (
            '<span class="sk-etiquette dispo">Disponible</span>' if bien["disponible"]
            else '<span class="sk-etiquette loue">Déjà loué</span>'
        )

        creneaux = prochaines_disponibilites() if bien["disponible"] else []
        if creneaux:
            bloc = (
                '<div style="margin:10px 0 6px -4px">'
                + "".join(
                    f'<span class="sk-creneau"><small>{e(jour)}</small><b>{e(heure)}</b></span>'
                    for jour, heure, _ in map(_creneau_court, creneaux)
                )
                + '</div><div style="color:#5B6673;font-size:.8rem">Lues dans l\'agenda de nos '
                "conseillers · visites de 45 minutes · confirmées par un conseiller.</div>"
            )
        elif bien["disponible"]:
            bloc = (
                '<div class="sk-note" style="margin-top:10px">Les créneaux vous seront proposés par '
                "email, directement à partir de l'agenda de nos conseillers.</div>"
            )
        else:
            bloc = '<div class="sk-note" style="margin-top:10px">Ce logement est déjà loué.</div>'

        html(
            '<div style="display:flex;justify-content:space-between;align-items:center;gap:8px">'
            f'<span class="sk-prix" style="font-size:1.9rem">{e(montant(bien["loyer"]))}</span>{dispo}</div>'
            '<div style="color:#5B6673;font-size:.9rem;margin-top:2px">par mois</div>'
            '<div style="height:1px;background:#EEEAE2;margin:18px 0"></div>'
            '<b style="color:#142B45">Prochaines disponibilités de visite</b>'
            f"{bloc}"
        )

        lien = lien_demande_visite(bien) if bien["disponible"] else None
        if lien:
            st.link_button("📅  Demander une visite", lien, type="primary", width="stretch")
            st.caption(
                "Ouvre un email pré-rempli vers l'agence. Un conseiller vous répond avec des "
                "créneaux et confirme la visite."
            )
        elif bien["disponible"]:
            st.button("📅  Demander une visite", type="primary", width="stretch", disabled=True,
                      help="L'adresse email de l'agence n'est pas encore configurée (AGENCE_EMAIL).")
            st.caption("La demande de visite par email sera disponible dès que l'adresse de l'agence sera configurée.")

        if st.button("✦  Poser une question à l'assistant", width="stretch"):
            st.session_state["question_assistant"] = (
                f"Pouvez-vous me donner le détail du logement n° {bien['id']} "
                f"({bien['type_bien'].lower()} à {bien['quartier']}) ?"
            )
            st.switch_page(st.session_state["pages_site"]["assistant"])


def _similaires(bien):
    autres = [
        b for b in catalogue()
        if b["id"] != bien["id"] and b["disponible"]
        and (b["quartier"] == bien["quartier"] or abs(b["loyer"] - bien["loyer"]) <= bien["loyer"] * .2)
    ]
    autres.sort(key=lambda b: (b["quartier"] != bien["quartier"], abs(b["loyer"] - bien["loyer"])))
    return autres[:3]


def afficher():
    bien = bien_par_id(st.query_params.get("bien"))

    if bien is None:
        etat_vide("🧭", "Logement introuvable",
                  "Ce logement n'existe pas ou n'est plus au catalogue.")
        espace(12)
        st.page_link(st.session_state["pages_site"]["logements"], label="← Retour aux logements")
        return

    titre = f"{bien['type_bien']} de {bien['nombre_pieces']} pièces à {bien['quartier']}"
    html(
        '<div class="sk-fil-ariane"><a href="/logements" target="_self">Logements</a> · '
        f'{e(bien["quartier"])} · Réf. {e(bien["id"])}</div>'
        f'<h1 class="sk-apparait" style="font-size:clamp(1.8rem,3.6vw,2.6rem);margin:0 0 6px 0;font-weight:600">{e(titre)}</h1>'
        f'<div class="sk-lieu" style="font-size:1rem;margin-bottom:20px">📍 {e(bien["adresse"])}, {e(bien["quartier"])}</div>'
    )

    _galerie(bien)
    espace(30)

    principal, cote = st.columns([1.7, 1], gap="large")

    with principal:
        html(
            '<h2 style="font-size:1.5rem;margin:0 0 10px 0">Description</h2>'
            f'<p style="line-height:1.75;font-size:1.02rem">{e(bien["type_bien"])} de '
            f'{e(bien["nombre_pieces"])} pièces (F{e(bien["nombre_pieces"])}) situé '
            f'{e(bien["adresse"])}, dans le quartier de {e(bien["quartier"])}. Proposé à la location '
            f'pour {e(montant(bien["loyer"]))} par mois.</p>'
            '<p style="color:#5B6673;font-size:.92rem">Cette fiche présente uniquement les informations '
            "enregistrées dans le catalogue de l'agence.</p>"
        )
        espace(10)
        html(
            '<h2 style="font-size:1.5rem;margin:0 0 14px 0">Caractéristiques</h2><div class="sk-carac">'
            f'<div><small>Loyer mensuel</small><b>{e(montant(bien["loyer"]))}</b></div>'
            f'<div><small>Type</small><b>{e(bien["type_bien"])}</b></div>'
            f'<div><small>Pièces</small><b>{e(bien["nombre_pieces"])} (F{e(bien["nombre_pieces"])})</b></div>'
            f'<div><small>Quartier</small><b>{e(bien["quartier"])}</b></div>'
            f'<div><small>Disponibilité</small><b>{"Disponible" if bien["disponible"] else "Loué"}</b></div>'
            f'<div><small>Référence</small><b>#{e(bien["id"])}</b></div>'
            "</div>"
        )
        espace(26)
        html(
            '<h2 style="font-size:1.5rem;margin:0 0 10px 0">Équipements et superficie</h2>'
            '<div class="sk-note">La superficie et les équipements ne sont pas encore renseignés '
            "dans notre catalogue. Un conseiller peut vous les préciser lors de votre demande de visite.</div>"
        )
        espace(26)
        html(
            '<h2 style="font-size:1.5rem;margin:0 0 10px 0">Localisation</h2>'
            f'<p>{e(bien["adresse"])}, {e(bien["quartier"])} — Dakar et environs.</p>'
        )
        st.link_button("🗺️  Voir l'adresse sur Google Maps", lien_carte(bien))
        espace(26)

        conditions = informations_agence().get("Conditions de location", [])
        if conditions:
            html(
                '<h2 style="font-size:1.5rem;margin:0 0 10px 0">Conditions de location</h2>'
                '<ul class="sk-liste">' + "".join(f"<li>{e(c)}</li>" for c in conditions) + "</ul>"
            )

    with cote:
        _panneau_visite(bien)

    similaires = _similaires(bien)
    if similaires:
        espace(56)
        html('<h2 style="font-size:1.7rem;margin:0 0 18px 0">Vous aimerez aussi</h2>')
        grille_cartes(similaires)
