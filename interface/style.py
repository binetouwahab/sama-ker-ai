"""
Identité visuelle de l'interface Sama Kër AI.

Toutes les chaînes venant d'un email ou d'un outil passent par
html.escape avant d'être affichées : le contenu d'un email reste
une donnée, jamais du code exécuté dans la page.
"""

from html import escape

import streamlit as st


PRIMAIRE = "#0F7A67"
SERIE = "#257de0"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
  --sk-primaire: #0F7A67;
  --sk-primaire-fonce: #0B5E50;
  --sk-primaire-clair: #E6F4F0;
  --sk-sable: #D5AE70;
  --sk-sable-clair: #F6F0E6;
  --sk-encre: #142B45;
  --sk-texte-2: #4A5866;
  --sk-texte-3: #94A3B8;
  --sk-bord: #E4E1D9;
  --sk-surface: #FFFFFF;
  --sk-fond: #F8F9F6;
  --sk-ombre: 0 1px 2px rgba(15, 23, 42, .04), 0 4px 16px rgba(15, 23, 42, .06);
  --sk-rayon: 16px;
}

html, body, [class*="css"], .stMarkdown, .stButton button, input, textarea {
  font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif !important;
}

.block-container { padding-top: 2rem; padding-bottom: 4rem; max-width: 1280px; }

h1, h2, h3 { letter-spacing: -0.02em; color: var(--sk-encre); }

/* --- Barre latérale --------------------------------------------------- */
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #142B45 0%, #0F2236 100%);
  border-right: none;
}
section[data-testid="stSidebar"] * { color: #DDE5EE !important; }
section[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"] {
  border-radius: 10px; margin: 2px 8px; padding: 6px 10px;
}
section[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"]:hover {
  background: rgba(255,255,255,.08);
}
section[data-testid="stSidebar"] a[aria-current="page"] {
  background: rgba(213,174,112,.2) !important;
}
section[data-testid="stSidebar"] a[aria-current="page"] span { color: #FFFFFF !important; font-weight: 700; }
section[data-testid="stSidebar"] [data-testid="stNavSectionHeader"] {
  color: #9FB3C8 !important; text-transform: uppercase; letter-spacing: .08em; font-size: .72rem;
}

.sk-logo { display:flex; align-items:center; gap:12px; padding: 6px 6px 18px 6px; }
.sk-logo-mark {
  width: 42px; height: 42px; border-radius: 12px;
  background: linear-gradient(135deg, #159B83, #0F7A67);
  display:flex; align-items:center; justify-content:center;
  font-size: 22px; box-shadow: 0 6px 18px rgba(21,155,131,.35);
}
.sk-logo-titre { font-weight: 800; font-size: 1.15rem; color: #FFFFFF !important; line-height: 1.1; }
.sk-logo-sous { font-size: .75rem; color: #A9BCCF !important; }

.sk-regle { border-radius: 12px; padding: 12px 14px; background: rgba(255,255,255,.06);
  border: 1px solid rgba(255,255,255,.08); font-size: .78rem; line-height: 1.5; margin-top: 10px; }
.sk-regle b { color: #D5AE70 !important; }

/* --- En-tête de page -------------------------------------------------- */
.sk-hero {
  position: relative; overflow: hidden;
  background: radial-gradient(120% 140% at 0% 0%, #159B83 0%, #0F7A67 35%, #142B45 100%);
  border-radius: 22px; padding: 30px 34px; color: #fff; margin-bottom: 26px;
  box-shadow: 0 18px 40px rgba(14,124,102,.25);
}
.sk-hero::after {
  content: ""; position: absolute; right: -60px; top: -60px; width: 260px; height: 260px;
  border-radius: 50%; background: radial-gradient(circle, rgba(213,174,112,.45), transparent 65%);
}
.sk-hero-sur { text-transform: uppercase; letter-spacing: .14em; font-size: .72rem; opacity: .8; font-weight: 700; }
.sk-hero h1 { color: #fff !important; font-size: 2.05rem; font-weight: 800; margin: 6px 0 6px 0; padding: 0; }
.sk-hero p { color: rgba(255,255,255,.86); margin: 0; font-size: 1rem; max-width: 720px; }

.sk-entete { margin: 4px 0 22px 0; }
.sk-entete .sk-sur { color: var(--sk-primaire); text-transform: uppercase; letter-spacing: .12em;
  font-size: .72rem; font-weight: 800; }
.sk-entete h1 { font-size: 1.9rem; font-weight: 800; margin: 4px 0 4px 0; padding: 0; }
.sk-entete p { color: var(--sk-texte-2); margin: 0; }

/* --- Tuiles chiffres clés -------------------------------------------- */
.sk-kpi {
  background: var(--sk-surface); border: 1px solid var(--sk-bord); border-radius: var(--sk-rayon);
  padding: 18px 20px; box-shadow: var(--sk-ombre); height: 100%;
  transition: transform .15s ease, box-shadow .15s ease;
}
.sk-kpi:hover { transform: translateY(-2px); box-shadow: 0 10px 28px rgba(15,23,42,.08); }
.sk-kpi-tete { display:flex; align-items:center; justify-content:space-between; }
.sk-kpi-libelle { color: var(--sk-texte-2); font-size: .82rem; font-weight: 600; }
.sk-kpi-icone { width: 36px; height: 36px; border-radius: 10px; display:flex; align-items:center;
  justify-content:center; font-size: 18px; background: var(--sk-primaire-clair); }
.sk-kpi-valeur { font-size: 2.1rem; font-weight: 800; color: var(--sk-encre); margin-top: 8px; line-height: 1; }
.sk-kpi-note { color: var(--sk-texte-3); font-size: .78rem; margin-top: 6px; }
.sk-kpi.alerte { border-color: #F3C46B; background: linear-gradient(180deg, #FFFBF3, #FFFFFF); }
.sk-kpi.alerte .sk-kpi-icone { background: var(--sk-sable-clair); }

/* --- Cartes ----------------------------------------------------------- */
.sk-carte {
  background: var(--sk-surface); border: 1px solid var(--sk-bord); border-radius: var(--sk-rayon);
  padding: 18px 20px; box-shadow: var(--sk-ombre); margin-bottom: 14px;
}
.sk-titre-section { font-weight: 800; font-size: 1.05rem; color: var(--sk-encre); margin: 6px 0 12px 0; }
.sk-sous { color: var(--sk-texte-2); font-size: .86rem; }
.sk-muet { color: var(--sk-texte-3); font-size: .8rem; }

div[data-testid="stVerticalBlockBorderWrapper"] {
  border-radius: var(--sk-rayon) !important; background: var(--sk-surface);
  box-shadow: var(--sk-ombre); border-color: var(--sk-bord) !important;
}

/* --- Bien immobilier -------------------------------------------------- */
.sk-bien { background: var(--sk-surface); border: 1px solid var(--sk-bord); border-radius: 18px;
  overflow: hidden; box-shadow: var(--sk-ombre); margin-bottom: 18px; transition: transform .15s ease; }
.sk-bien:hover { transform: translateY(-3px); }
.sk-bien-visuel { height: 108px; display:flex; align-items:flex-end; justify-content:space-between;
  padding: 12px 14px; color: #fff; position: relative; }
.sk-bien-visuel .sk-emoji { font-size: 40px; filter: drop-shadow(0 4px 8px rgba(0,0,0,.2)); }
.sk-bien-corps { padding: 14px 16px 16px 16px; }
.sk-bien-prix { font-size: 1.25rem; font-weight: 800; color: var(--sk-encre); }
.sk-bien-prix small { font-size: .78rem; color: var(--sk-texte-3); font-weight: 600; }
.sk-bien-lieu { color: var(--sk-texte-2); font-size: .86rem; margin-top: 2px; }
.sk-bien-tags { display:flex; gap:6px; flex-wrap: wrap; margin-top: 10px; }

/* --- Pastilles -------------------------------------------------------- */
.sk-badge { display:inline-flex; align-items:center; gap:6px; border-radius: 999px; padding: 3px 10px;
  font-size: .74rem; font-weight: 700; line-height: 1.5; white-space: nowrap; }
.sk-b-vert { background: #E6F4F0; color: #0A5C4C; }
.sk-b-sable { background: #FDF0DA; color: #8A5A0B; }
.sk-b-bleu { background: #E7F0FC; color: #1A5BA8; }
.sk-b-rouge { background: #FDE8E8; color: #A11D1D; }
.sk-b-gris { background: #EEF2F6; color: #475569; }
.sk-b-violet { background: #EFEBFD; color: #4B33B5; }
.sk-tag { background: #F1F5F9; color: #334155; border-radius: 8px; padding: 3px 9px; font-size: .76rem; font-weight: 600; }

/* --- Email ------------------------------------------------------------ */
.sk-email { background: #F8FAFC; border: 1px solid var(--sk-bord); border-left: 4px solid var(--sk-sable);
  border-radius: 12px; padding: 12px 14px; white-space: pre-wrap; font-size: .88rem; color: #1E293B;
  max-height: 220px; overflow-y: auto; }
.sk-email-tete { font-size: .78rem; color: var(--sk-texte-2); margin-bottom: 6px; }

/* --- Créneaux --------------------------------------------------------- */
.sk-creneaux { display:flex; flex-direction: column; gap: 8px; }
.sk-creneau { display:flex; align-items:center; gap:10px; border:1px solid var(--sk-bord); border-radius: 12px;
  padding: 8px 12px; background: #FFFFFF; font-size: .86rem; }
.sk-creneau-num { width: 26px; height: 26px; border-radius: 8px; background: var(--sk-primaire); color:#fff;
  display:flex; align-items:center; justify-content:center; font-weight: 800; font-size: .8rem; flex-shrink: 0; }
.sk-creneau.choisi { border-color: var(--sk-primaire); background: var(--sk-primaire-clair); }

.sk-pilule { display:inline-block; border: 1px solid #CDE7DF; background: #F2FAF7; color: #0A5C4C;
  border-radius: 10px; padding: 5px 10px; margin: 3px; font-size: .8rem; font-weight: 700; }

/* --- Frise des traces ------------------------------------------------- */
.sk-frise { position: relative; padding-left: 22px; }
.sk-frise::before { content:""; position:absolute; left: 7px; top: 4px; bottom: 4px; width: 2px; background: var(--sk-bord); }
.sk-frise-el { position: relative; padding: 0 0 14px 0; }
.sk-frise-el::before { content:""; position:absolute; left: -20px; top: 4px; width: 12px; height: 12px;
  border-radius: 50%; background: var(--sk-primaire); border: 2px solid #fff; box-shadow: 0 0 0 2px var(--sk-primaire-clair); }
.sk-frise-el.erreur::before { background: #DC2626; box-shadow: 0 0 0 2px #FDE8E8; }
.sk-frise-titre { font-weight: 700; font-size: .86rem; color: var(--sk-encre); }
.sk-frise-meta { font-size: .76rem; color: var(--sk-texte-3); }
.sk-frise-detail { font-size: .78rem; color: var(--sk-texte-2); margin-top: 2px; word-break: break-word; }

/* --- Étapes du pipeline ---------------------------------------------- */
.sk-etapes { display:flex; gap: 10px; flex-wrap: wrap; }
.sk-etape { flex: 1 1 120px; background: var(--sk-surface); border:1px solid var(--sk-bord); border-radius: 14px;
  padding: 12px 14px; }
.sk-etape-num { font-size: .7rem; font-weight: 800; color: var(--sk-primaire); letter-spacing: .08em; }
.sk-etape-nom { font-weight: 700; font-size: .86rem; margin-top: 2px; }
.sk-etape-desc { font-size: .74rem; color: var(--sk-texte-3); }
.sk-etape.humain { border-color: #F3C46B; background: #FFFBF3; }
.sk-etape.humain .sk-etape-num { color: #B7791F; }

/* --- Boutons ---------------------------------------------------------- */
.stButton button, .stDownloadButton button, .stFormSubmitButton button {
  border-radius: 12px !important; font-weight: 700 !important; padding: .5rem 1rem !important;
  transition: transform .1s ease, box-shadow .1s ease;
}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"] {
  background: linear-gradient(135deg, #159B83, #0F7A67) !important; border: none !important;
  box-shadow: 0 6px 16px rgba(14,124,102,.28);
}
.stButton button:hover { transform: translateY(-1px); }

.stTabs [data-baseweb="tab-list"] { gap: 6px; }
.stTabs [data-baseweb="tab"] { border-radius: 10px 10px 0 0; padding: 8px 14px; font-weight: 700; }

textarea { border-radius: 12px !important; font-size: .9rem !important; line-height: 1.5 !important; }

.sk-vide { text-align:center; padding: 40px 20px; color: var(--sk-texte-2); }
.sk-vide .sk-vide-icone { font-size: 44px; }
.sk-vide b { color: var(--sk-encre); display:block; font-size: 1.05rem; margin: 8px 0 4px 0; }

#MainMenu, footer { visibility: hidden; }
</style>
"""


def appliquer_style():
    st.markdown(CSS, unsafe_allow_html=True)


def html(contenu: str):
    st.markdown(contenu, unsafe_allow_html=True)


def e(texte) -> str:
    """Échapper une valeur avant de l'insérer dans du HTML."""

    return escape("" if texte is None else str(texte))


def hero(sur_titre: str, titre: str, texte: str):
    html(
        f'<div class="sk-hero"><div class="sk-hero-sur">{e(sur_titre)}</div>'
        f"<h1>{e(titre)}</h1><p>{e(texte)}</p></div>"
    )


def entete(sur_titre: str, titre: str, texte: str = ""):
    html(
        f'<div class="sk-entete"><div class="sk-sur">{e(sur_titre)}</div>'
        f"<h1>{e(titre)}</h1><p>{e(texte)}</p></div>"
    )


def kpi(libelle, valeur, icone, note="", alerte=False) -> str:
    classe = "sk-kpi alerte" if alerte else "sk-kpi"
    return (
        f'<div class="{classe}"><div class="sk-kpi-tete">'
        f'<span class="sk-kpi-libelle">{e(libelle)}</span>'
        f'<span class="sk-kpi-icone">{icone}</span></div>'
        f'<div class="sk-kpi-valeur">{e(valeur)}</div>'
        f'<div class="sk-kpi-note">{e(note)}</div></div>'
    )


def badge(texte, couleur="gris") -> str:
    return f'<span class="sk-badge sk-b-{couleur}">{e(texte)}</span>'


def vide(icone, titre, texte):
    html(
        f'<div class="sk-carte sk-vide"><div class="sk-vide-icone">{icone}</div>'
        f"<b>{e(titre)}</b>{e(texte)}</div>"
    )


def email(expediteur, sujet, contenu, date=None) -> str:
    tete = f"De : {e(expediteur)}"
    if sujet:
        tete += f" · Objet : {e(sujet)}"
    if date:
        tete += f" · {e(date)}"
    return (
        f'<div class="sk-email-tete">{tete}</div>'
        f'<div class="sk-email">{e(contenu)}</div>'
    )


def montant(valeur) -> str:
    try:
        return f"{int(valeur):,}".replace(",", "\u202f") + " FCFA"
    except (TypeError, ValueError):
        return "—"


DEGRADES_QUARTIER = [
    ("#0F7A67", "#159B83"), ("#1A5BA8", "#3B82F6"), ("#B7791F", "#E9A23B"),
    ("#6D28D9", "#8B5CF6"), ("#BE185D", "#EC4899"), ("#0F766E", "#14B8A6"),
]


def carte_bien(bien: dict) -> str:
    """Carte visuelle d'un logement du catalogue."""

    a, b = DEGRADES_QUARTIER[
        sum(map(ord, str(bien["quartier"]))) % len(DEGRADES_QUARTIER)
    ]
    emoji = "🏡" if str(bien["type_bien"]).lower() == "maison" else "🏢"
    dispo = (
        badge("Disponible", "vert") if bien.get("disponible")
        else badge("Loué", "rouge")
    )
    return (
        '<div class="sk-bien">'
        f'<div class="sk-bien-visuel" style="background:linear-gradient(135deg,{a},{b})">'
        f'<span class="sk-emoji">{emoji}</span>{dispo}</div>'
        '<div class="sk-bien-corps">'
        f'<div class="sk-bien-prix">{e(montant(bien["loyer"]))} <small>/ mois</small></div>'
        f'<div class="sk-bien-lieu">📍 {e(bien["adresse"])}, {e(bien["quartier"])}</div>'
        '<div class="sk-bien-tags">'
        f'<span class="sk-tag">{e(bien["type_bien"])}</span>'
        f'<span class="sk-tag">{e(bien["nombre_pieces"])} pièces (F{e(bien["nombre_pieces"])})</span>'
        f'<span class="sk-tag">Réf. #{e(bien["id"])}</span>'
        "</div></div></div>"
    )


def liste_creneaux(creneaux, formateur, choisi=None) -> str:
    lignes = []
    for numero, creneau in enumerate(creneaux or [], start=1):
        classe = "sk-creneau choisi" if choisi == creneau.get("debut") else "sk-creneau"
        lignes.append(
            f'<div class="{classe}"><span class="sk-creneau-num">{numero}</span>'
            f'{e(formateur(creneau["debut"], creneau.get("fin")))}</div>'
        )
    return '<div class="sk-creneaux">' + "".join(lignes) + "</div>"
