"""Page d'accueil du site public."""

import streamlit as st

from interface.illustrations import src_visuel
from interface.site_donnees import catalogue
from interface.site_ui import (
    e,
    grille_cartes,
    entete_section,
    espace,
    html,
    montant,
)


BUDGETS = {
    "Tous budgets": None,
    "Jusqu'à 150 000 F": 150_000,
    "Jusqu'à 200 000 F": 200_000,
    "Jusqu'à 300 000 F": 300_000,
    "Jusqu'à 400 000 F": 400_000,
    "Jusqu'à 500 000 F": 500_000,
}

STYLE_BOUTON = (
    "display:inline-flex;align-items:center;gap:10px;padding:14px 22px;border-radius:14px;"
    "font-weight:800;text-decoration:none;font-size:.98rem;transition:transform .15s ease;"
)


def _selection(biens, nombre=6):
    """Un bien disponible par quartier, pour montrer la diversité du catalogue."""

    vus, choix = set(), []
    for bien in sorted(biens, key=lambda b: (b["id"] * 37) % 101):
        if bien["disponible"] and bien["quartier"] not in vus:
            choix.append(bien)
            vus.add(bien["quartier"])
        if len(choix) == nombre:
            break
    return choix


def _hero(biens):
    disponibles = [b for b in biens if b["disponible"]]
    vedette = next((b for b in disponibles if b["quartier"] == "Almadies"), disponibles[0])
    src, photo = src_visuel(vedette, "crepuscule")

    html(
        '<section class="sk-hero">'
        '<div class="sk-apparait" style="position:relative;z-index:1">'
        '<span class="sk-hero-badge"><i></i>Agence de location à Dakar · assistée par l\'IA</span>'
        "<h1>Trouvez votre prochain <em>chez-vous</em>, simplement et intelligemment.</h1>"
        "<p>Décrivez ce que vous cherchez avec vos mots. Notre assistant interroge le "
        "catalogue de l'agence et l'agenda de nos conseillers, puis vous propose les "
        "logements disponibles et de vrais créneaux de visite.</p>"
        '<div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:28px">'
        f'<a href="/assistant" target="_self" style="{STYLE_BOUTON}background:#D5AE70;color:#142B45">✦ Parler à l\'assistant</a>'
        f'<a href="/logements" target="_self" style="{STYLE_BOUTON}background:rgba(255,255,255,.08);color:#fff;border:1px solid rgba(255,255,255,.22)">Voir les logements →</a>'
        "</div></div>"
        '<div class="sk-hero-visuel sk-apparait sk-d2">'
        f'<img src="{src}" alt="{"Photo" if photo else "Illustration"} d\'un logement aux Almadies">'
        '<div class="sk-hero-flottant"><span class="sk-pastille">🏡</span>'
        f"<div><b>{len(disponibles)} logements disponibles</b>"
        "<small>issus du catalogue de l'agence</small></div></div>"
        "</div></section>"
    )


def _recherche(biens):
    quartiers = ["Tous les quartiers"] + sorted({b["quartier"] for b in biens})

    with st.container(key="recherche"):
        with st.form("recherche_accueil", border=False):
            c1, c2, c3, c4, c5 = st.columns([1.5, 1.1, 1.3, 1, 1.2], vertical_alignment="bottom")
            with c1:
                quartier = st.selectbox("Où ?", quartiers)
            with c2:
                type_bien = st.selectbox("Type", ["Tous", "Appartement", "Maison"])
            with c3:
                budget = st.selectbox("Budget mensuel", list(BUDGETS))
            with c4:
                pieces = st.selectbox("Pièces", ["Toutes", 2, 3, 4, 5],
                                      format_func=lambda p: p if p == "Toutes" else f"{p} et +")
            with c5:
                lancer = st.form_submit_button("🔍  Rechercher", type="primary", width="stretch")

    if lancer:
        parametres = {}
        if quartier != quartiers[0]:
            parametres["quartier"] = quartier
        if type_bien != "Tous":
            parametres["type"] = type_bien
        if BUDGETS[budget]:
            parametres["budget"] = BUDGETS[budget]
        if pieces != "Toutes":
            parametres["pieces"] = pieces
        st.switch_page(st.session_state["pages_site"]["logements"], query_params=parametres)


def _chiffres(biens):
    disponibles = [b for b in biens if b["disponible"]]
    html(
        '<div class="sk-chiffres sk-apparait sk-d1">'
        f'<div class="sk-chiffre"><b>{len(disponibles)}</b><span>logements disponibles</span></div>'
        f'<div class="sk-chiffre"><b>{len({b["quartier"] for b in biens})}</b><span>quartiers et villes</span></div>'
        f'<div class="sk-chiffre"><b>{e(montant(min(b["loyer"] for b in disponibles)).split(chr(160))[0])}</b>'
        "<span>F CFA, le loyer le plus accessible</span></div>"
        '<div class="sk-chiffre"><b>3</b><span>conseillers qui valident chaque visite</span></div>'
        "</div>"
    )


def _avantages():
    avantages = [
        ("🗂️", "Des réponses vérifiées",
         "L'assistant ne cite que les logements réellement présents dans notre catalogue. "
         "Quand rien ne correspond, il vous le dit clairement."),
        ("📅", "De vrais créneaux",
         "Les horaires proposés sont lus dans l'agenda de nos conseillers : des visites "
         "de 45 minutes, sans double réservation."),
        ("🤝", "Un conseiller valide tout",
         "Aucune réponse n'est envoyée et aucune visite n'est fixée sans l'accord d'un "
         "conseiller de l'agence."),
    ]
    html(
        '<div class="sk-grille-3">'
        + "".join(
            f'<div class="sk-avantage sk-apparait sk-d{i}"><div class="sk-icone">{icone}</div>'
            f"<h3>{e(titre)}</h3><p>{e(texte)}</p></div>"
            for i, (icone, titre, texte) in enumerate(avantages, start=1)
        )
        + "</div>"
    )


def _fonctionnement():
    etapes = [
        ("01", "Vous décrivez votre besoin", "Par email ou avec l'assistant : quartier, budget, type de logement, en français ou en wolof.", False),
        ("02", "L'IA cherche pour vous", "Elle interroge le catalogue, sélectionne les biens disponibles et trouve des créneaux libres.", False),
        ("03", "Un conseiller valide", "Il relit la proposition, la corrige si besoin, puis vous l'envoie.", True),
        ("04", "Votre visite est fixée", "Vous choisissez un créneau ; le conseiller confirme et l'inscrit dans son agenda.", True),
    ]
    html(
        '<section class="sk-bande">'
        '<span class="sk-surtitre">Comment ça marche</span>'
        '<div class="sk-titre-section">L\'intelligence de l\'IA, la garantie d\'un conseiller</div>'
        '<p class="sk-chapo" style="margin-bottom:26px">Chaque étape sensible passe par un humain. '
        "Les étapes sur fond bleu nuit sont réalisées par un conseiller de l'agence.</p>"
        '<div class="sk-grille-4">'
        + "".join(
            f'<div class="sk-etape{" humain" if humain else ""} sk-apparait sk-d{i % 4}">'
            f'<div class="sk-num">{num}</div><h4>{e(titre)}</h4><p>{e(texte)}</p></div>'
            for i, (num, titre, texte, humain) in enumerate(etapes)
        )
        + "</div></section>"
    )


def afficher():
    biens = catalogue()

    if not biens:
        html('<div class="sk-vide"><h3>Catalogue indisponible</h3><p>Le catalogue n\'est pas encore initialisé.</p></div>')
        return

    _hero(biens)
    _recherche(biens)
    _chiffres(biens)

    espace(64)
    entete_section(
        "Sélection du catalogue",
        "Des logements disponibles dans tout Dakar",
        "Un aperçu des biens de l'agence, d'Almadies à Thiès. Tous sont disponibles à la location.",
    )
    espace(10)
    grille_cartes(_selection(biens))
    espace(14)
    st.page_link(st.session_state["pages_site"]["logements"],
                 label=f"Voir les {len(biens)} logements du catalogue →")

    espace(56)
    entete_section("Pourquoi Sama Kër AI", "Une recherche plus simple, sans mauvaise surprise")
    espace(10)
    _avantages()

    espace(56)
    _fonctionnement()

    espace(56)
    html(
        '<section class="sk-appel sk-apparait">'
        "<div><h2>Une question sur un logement&nbsp;?</h2>"
        "<p>Demandez à l'assistant : il vous répond à partir du catalogue, en quelques secondes.</p></div>"
        f'<a href="/assistant" target="_self" style="{STYLE_BOUTON}background:#D5AE70;color:#142B45">✦ Démarrer une conversation</a>'
        "</section>"
    )
