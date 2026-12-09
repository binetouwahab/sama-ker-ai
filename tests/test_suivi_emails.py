
import pytest

from database.database import (
    obtenir_connexion,
    creer_tables,
    revendiquer_email,
    terminer_traitement_email,
    marquer_email_en_erreur,
)


@pytest.fixture(autouse=True)
def preparer_base():
    """Initialiser la base avant chaque test et nettoyer les données de test."""
    creer_tables()

    connexion = obtenir_connexion()
    connexion.execute("""
        DELETE FROM emails_suivis
        WHERE id_message IN (
            'email_001',
            'email_002',
            'email_003',
            'email_004'
        )
    """)
    connexion.commit()
    connexion.close()


def obtenir_statut(id_message):
    connexion = obtenir_connexion()

    curseur = connexion.cursor()
    curseur.execute(
        "SELECT statut FROM emails_suivis WHERE id_message = ?",
        (id_message,)
    )

    resultat = curseur.fetchone()
    connexion.close()

    return resultat[0] if resultat else None


def test_nouvel_email_peut_etre_enregistre():
    assert revendiquer_email("email_001", "thread_001") is True
    assert obtenir_statut("email_001") == "en_cours"


def test_email_deja_enregistre_est_refuse():
    revendiquer_email("email_002", "thread_002")

    assert revendiquer_email("email_002", "thread_002") is False


def test_email_en_erreur_peut_etre_repris():
    revendiquer_email("email_003", "thread_003")
    marquer_email_en_erreur("email_003")

    assert revendiquer_email("email_003", "thread_003") is True
    assert obtenir_statut("email_003") == "en_cours"


def test_email_peut_etre_marque_comme_traite():
    revendiquer_email("email_004", "thread_004")

    assert terminer_traitement_email("email_004") is True
    assert obtenir_statut("email_004") == "traite"
