from database.initialiser_catalogue import initialiser_catalogue
from database.database import obtenir_tous_les_biens


def test_initialiser_catalogue_ajoute_les_biens_une_seule_fois():
    # Première initialisation
    initialiser_catalogue()

    biens = obtenir_tous_les_biens()

    assert len(biens) == 30

    # Deuxième initialisation
    initialiser_catalogue()

    biens = obtenir_tous_les_biens()

    assert len(biens) == 30