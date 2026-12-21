"""
Visuels des logements.

Le catalogue ne contient pas encore de photographies. Chaque bien
reçoit donc une illustration vectorielle dessinée à partir de ses
vraies caractéristiques (type, nombre de pièces, quartier côtier
ou non). Elle est toujours présentée comme une illustration.

Pour utiliser une vraie photo, déposer interface/assets/biens/<id>.jpg
(ou .png / .webp) : elle remplace automatiquement l'illustration.
"""

import base64
from functools import lru_cache
from pathlib import Path


DOSSIER_PHOTOS = Path(__file__).resolve().parent / "assets" / "biens"

QUARTIERS_COTIERS = {
    "almadies", "ngor", "ouakam", "yoff", "saly", "fann", "plateau", "rufisque",
}

NUIT = "#142B45"
EMERAUDE = "#159B83"
EMERAUDE_FONCE = "#0F7A67"
SABLE = "#EDE6DA"
DORE = "#D5AE70"
CREME = "#F8F9F6"

CIELS = {
    "jour": ("#BFE0DA", "#F4EFE6"),
    "crepuscule": ("#1E3A5A", "#E9C48A"),
    "nuit": ("#0B1A2C", "#21466B"),
}


def _graine(bien):
    return int(bien["id"]) * 7919


def _palmier(x, y, h, couleur="#0F5E50"):
    return (
        f'<path d="M{x} {y} q -6 {-h/2} 4 {-h}" stroke="#7A5A3A" stroke-width="5" '
        'fill="none" stroke-linecap="round"/>'
        f'<g transform="translate({x+4} {y-h})" fill="{couleur}">'
        '<path d="M0 0 q -28 -8 -44 10 q 22 -16 44 -10z"/>'
        '<path d="M0 0 q 28 -8 44 10 q -22 -16 -44 -10z"/>'
        '<path d="M0 0 q -14 -24 -36 -26 q 22 6 36 26z"/>'
        '<path d="M0 0 q 14 -24 36 -26 q -22 6 -36 26z"/>'
        '<path d="M0 0 q 2 -26 -6 -38 q 12 14 6 38z"/></g>'
    )


def _immeuble(bien, ambiance, x0=132, sol=212):
    graine = _graine(bien)
    etages = 3 + min(int(bien.get("nombre_pieces") or 2), 5) // 2 + graine % 2
    largeur, h_etage = 150, 26
    haut = sol - etages * h_etage - 40
    facade = "#FFFFFF" if graine % 3 else "#F1E9DC"
    lumiere = ambiance != "jour"

    parties = [
        f'<rect x="{x0 + 8}" y="{haut + 8}" width="{largeur}" height="{sol - haut - 8}" '
        f'fill="{NUIT}" opacity=".18" rx="3"/>',
        f'<rect x="{x0}" y="{haut}" width="{largeur}" height="{sol - haut}" fill="{facade}" rx="3"/>',
        f'<rect x="{x0 - 4}" y="{haut - 6}" width="{largeur + 8}" height="8" fill="{NUIT}" rx="2"/>',
    ]
    for etage in range(etages):
        y = haut + 12 + etage * h_etage
        for colonne in range(4):
            x = x0 + 12 + colonne * 35
            allumee = lumiere and (graine + etage * 5 + colonne * 3) % 4 != 0
            parties.append(
                f'<rect x="{x}" y="{y}" width="24" height="15" rx="2" '
                f'fill="{DORE if allumee else "#9FC9C1"}" opacity="{0.95 if allumee else 0.9}"/>'
            )
        parties.append(
            f'<rect x="{x0 + 6}" y="{y + 17}" width="{largeur - 12}" height="3" '
            f'fill="{EMERAUDE_FONCE}" opacity=".55" rx="1"/>'
        )
    parties.append(
        f'<rect x="{x0 + largeur / 2 - 13}" y="{sol - 30}" width="26" height="30" '
        f'fill="{NUIT}" rx="13" ry="13"/>'
    )
    return "".join(parties)


def _villa(bien, ambiance, x0=110, sol=212):
    graine = _graine(bien)
    pieces = int(bien.get("nombre_pieces") or 3)
    largeur = 150 + min(pieces, 5) * 8
    lumiere = ambiance != "jour"
    fenetre = DORE if lumiere else "#9FC9C1"
    mur = "#FFFFFF" if graine % 2 else "#F4ECDF"

    return "".join([
        f'<rect x="{x0 + 8}" y="{sol - 92}" width="{largeur}" height="92" fill="{NUIT}" opacity=".16" rx="3"/>',
        # Volume principal
        f'<rect x="{x0}" y="{sol - 74}" width="{largeur}" height="74" fill="{mur}" rx="3"/>',
        f'<rect x="{x0 - 5}" y="{sol - 80}" width="{largeur + 10}" height="8" fill="{NUIT}" rx="2"/>',
        # Étage en retrait
        f'<rect x="{x0 + 18}" y="{sol - 126}" width="{largeur * .55}" height="48" fill="{mur}" rx="3"/>',
        f'<rect x="{x0 + 14}" y="{sol - 131}" width="{largeur * .55 + 8}" height="7" fill="{NUIT}" rx="2"/>',
        f'<rect x="{x0 + 30}" y="{sol - 116}" width="30" height="22" rx="11" fill="{fenetre}"/>',
        f'<rect x="{x0 + 70}" y="{sol - 116}" width="30" height="22" rx="11" fill="{fenetre}"/>',
        # Garde-corps de la terrasse
        f'<rect x="{x0 + largeur * .62}" y="{sol - 92}" width="{largeur * .34}" height="3" fill="{EMERAUDE_FONCE}"/>',
        # Rez-de-chaussée
        f'<rect x="{x0 + 16}" y="{sol - 58}" width="34" height="26" rx="3" fill="{fenetre}"/>',
        f'<rect x="{x0 + 12}" y="{sol - 60}" width="6" height="30" fill="{EMERAUDE}"/>',
        f'<rect x="{x0 + 48}" y="{sol - 60}" width="6" height="30" fill="{EMERAUDE}"/>',
        f'<path d="M{x0 + largeur / 2 - 14} {sol} v -34 a 14 14 0 0 1 28 0 v 34z" fill="{DORE}"/>',
        f'<rect x="{x0 + largeur - 54}" y="{sol - 58}" width="34" height="26" rx="3" fill="{fenetre}"/>',
        # Muret et grille
        f'<rect x="{x0 - 30}" y="{sol - 16}" width="{largeur + 60}" height="16" fill="{SABLE}"/>',
        f'<rect x="{x0 - 30}" y="{sol - 18}" width="{largeur + 60}" height="3" fill="#D9CDB8"/>',
    ])


def _interieur(bien):
    """Pièce de vie : mur sable, baie vitrée, canapé, plante, suspension."""

    graine = _graine(bien)
    canape, dossier = ((NUIT, "#22405F"), (EMERAUDE_FONCE, "#13917A"), ("#6B4E2E", "#86643F"))[graine % 3]
    decalage = (0, -150)[graine % 2]

    return f"""
<rect width="400" height="260" fill="#F3ECE0"/>
<rect y="196" width="400" height="64" fill="#E2D6C2"/>
<g transform="translate({decalage} 0)">
<rect x="232" y="46" width="132" height="128" rx="6" fill="#BFE0DA"/>
<rect x="232" y="132" width="132" height="42" fill="#8FC7BB" opacity=".7"/>
<circle cx="330" cy="82" r="14" fill="{DORE}" opacity=".9"/>
<rect x="294" y="46" width="6" height="128" fill="#FFFFFF"/>
<rect x="226" y="42" width="144" height="8" rx="3" fill="#FFFFFF"/></g>
<line x1="112" y1="0" x2="112" y2="52" stroke="{NUIT}" stroke-width="2"/>
<path d="M92 52 h40 l-8 18 h-24z" fill="{DORE}"/>
<g transform="translate({-decalage * 1.2} 0)">
<rect x="40" y="150" width="170" height="40" rx="14" fill="{canape}"/>
<rect x="48" y="128" width="154" height="34" rx="12" fill="{dossier}"/>
<rect x="58" y="140" width="36" height="22" rx="8" fill="{DORE}" opacity=".85"/>
<rect x="50" y="188" width="8" height="12" fill="{canape}"/><rect x="192" y="188" width="8" height="12" fill="{canape}"/>
<ellipse cx="128" cy="222" rx="70" ry="10" fill="#D5C7AF"/></g>
<rect x="374" y="150" width="14" height="50" rx="4" fill="#C9A26A"/>
<path d="M381 150 q -22 -30 -6 -64 q 4 30 6 64z M381 150 q 20 -36 2 -70 q -2 34 -2 70z" fill="{EMERAUDE_FONCE}"/>
"""


@lru_cache(maxsize=512)
def _svg(cle):
    bien = dict(cle[0])
    ambiance = cle[1]

    if ambiance == "interieur":
        corps = _interieur(bien)
    else:
        haut, bas = CIELS[ambiance]
        graine = _graine(bien)
        cotier = str(bien["quartier"]).lower() in QUARTIERS_COTIERS
        maison = str(bien["type_bien"]).lower() == "maison"
        astre = (
            f'<circle cx="{300 + graine % 50}" cy="58" r="20" fill="{DORE}" opacity=".95"/>'
            if ambiance != "nuit" else
            f'<circle cx="{300 + graine % 50}" cy="52" r="14" fill="#F4EFE6"/>'
            f'<circle cx="{306 + graine % 50}" cy="47" r="12" fill="{CIELS["nuit"][0]}"/>'
        )
        mer = (
            '<rect y="176" width="400" height="24" fill="#2E8C7D" opacity=".55"/>'
            '<rect y="184" width="400" height="2" fill="#FFFFFF" opacity=".35"/>'
            if cotier else
            f'<path d="M0 186 q 60 -22 120 -6 t 140 -4 t 140 4 v 20 h -400z" fill="{EMERAUDE}" opacity=".25"/>'
        )
        etoiles = "".join(
            f'<circle cx="{(graine * (i + 3)) % 400}" cy="{(graine * (i + 7)) % 110}" r="1.2" fill="#FFFFFF" opacity=".7"/>'
            for i in range(18)
        ) if ambiance == "nuit" else ""
        corps = (
            f'<defs><linearGradient id="c" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{haut}"/><stop offset="1" stop-color="{bas}"/>'
            f"</linearGradient></defs>"
            f'<rect width="400" height="260" fill="url(#c)"/>{etoiles}{astre}{mer}'
            f'<rect y="200" width="400" height="60" fill="{SABLE}"/>'
            f'<rect y="200" width="400" height="4" fill="#DCCFB9"/>'
            + (_villa(bien, ambiance) if maison else _immeuble(bien, ambiance))
            + _palmier(70, 212, 92) + _palmier(352, 214, 70, "#127A68")
        )

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 260" '
        f'preserveAspectRatio="xMidYMid slice">{corps}</svg>'
    )


def _cle(bien, ambiance):
    champs = ("id", "type_bien", "quartier", "nombre_pieces")
    return (tuple((c, bien.get(c)) for c in champs), ambiance)


def photo_reelle(bien):
    """Chemin d'une vraie photo du bien, si l'agence en a déposé une."""

    for extension, mime in (("jpg", "jpeg"), ("jpeg", "jpeg"), ("png", "png"), ("webp", "webp")):
        chemin = DOSSIER_PHOTOS / f"{bien['id']}.{extension}"
        if chemin.exists():
            return chemin, mime
    return None


def src_visuel(bien, ambiance="jour"):
    """Source d'image (data URI) : photo réelle si disponible, sinon illustration."""

    if ambiance == "jour":
        reelle = photo_reelle(bien)
        if reelle:
            chemin, mime = reelle
            donnees = base64.b64encode(chemin.read_bytes()).decode("ascii")
            return f"data:image/{mime};base64,{donnees}", True

    svg = _svg(_cle(bien, ambiance))
    donnees = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{donnees}", False


def ambiance_carte(bien):
    """Varier les ambiances du catalogue de façon stable."""

    return ("jour", "jour", "crepuscule")[_graine(bien) % 3]
