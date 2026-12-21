"""
Système de design du site public Sama Kër AI.

Couleurs (contrastes WCAG vérifiés) :
- bleu nuit #142B45 : navigation, hero, pied de page (blanc dessus : 14,4:1) ;
- émeraude #159B83 : accents et décor ; #0F7A67 pour le texte et les
  boutons (5,3:1 sur blanc), l'émeraude claire ne suffisant pas (3,5:1) ;
- doré #D5AE70 : uniquement sur bleu nuit (6,9:1) ou en décor ;
- anthracite #25313D : texte (12,5:1 sur blanc cassé).

Les valeurs venant d'un email, de l'agent ou de la base sont toujours
échappées (html.escape) avant d'être insérées dans la page.
"""

from html import escape

import streamlit as st

from interface.illustrations import ambiance_carte, src_visuel


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
  --nuit: #142B45; --nuit-2: #1C3A5C; --emeraude: #159B83; --emeraude-f: #0F7A67;
  --emeraude-c: #E3F3EF; --creme: #F8F9F6; --sable: #EDE6DA; --sable-f: #DCCFB9;
  --encre: #25313D; --encre-2: #5B6673; --dore: #D5AE70; --dore-f: #8A6A2F;
  --bord: #E4E1D9; --blanc: #FFFFFF;
  --ombre-1: 0 1px 2px rgba(20,43,69,.05), 0 2px 8px rgba(20,43,69,.05);
  --ombre-2: 0 12px 32px -8px rgba(20,43,69,.18);
  --rayon: 20px; --serif: 'Fraunces', Georgia, serif;
  --sans: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
}

html, body, .stApp, .stMarkdown, button, input, textarea, select, label {
  font-family: var(--sans) !important;
}
.stApp { background: var(--creme); color: var(--encre); }
.block-container { max-width: 1240px; padding-top: 4.6rem; padding-bottom: 0; }
#MainMenu, footer, [data-testid="stStatusWidget"] { visibility: hidden; }

/* --- Barre de navigation ------------------------------------------- */
header[data-testid="stHeader"] {
  background: rgba(248,249,246,.86); backdrop-filter: saturate(160%) blur(14px);
  -webkit-backdrop-filter: saturate(160%) blur(14px);
  border-bottom: 1px solid rgba(20,43,69,.06); height: 4rem;
}
header[data-testid="stHeader"] a, header[data-testid="stHeader"] span {
  font-weight: 700 !important; color: var(--nuit) !important;
}
header[data-testid="stHeader"] a { border-radius: 999px !important; transition: background .2s ease; }
header[data-testid="stHeader"] a:hover { background: var(--emeraude-c) !important; }
header[data-testid="stHeader"] a[aria-current="page"] { background: var(--nuit) !important; }
header[data-testid="stHeader"] a[aria-current="page"] span,
header[data-testid="stHeader"] a[aria-current="page"] p { color: #fff !important; }
[data-testid="stLogo"] { height: 2.4rem !important; max-height: 2.4rem !important; }

/* --- Typographie --------------------------------------------------- */
h1, h2, h3, .sk-serif { font-family: var(--serif) !important; letter-spacing: -0.015em; color: var(--nuit); }
.sk-surtitre { display:inline-flex; align-items:center; gap:8px; font-size:.76rem; font-weight:800;
  letter-spacing:.14em; text-transform:uppercase; color: var(--emeraude-f); }
.sk-surtitre::before { content:""; width:22px; height:2px; background: var(--dore); border-radius:2px; }
.sk-titre-section { font-family: var(--serif); font-weight:600; font-size: clamp(1.7rem, 3vw, 2.4rem);
  color: var(--nuit); margin: 10px 0 8px 0; line-height:1.15; }
.sk-chapo { color: var(--encre-2); font-size: 1.04rem; max-width: 640px; line-height:1.6; }

/* --- Apparition progressive ---------------------------------------- */
@keyframes sk-monte { from { opacity:0; transform: translateY(14px);} to { opacity:1; transform:none; } }
.sk-apparait { animation: sk-monte .6s cubic-bezier(.2,.7,.2,1) both; }
.sk-d1 { animation-delay: .08s } .sk-d2 { animation-delay: .16s } .sk-d3 { animation-delay: .24s }
@media (prefers-reduced-motion: reduce) { .sk-apparait { animation: none; } * { transition: none !important; } }

/* --- Hero ------------------------------------------------------------ */
.sk-hero { position:relative; overflow:hidden; border-radius: 32px; padding: 64px 56px 120px 56px;
  background:
    radial-gradient(70% 90% at 100% 0%, rgba(21,155,131,.38), transparent 60%),
    radial-gradient(50% 60% at 0% 100%, rgba(213,174,112,.22), transparent 60%),
    linear-gradient(160deg, #142B45 0%, #10243A 100%);
  color:#fff; display:grid; grid-template-columns: 1.15fr .85fr; gap: 40px; align-items:center; }
.sk-hero::after { content:""; position:absolute; inset:0; pointer-events:none;
  background-image: radial-gradient(rgba(255,255,255,.06) 1px, transparent 1px); background-size: 22px 22px;
  mask-image: linear-gradient(90deg, transparent, #000 60%); }
.sk-hero-badge { display:inline-flex; gap:8px; align-items:center; background: rgba(255,255,255,.08);
  border:1px solid rgba(255,255,255,.14); border-radius:999px; padding:6px 14px; font-size:.8rem; font-weight:700; color:#E9DCC4; }
.sk-hero-badge i { width:8px; height:8px; border-radius:50%; background: var(--emeraude); box-shadow:0 0 0 4px rgba(21,155,131,.25); }
.sk-hero h1 { color:#fff !important; font-size: clamp(2.3rem, 4.8vw, 3.7rem); line-height:1.05; margin: 18px 0 16px 0; font-weight:600; }
.sk-hero h1 em { font-style: italic; color: var(--dore); }
.sk-hero p { color: rgba(255,255,255,.80); font-size: 1.1rem; line-height:1.65; max-width: 540px; margin:0; }
.sk-hero-visuel { position:relative; z-index:1; }
.sk-hero-visuel img { width:100%; border-radius: 24px; box-shadow: 0 30px 60px -20px rgba(0,0,0,.5);
  border: 1px solid rgba(255,255,255,.12); display:block; }
.sk-hero-flottant { position:absolute; left:-26px; bottom:-22px; background:#fff; color: var(--encre);
  border-radius:18px; padding:12px 16px; box-shadow: var(--ombre-2); display:flex; gap:12px; align-items:center; }
.sk-hero-flottant b { font-size: 1.05rem; color: var(--nuit); display:block; }
.sk-hero-flottant small { color: var(--encre-2); font-size:.78rem; }
.sk-pastille { width:40px; height:40px; border-radius:12px; display:flex; align-items:center; justify-content:center;
  background: var(--emeraude-c); font-size:20px; flex-shrink:0; }

/* --- Panneau de recherche (chevauche le hero) ----------------------- */
.st-key-recherche { margin: -86px 40px 0 40px; position:relative; z-index:3; background:#fff; border-radius:24px;
  padding: 22px 24px 18px 24px !important; box-shadow: var(--ombre-2); border:1px solid var(--bord); }
.st-key-recherche label p { font-weight:700 !important; color: var(--nuit) !important; font-size:.8rem !important;
  text-transform: uppercase; letter-spacing:.06em; }

/* --- Widgets --------------------------------------------------------- */
div[data-baseweb="select"] > div, .stTextInput input, .stNumberInput input, div[data-baseweb="input"] {
  border-radius: 14px !important; border-color: var(--bord) !important; background:#fff !important; min-height: 46px;
}
div[data-baseweb="select"] > div:focus-within, .stTextInput input:focus { border-color: var(--emeraude-f) !important;
  box-shadow: 0 0 0 3px rgba(21,155,131,.18) !important; }
.stButton button, .stFormSubmitButton button, .stLinkButton a {
  border-radius: 14px !important; font-weight: 700 !important; min-height: 46px;
  transition: transform .15s ease, box-shadow .2s ease, background .2s ease !important;
}
.stButton button:active, .stFormSubmitButton button:active { transform: scale(.97); }
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"], .stLinkButton a[kind="primary"] {
  background: var(--emeraude-f) !important; border: none !important; color:#fff !important;
  box-shadow: 0 8px 20px -6px rgba(15,122,103,.55);
}
.stButton button[kind="primary"]:hover, .stFormSubmitButton button[kind="primary"]:hover, .stLinkButton a[kind="primary"]:hover {
  background: #0C6656 !important; transform: translateY(-1px); box-shadow: 0 12px 24px -8px rgba(15,122,103,.6);
}
.stButton button[kind="secondary"], .stLinkButton a[kind="secondary"] { background:#fff !important; border:1px solid var(--bord) !important; color: var(--nuit) !important; }
.stButton button[kind="secondary"]:hover, .stLinkButton a[kind="secondary"]:hover { border-color: var(--emeraude-f) !important; color: var(--emeraude-f) !important; }
.stButton button:focus-visible, .stLinkButton a:focus-visible, a:focus-visible { outline: 3px solid var(--dore) !important; outline-offset: 2px; }

/* --- Chiffres -------------------------------------------------------- */
.sk-chiffres { display:grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-top: 34px; }
.sk-chiffre { background:#fff; border:1px solid var(--bord); border-radius: 18px; padding: 18px 20px; }
.sk-chiffre b { font-family: var(--serif); font-size: 2rem; color: var(--nuit); display:block; line-height:1.1; font-weight:600; }
.sk-chiffre span { color: var(--encre-2); font-size:.86rem; }

/* --- Carte logement ------------------------------------------------- */
a.sk-carte { display:block; text-decoration:none !important; color: inherit !important; background:#fff;
  border-radius: var(--rayon); overflow:hidden; border:1px solid var(--bord); box-shadow: var(--ombre-1);
  transition: transform .25s cubic-bezier(.2,.7,.2,1), box-shadow .25s ease, border-color .25s ease; margin-bottom: 22px; }
a.sk-carte:hover { transform: translateY(-6px); box-shadow: var(--ombre-2); border-color: transparent; }
.sk-carte-visuel { position:relative; aspect-ratio: 4 / 2.7; overflow:hidden; background: var(--sable); }
.sk-carte-visuel img { width:100%; height:100%; object-fit:cover; display:block; transition: transform .6s cubic-bezier(.2,.7,.2,1); }
a.sk-carte:hover .sk-carte-visuel img { transform: scale(1.05); }
.sk-etiquettes { position:absolute; top:12px; left:12px; right:12px; display:flex; justify-content:space-between; gap:8px; }
.sk-etiquette { background: rgba(255,255,255,.94); color: var(--nuit); font-size:.72rem; font-weight:800;
  border-radius:999px; padding:5px 11px; letter-spacing:.02em; backdrop-filter: blur(6px); }
.sk-etiquette.dispo { background: var(--emeraude-f); color:#fff; }
.sk-etiquette.loue { background: var(--nuit); color:#fff; }
.sk-illus { position:absolute; bottom:10px; right:12px; font-size:.66rem; font-weight:700; color: rgba(255,255,255,.95);
  background: rgba(20,43,69,.55); padding:3px 8px; border-radius:999px; }
.sk-carte-corps { padding: 16px 18px 18px 18px; }
.sk-prix { font-family: var(--serif); font-size: 1.45rem; font-weight:600; color: var(--nuit); }
.sk-prix small { font-family: var(--sans); font-size: .8rem; color: var(--encre-2); font-weight:600; }
.sk-lieu { color: var(--encre-2); font-size:.9rem; margin-top: 3px; display:flex; gap:6px; align-items:center; }
.sk-specs { display:flex; gap:8px; flex-wrap:wrap; margin-top: 12px; padding-top: 12px; border-top: 1px dashed var(--bord); }
.sk-spec { display:inline-flex; gap:6px; align-items:center; font-size:.8rem; font-weight:700; color: var(--encre);
  background: var(--creme); border-radius:10px; padding:5px 10px; }
.sk-voir { margin-top: 14px; display:flex; justify-content:space-between; align-items:center; font-weight:800;
  color: var(--emeraude-f); font-size:.9rem; }
.sk-voir span:last-child { transition: transform .2s ease; }
a.sk-carte:hover .sk-voir span:last-child { transform: translateX(4px); }

.sk-grille-cartes { display:grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 22px; }
.sk-grille-cartes a.sk-carte { margin-bottom: 0; }

/* Carte compacte (dans la conversation) */
a.sk-carte.mini { display:grid; grid-template-columns: 120px 1fr; margin-bottom: 10px; }
a.sk-carte.mini .sk-carte-visuel { aspect-ratio: auto; height:100%; min-height: 104px; }
a.sk-carte.mini .sk-carte-corps { padding: 12px 14px; }
a.sk-carte.mini .sk-prix { font-size: 1.15rem; }
a.sk-carte.mini .sk-specs { margin-top: 8px; padding-top: 8px; }

/* --- Avantages et étapes -------------------------------------------- */
.sk-grille-3 { display:grid; grid-template-columns: repeat(3, 1fr); gap: 18px; }
.sk-grille-4 { display:grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
.sk-avantage { background:#fff; border:1px solid var(--bord); border-radius: var(--rayon); padding: 26px;
  transition: transform .25s ease, box-shadow .25s ease; }
.sk-avantage:hover { transform: translateY(-4px); box-shadow: var(--ombre-2); }
.sk-avantage .sk-icone { width:52px; height:52px; border-radius:16px; display:flex; align-items:center; justify-content:center;
  font-size:24px; background: linear-gradient(135deg, var(--emeraude-c), #fff); border:1px solid #CFE9E2; margin-bottom: 16px; }
.sk-avantage h3 { font-size: 1.2rem; margin: 0 0 8px 0; font-weight:600; }
.sk-avantage p { color: var(--encre-2); margin:0; line-height:1.6; font-size:.95rem; }

.sk-bande { background: var(--sable); border-radius: 32px; padding: 54px 48px; position:relative; overflow:hidden; }
.sk-etape { position:relative; background: rgba(255,255,255,.7); border:1px solid rgba(20,43,69,.08); border-radius: 18px; padding: 22px; }
.sk-etape .sk-num { font-family: var(--serif); font-size: 2.2rem; color: var(--emeraude-f); font-weight:600; line-height:1; }
.sk-etape h4 { margin: 10px 0 6px 0; font-size: 1.02rem; color: var(--nuit); font-weight:800; }
.sk-etape p { margin:0; color: var(--encre-2); font-size: .9rem; line-height:1.55; }
.sk-etape.humain { background: var(--nuit); border-color: var(--nuit); }
.sk-etape.humain h4 { color:#fff; } .sk-etape.humain p { color: rgba(255,255,255,.78); }
.sk-etape.humain .sk-num { color: var(--dore); }

/* --- Bandeau d'appel ------------------------------------------------- */
.sk-appel { border-radius: 32px; padding: 48px; background: linear-gradient(135deg, #0F7A67, #142B45);
  color:#fff; display:flex; justify-content:space-between; gap: 24px; align-items:center; flex-wrap:wrap; }
.sk-appel h2 { color:#fff !important; margin:0 0 6px 0; font-size: clamp(1.6rem, 3vw, 2.2rem); }
.sk-appel p { margin:0; color: rgba(255,255,255,.82); }

/* --- Fiche logement -------------------------------------------------- */
.sk-galerie { display:grid; grid-template-columns: 2fr 1fr; grid-template-rows: 1fr 1fr; gap: 10px; border-radius: 24px; overflow:hidden; }
.sk-galerie figure { margin:0; position:relative; overflow:hidden; background: var(--sable); }
.sk-galerie figure:first-child { grid-row: span 2; }
.sk-galerie img { width:100%; height:100%; object-fit:cover; display:block; min-height: 180px; transition: transform .6s ease; }
.sk-galerie figure:hover img { transform: scale(1.04); }
.sk-galerie figcaption { position:absolute; left:12px; bottom:12px; background: rgba(20,43,69,.66); color:#fff;
  font-size:.72rem; font-weight:700; padding:4px 10px; border-radius:999px; }
.st-key-panneau_visite { background:#fff; border:1px solid var(--bord); border-radius: 24px; padding: 24px !important;
  box-shadow: var(--ombre-2); position: sticky; top: 5rem; }
.sk-panneau { background:#fff; border:1px solid var(--bord); border-radius: 24px; padding: 24px; box-shadow: var(--ombre-1); }
.sk-carac { display:grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.sk-carac div { background: var(--creme); border-radius: 14px; padding: 14px; }
.sk-carac small { color: var(--encre-2); font-size:.76rem; font-weight:700; text-transform:uppercase; letter-spacing:.05em; display:block; }
.sk-carac b { color: var(--nuit); font-size: 1.02rem; }
.sk-liste { list-style:none; padding:0; margin:0; }
.sk-liste li { padding: 9px 0 9px 28px; position:relative; color: var(--encre); border-bottom: 1px solid #F0EDE6; }
.sk-liste li::before { content:"✓"; position:absolute; left:0; top:9px; width:20px; height:20px; border-radius:6px;
  background: var(--emeraude-c); color: var(--emeraude-f); font-size:.75rem; font-weight:800; display:flex; align-items:center; justify-content:center; }
.sk-note { background: #FBF6EC; border:1px solid #EBDDC2; border-radius: 14px; padding: 12px 14px; color: #5C4A28; font-size:.88rem; }
.sk-creneau { display:inline-flex; flex-direction:column; align-items:center; background: var(--creme); border:1px solid var(--bord);
  border-radius: 14px; padding: 8px 12px; margin: 4px; min-width: 92px; }
.sk-creneau b { color: var(--nuit); font-size: .95rem; } .sk-creneau small { color: var(--encre-2); font-size: .74rem; }
.sk-fil-ariane { font-size:.86rem; color: var(--encre-2); margin-bottom: 14px; }
.sk-fil-ariane a { color: var(--emeraude-f) !important; font-weight:700; text-decoration:none; }

/* --- Assistant ------------------------------------------------------- */
/* L'agent a pour avatar le logo (image), le client un emoji : c'est ce qui distingue les deux bulles. */
[data-testid="stChatMessageContent"] table { display:block; overflow-x:auto; max-width:100%; }
[data-testid="stChatMessage"] { background: transparent !important; padding: 6px 0 !important; gap: 12px; }
[data-testid="stChatMessage"]:not(:has([data-testid="stChatMessageAvatarImage"])) { flex-direction: row-reverse; }
[data-testid="stChatMessage"]:not(:has([data-testid="stChatMessageAvatarImage"])) [data-testid="stChatMessageContent"] {
  background: var(--nuit); color:#fff; border-radius: 20px 20px 4px 20px; padding: 12px 16px; max-width: 78%; margin-left:auto; flex: 0 1 auto; width:auto; }
[data-testid="stChatMessage"]:not(:has([data-testid="stChatMessageAvatarImage"])) [data-testid="stChatMessageContent"] p { color:#fff !important; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarImage"]) [data-testid="stChatMessageContent"] {
  background:#fff; border:1px solid var(--bord); border-radius: 20px 20px 20px 4px; padding: 14px 18px; box-shadow: var(--ombre-1); }
[data-testid="stChatInput"] { border-radius: 18px !important; border: 1px solid var(--bord) !important; background:#fff !important;
  box-shadow: var(--ombre-2) !important; }
[data-testid="stChatInput"] textarea { font-size: 1rem !important; }
[data-testid="stChatInputSubmitButton"] { background: var(--emeraude-f) !important; border-radius: 12px !important; }
.sk-accueil-chat { text-align:center; padding: 26px 10px 8px 10px; }
.sk-accueil-chat .sk-orbe { width:74px; height:74px; margin: 0 auto 14px auto; border-radius: 24px;
  background: conic-gradient(from 210deg, #159B83, #142B45, #D5AE70, #159B83); display:flex; align-items:center; justify-content:center;
  box-shadow: 0 18px 40px -12px rgba(21,155,131,.55); animation: sk-flotte 5s ease-in-out infinite; }
.sk-accueil-chat .sk-orbe span { width:58px; height:58px; border-radius:19px; background: var(--nuit); display:flex; align-items:center; justify-content:center; font-size: 28px; color: var(--dore); }
@keyframes sk-flotte { 50% { transform: translateY(-6px) rotate(3deg); } }
.sk-statut { display:inline-flex; align-items:center; gap:8px; font-size:.8rem; font-weight:700; border-radius:999px; padding:5px 12px; }
.sk-statut i { width:8px; height:8px; border-radius:50%; }
.sk-statut.ok { background: var(--emeraude-c); color: var(--emeraude-f); } .sk-statut.ok i { background: var(--emeraude); }
.sk-statut.ko { background: #FBF0E4; color: #8A4B12; } .sk-statut.ko i { background: #D98A3D; }
@keyframes sk-points { 0%, 80%, 100% { opacity:.25; transform: translateY(0);} 40% { opacity:1; transform: translateY(-3px);} }
.sk-ecrit { display:inline-flex; gap:5px; padding: 6px 0; vertical-align: middle; } .sk-ecrit i { width:8px; height:8px; border-radius:50%; background: var(--emeraude-f); animation: sk-points 1.2s infinite; }
.sk-ecrit i:nth-child(2) { animation-delay: .15s } .sk-ecrit i:nth-child(3) { animation-delay: .3s }

/* --- États vides ----------------------------------------------------- */
.sk-vide { text-align:center; background:#fff; border:1px dashed var(--sable-f); border-radius: 24px; padding: 48px 20px; }
.sk-vide .sk-vide-icone { font-size: 42px; } .sk-vide h3 { margin: 10px 0 6px 0; font-size: 1.3rem; }
.sk-vide p { color: var(--encre-2); margin: 0 auto; max-width: 460px; }

/* --- Pied de page ---------------------------------------------------- */
.sk-pied { background: var(--nuit); color: rgba(255,255,255,.78); border-radius: 32px 32px 0 0; padding: 52px 48px 26px 48px; margin-top: 70px; }
.sk-pied-grille { display:grid; grid-template-columns: 1.4fr 1fr 1fr 1.2fr; gap: 32px; }
.sk-pied, .sk-pied p, .sk-pied li, .sk-pied a, .sk-pied span { font-family: var(--sans) !important; }
.stButton button:disabled, .stButton button:disabled:hover {
  background: #E4E1D9 !important; color: #5B6673 !important; border-color: #E4E1D9 !important;
  box-shadow: none !important; cursor: not-allowed !important; transform: none !important; }
.sk-pied h5 { color: var(--dore); font-size:.76rem; letter-spacing:.14em; text-transform:uppercase; margin: 0 0 14px 0; font-weight:800; }
.sk-pied a { color: rgba(255,255,255,.86) !important; text-decoration:none; display:block; padding: 4px 0; font-weight:600; }
.sk-pied a:hover { color: #fff !important; }
.sk-pied p, .sk-pied li { font-size:.9rem; line-height:1.65; }
.sk-pied ul { padding-left: 18px; margin: 0; }
.sk-pied-bas { border-top: 1px solid rgba(255,255,255,.12); margin-top: 34px; padding-top: 18px; display:flex;
  justify-content:space-between; gap: 12px; flex-wrap:wrap; font-size:.8rem; color: rgba(255,255,255,.6); }
.sk-marque { display:flex; gap:12px; align-items:center; margin-bottom: 12px; }
.sk-marque b { font-family: var(--serif); font-size: 1.4rem; color:#fff; font-weight:600; }

/* --- Tablette -------------------------------------------------------- */
@media (max-width: 1024px) {
  .sk-hero { grid-template-columns: 1fr; padding: 48px 36px 110px 36px; }
  .sk-hero-visuel { max-width: 520px; }
  .sk-grille-4 { grid-template-columns: repeat(2, 1fr); }
  .sk-pied-grille { grid-template-columns: 1fr 1fr; }
}

/* --- Mobile : composants repensés ----------------------------------- */
@media (max-width: 640px) {
  [data-testid="stHorizontalBlock"]:has(.st-key-panneau_visite) { flex-direction: column-reverse; }
  .block-container { padding-left: 14px; padding-right: 14px; padding-top: 4.2rem; }
  .sk-hero { border-radius: 24px; padding: 32px 22px 96px 22px; gap: 22px; }
  .sk-hero p { font-size: 1rem; }
  .sk-hero-flottant { left: 10px; bottom: -18px; padding: 10px 12px; }
  .st-key-recherche { margin: -70px 6px 0 6px; padding: 16px !important; border-radius: 20px; }
  .sk-chiffres { grid-template-columns: repeat(2, 1fr); gap: 10px; }
  .sk-chiffre { padding: 14px; } .sk-chiffre b { font-size: 1.6rem; }
  .sk-grille-3, .sk-grille-4 { grid-template-columns: 1fr; }
  .sk-bande, .sk-appel { padding: 32px 20px; border-radius: 24px; }
  .sk-galerie { grid-template-columns: 1fr 1fr; grid-template-rows: auto auto; border-radius: 18px; }
  .sk-galerie figure:first-child { grid-column: span 2; grid-row: auto; }
  .sk-galerie img { min-height: 120px; }
  .sk-carac { grid-template-columns: 1fr 1fr; }
  a.sk-carte:hover { transform: none; }
  .sk-grille-cartes { grid-template-columns: 1fr; gap: 16px; }
  a.sk-carte.mini { grid-template-columns: 78px 1fr; }
  a.sk-carte.mini .sk-illus { font-size:.58rem !important; padding:2px 6px !important; left:4px !important; right:auto !important; bottom:4px !important; }
  a.sk-carte.mini .sk-carte-corps { padding: 10px 12px; }
  a.sk-carte.mini .sk-prix { font-size: 1.02rem; }
  a.sk-carte.mini .sk-prix small { font-size:.7rem; }
  [data-testid="stChatMessage"] { gap: 8px; }
  [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarImage"]) [data-testid="stChatMessageContent"] { padding: 12px 12px; }
  [data-testid="stChatMessage"]:not(:has([data-testid="stChatMessageAvatarImage"])) [data-testid="stChatMessageContent"] { max-width: 88%; }
  .sk-pied { padding: 36px 22px 22px 22px; border-radius: 24px 24px 0 0; }
  .sk-pied-grille { grid-template-columns: 1fr; gap: 22px; }
}
</style>
"""


def appliquer_style():
    st.markdown(CSS, unsafe_allow_html=True)


def html(contenu: str):
    st.markdown(contenu, unsafe_allow_html=True)


def e(valeur) -> str:
    return escape("" if valeur is None else str(valeur))


def montant(valeur) -> str:
    try:
        return f"{int(valeur):,}".replace(",", "\u202f") + "\u00a0F\u00a0CFA"
    except (TypeError, ValueError):
        return "—"


def lien_fiche(bien) -> str:
    return f"/logement?bien={int(bien['id'])}"


def carte_logement(bien, mini=False, nouvel_onglet=False, delai=0) -> str:
    """Carte cliquable d'un logement, avec ses vraies caractéristiques."""

    src, photo = src_visuel(bien, ambiance_carte(bien))
    maison = str(bien["type_bien"]).lower() == "maison"
    statut = (
        '<span class="sk-etiquette dispo">Disponible</span>'
        if bien.get("disponible", True) else
        '<span class="sk-etiquette loue">Déjà loué</span>'
    )
    cible = ' target="_blank" rel="noopener"' if nouvel_onglet else ' target="_self"'
    pieces = bien.get("nombre_pieces")
    illustration = "" if photo else '<span class="sk-illus">Illustration</span>'
    classe = "sk-carte mini" if mini else f"sk-carte sk-apparait sk-d{delai % 4}"
    alt = f"{bien['type_bien']} à {bien['quartier']}" + ("" if photo else " (illustration)")

    return (
        f'<a class="{classe}" href="{lien_fiche(bien)}"{cible} '
        f'aria-label="{e(bien["type_bien"])} à {e(bien["quartier"])}, {e(montant(bien["loyer"]))} par mois">'
        f'<div class="sk-carte-visuel"><img src="{src}" alt="{e(alt)}" loading="lazy">'
        + ("" if mini else
           f'<div class="sk-etiquettes"><span class="sk-etiquette">{"🏡 Maison" if maison else "🏢 Appartement"}</span>{statut}</div>')
        + f"{illustration}</div>"
        '<div class="sk-carte-corps">'
        f'<div class="sk-prix">{e(montant(bien["loyer"]))} <small>/ mois</small></div>'
        f'<div class="sk-lieu">📍 {e(bien["quartier"])} · {e(bien["adresse"])}</div>'
        '<div class="sk-specs">'
        f'<span class="sk-spec">▦ {e(pieces)} pièces</span>'
        f'<span class="sk-spec">F{e(pieces)}</span>'
        f'<span class="sk-spec">Réf. {e(bien["id"])}</span>'
        "</div>"
        + ("" if mini else '<div class="sk-voir"><span>Voir le logement</span><span>→</span></div>')
        + "</div></a>"
    )


def grille_cartes(biens):
    """Grille responsive qui conserve l'ordre des biens sur mobile."""

    html(
        '<div class="sk-grille-cartes">'
        + "".join(carte_logement(bien, delai=i) for i, bien in enumerate(biens))
        + "</div>"
    )


def etat_vide(icone, titre, texte):
    html(
        f'<div class="sk-vide sk-apparait"><div class="sk-vide-icone">{icone}</div>'
        f"<h3>{e(titre)}</h3><p>{e(texte)}</p></div>"
    )


def entete_section(surtitre, titre, chapo=""):
    html(
        f'<div class="sk-apparait"><span class="sk-surtitre">{e(surtitre)}</span>'
        f'<div class="sk-titre-section">{e(titre)}</div>'
        + (f'<p class="sk-chapo">{e(chapo)}</p>' if chapo else "")
        + "</div>"
    )


def espace(hauteur=32):
    html(f'<div style="height:{int(hauteur)}px"></div>')
