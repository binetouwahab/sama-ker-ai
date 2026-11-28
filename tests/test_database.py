
from database.database import obtenir_connexion


def test_connexion_database():
    connexion = obtenir_connexion()

    assert connexion is not None

    connexion.close()




from database.database import obtenir_connexion, creer_tables


def test_connexion_database():
    connexion = obtenir_connexion()

    assert connexion is not None

    connexion.close()


def test_table_biens_est_creee():
    # Créer les tables
    creer_tables()

    # Ouvrir une connexion
    connexion = obtenir_connexion()

    # Créer un curseur
    curseur = connexion.cursor()

    # Vérifier l'existence de la table biens
    curseur.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name = 'biens'
    """)

    resultat = curseur.fetchone()

    assert resultat is not None

    connexion.close()
