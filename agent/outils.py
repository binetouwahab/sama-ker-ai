from database.database import (
    rechercher_biens as rechercher_biens_db,
    obtenir_bien_par_id
)


def rechercher_biens(
    type_bien=None,
    quartier=None,
    loyer_max=None,
    nombre_pieces=None
):
    """Rechercher les biens immobiliers disponibles."""
    return rechercher_biens_db(
        type_bien=type_bien,
        quartier=quartier,
        loyer_max=loyer_max,
        nombre_pieces=nombre_pieces,
        disponible=1
    )


def detail_bien(id_bien):
    """Consulter les détails d'un bien immobilier."""
    return obtenir_bien_par_id(id_bien)