
from database.database import (
    rechercher_biens as rechercher_biens_db,
    obtenir_bien_par_id
)


def rechercher_biens(
    type_bien: str | None = None,
    quartier: str | None = None,
    loyer_max: int | None = None,
    nombre_pieces: int | None = None
) -> list | dict:
    """
    Rechercher les logements disponibles selon les critères fournis.

    Args:
        type_bien: Type de logement recherché.
        quartier: Quartier souhaité.
        loyer_max: Budget mensuel maximum en FCFA.
        nombre_pieces: Nombre de pièces souhaité.

    Returns:
        La liste des logements trouvés ou un message d'erreur.
    """
    try:
        biens = rechercher_biens_db(
            type_bien=type_bien,
            quartier=quartier,
            loyer_max=loyer_max,
            nombre_pieces=nombre_pieces,
            disponible=1
        )

        return biens

    except Exception as erreur:
        return {
            "erreur": "ECHEC_RECHERCHE",
            "message": f"Impossible de rechercher les logements : {erreur}"
        }


def detail_bien(id_bien: int) -> tuple | dict | None:
    """
    Consulter les détails d'un logement à partir de son identifiant.

    Args:
        id_bien: Identifiant du logement dans le catalogue.

    Returns:
        Les informations du logement, None si absent,
        ou un message d'erreur.
    """
    try:
        bien = obtenir_bien_par_id(id_bien)

        return bien

    except Exception as erreur:
        return {
            "erreur": "ECHEC_DETAIL",
            "message": f"Impossible de consulter ce logement : {erreur}"
        }
