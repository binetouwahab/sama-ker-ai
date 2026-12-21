import argparse
import unicodedata

from fastmcp import FastMCP

from database.database import (
    rechercher_biens as rechercher_biens_db,
    obtenir_bien_par_id,
    obtenir_tous_les_biens
)


# Création du serveur MCP
mcp = FastMCP("catalogue-immobilier")


@mcp.tool()
def rechercher_biens(
    type_bien: str | None = None,
    quartier: str | None = None,
    loyer_max: int | None = None,
    nombre_pieces: int | None = None
) -> list | dict:
    """
    Rechercher les logements disponibles dans le catalogue immobilier.

    Critères possibles :
    - type_bien : appartement ou maison
    - quartier : quartier recherché
    - loyer_max : budget mensuel maximum en FCFA
    - nombre_pieces : nombre de pièces souhaité
    """

    try:
        biens = rechercher_biens_db(
            type_bien=type_bien,
            quartier=quartier,
            loyer_max=loyer_max,
            nombre_pieces=nombre_pieces,
            disponible=1
        )

        resultats = []

        for bien in biens:
            resultats.append({
                "id": bien[0],
                "type_bien": bien[1],
                "quartier": bien[2],
                "adresse": bien[3],
                "loyer": bien[4],
                "nombre_pieces": bien[5],
                "disponible": bool(bien[6])
            })

        return resultats

    except Exception as erreur:
        return {
            "erreur": "ECHEC_RECHERCHE",
            "message": str(erreur)
        }


@mcp.tool()
def detail_bien(id_bien: int) -> dict:
    """
    Obtenir les informations détaillées d'un logement
    à partir de son identifiant.
    """

    try:
        bien = obtenir_bien_par_id(id_bien)

        if bien is None:
            return {
                "erreur": "BIEN_INTROUVABLE",
                "message": f"Aucun logement trouvé avec l'identifiant {id_bien}."
            }

        return {
            "id": bien[0],
            "type_bien": bien[1],
            "quartier": bien[2],
            "adresse": bien[3],
            "loyer": bien[4],
            "nombre_pieces": bien[5],
            "disponible": bool(bien[6])
        }

    except Exception as erreur:
        return {
            "erreur": "ECHEC_DETAIL",
            "message": str(erreur)
        }



def _ordre_alphabetique(texte: str) -> str:
    """Clé de tri qui ignore accents et majuscules (Sacré-Cœur après Rufisque)."""

    sans_accents = unicodedata.normalize("NFKD", texte)
    return "".join(c for c in sans_accents if not unicodedata.combining(c)).casefold()


def zones_couvertes() -> str:
    """
    Quartiers où l'agence a des biens, lus dans le catalogue.

    La liste suit le catalogue : un bien ajouté dans un nouveau
    quartier y apparaît sans modifier ce fichier.
    """

    try:
        quartiers = sorted(
            {bien[2].strip() for bien in obtenir_tous_les_biens() if bien[2]},
            key=_ordre_alphabetique,
        )
    except Exception:
        quartiers = []

    if not quartiers:
        return "Consultez le catalogue pour connaître les quartiers disponibles."
    if len(quartiers) == 1:
        return f"{quartiers[0]}."
    return ", ".join(quartiers[:-1]) + f" et {quartiers[-1]}."


@mcp.resource("agence://informations")
def informations_agence() -> str:
    """
    Informations générales sur l'agence immobilière.
    """
    return f"""
    INFORMATIONS SUR L'AGENCE IMMOBILIÈRE

    Horaires de visite :
    Lundi au vendredi : 09h00 - 18h00
    Samedi : 09h00 - 13h00
    Dimanche : Fermé

    Les visites se font uniquement sur rendez-vous.

    Zones couvertes :
    {zones_couvertes()}

    Conditions de location :
    - Fournir une pièce d'identité valide.
    - Un mois de loyer à l'avance.
    - Une caution équivalente à un mois de loyer.
    - Des frais d'agence équivalents à un demi-mois de loyer.
    """





if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http"],
        default="stdio"
    )

    args = parser.parse_args()

    mcp.run(transport=args.transport)

