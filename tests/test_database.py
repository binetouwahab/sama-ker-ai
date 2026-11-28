
from database.database import obtenir_connexion


def test_connexion_database():
    connexion = obtenir_connexion()

    assert connexion is not None

    connexion.close()
