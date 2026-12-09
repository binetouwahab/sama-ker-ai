
from database.database import (
    obtenir_connexion,
    creer_tables,
    ajouter_bien,
    obtenir_tous_les_biens,
    rechercher_biens,
    modifier_bien,
    supprimer_bien
)

import database.database as database_module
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




from database.database import obtenir_connexion, creer_tables, ajouter_bien


def test_ajouter_bien():
    creer_tables()

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("DELETE FROM biens")
    connexion.commit()
    connexion.close()

    ajouter_bien(
        "Appartement",
        "Almadies",
        "Route des Almadies",
        350000,
        3
    )

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("SELECT * FROM biens")

    resultat = curseur.fetchone()

    assert resultat is not None
    assert resultat[1] == "Appartement"
    assert resultat[2] == "Almadies"
    assert resultat[4] == 350000

    connexion.close()




def test_obtenir_tous_les_biens():
    creer_tables()

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("DELETE FROM biens")
    connexion.commit()
    connexion.close()

    ajouter_bien(
        "Appartement",
        "Almadies",
        "Route des Almadies",
        350000,
        3
    )

    ajouter_bien(
        "Maison",
        "Mermoz",
        "Rue MZ 12",
        500000,
        5
    )

    biens = obtenir_tous_les_biens()

    assert len(biens) == 2
    assert biens[0][1] == "Appartement"
    assert biens[1][1] == "Maison"




def test_rechercher_biens():
    creer_tables()

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("DELETE FROM biens")
    connexion.commit()
    connexion.close()

    ajouter_bien(
        "Appartement",
        "Almadies",
        "Route des Almadies",
        350000,
        3
    )

    ajouter_bien(
        "Maison",
        "Mermoz",
        "Rue MZ 12",
        500000,
        5
    )

    ajouter_bien(
        "Appartement",
        "Almadies",
        "Route du Méridien",
        600000,
        4
    )

    biens = rechercher_biens(
        type_bien="Appartement",
        quartier="Almadies",
        loyer_max=400000
    )

    assert len(biens) == 1
    assert biens[0][1] == "Appartement"
    assert biens[0][2] == "Almadies"
    assert biens[0][4] == 350000




def test_modifier_bien():
    creer_tables()

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("DELETE FROM biens")
    connexion.commit()
    connexion.close()

    ajouter_bien(
        "Appartement",
        "Almadies",
        "Route des Almadies",
        350000,
        3
    )

    biens = obtenir_tous_les_biens()
    id_bien = biens[0][0]

    resultat = modifier_bien(
        id_bien,
        loyer=400000
    )

    assert resultat is True

    biens = obtenir_tous_les_biens()

    assert biens[0][4] == 400000




def test_supprimer_bien():
    creer_tables()

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("DELETE FROM biens")
    connexion.commit()
    connexion.close()

    ajouter_bien(
        "Appartement",
        "Almadies",
        "Route des Almadies",
        350000,
        3
    )

    biens = obtenir_tous_les_biens()
    id_bien = biens[0][0]

    resultat = supprimer_bien(id_bien)

    assert resultat is True

    biens = obtenir_tous_les_biens()

    assert len(biens) == 0




def test_reprendre_email_en_erreur_et_refuser_email_deja_traite(
    monkeypatch,
    tmp_path
):
    # Utiliser une base SQLite temporaire pour ne pas toucher
    # à la vraie base de données du projet.
    monkeypatch.setattr(
        database_module,
        "DB_PATH",
        tmp_path / "test_sama_ker.db"
    )

    database_module.creer_tables()

    connexion = database_module.obtenir_connexion()

    # Préparer deux emails : un en erreur et un déjà traité.
    connexion.execute("""
        INSERT INTO emails_suivis (
            id_message, thread_id, statut
        )
        VALUES
            ('email_erreur', 'thread_001', 'erreur'),
            ('email_traite', 'thread_002', 'traite')
    """)

    connexion.commit()
    connexion.close()

    # CAS 1 : un email en erreur doit pouvoir être repris.
    resultat_erreur = database_module.revendiquer_email(
        "email_erreur",
        "thread_001"
    )

    assert resultat_erreur is True

    connexion = database_module.obtenir_connexion()

    curseur = connexion.cursor()
    curseur.execute("""
        SELECT statut
        FROM emails_suivis
        WHERE id_message = ?
    """, ("email_erreur",))

    statut_erreur = curseur.fetchone()[0]

    connexion.close()

    assert statut_erreur == "en_cours"

    # CAS 2 : un email déjà traité ne doit pas être repris.
    resultat_traite = database_module.revendiquer_email(
        "email_traite",
        "thread_002"
    )

    assert resultat_traite is False
