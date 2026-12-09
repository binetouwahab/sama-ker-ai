
import sqlite3
from pathlib import Path


# Déterminer le chemin de la base de données
BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "sama_ker.db"


def obtenir_connexion():
    """Créer une connexion à la base de données SQLite."""
    connexion = sqlite3.connect(DB_PATH)
    return connexion


def creer_tables():
    """Créer les tables nécessaires au projet."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    # Table du catalogue immobilier
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS biens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type_bien TEXT NOT NULL,
            quartier TEXT NOT NULL,
            adresse TEXT NOT NULL,
            loyer INTEGER NOT NULL,
            nombre_pieces INTEGER,
            disponible INTEGER NOT NULL DEFAULT 1
        )
    """)

    # Table de répartition automatique des conseillers
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS repartition_conseillers (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            prochain_conseiller INTEGER NOT NULL
            CHECK (prochain_conseiller BETWEEN 1 AND 3)
        )
    """)

    # Initialiser la répartition uniquement si elle n'existe pas
    curseur.execute("""
        INSERT OR IGNORE INTO repartition_conseillers (
            id,
            prochain_conseiller
        )
        VALUES (1, 1)
    """)


    # Table de suivi des emails reçus
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS emails_suivis (
            id_message TEXT PRIMARY KEY,
            thread_id TEXT NOT NULL,
            statut TEXT NOT NULL DEFAULT 'en_cours',
            date_traitement DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connexion.commit()
    connexion.close()






def ajouter_bien(type_bien, quartier, adresse, loyer, nombre_pieces, disponible=1):
    """Ajouter un bien immobilier dans le catalogue."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("""
        INSERT INTO biens (
            type_bien,
            quartier,
            adresse,
            loyer,
            nombre_pieces,
            disponible
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        type_bien,
        quartier,
        adresse,
        loyer,
        nombre_pieces,
        disponible
    ))

    connexion.commit()
    connexion.close()


def obtenir_tous_les_biens():
    """Récupérer tous les biens immobiliers du catalogue."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("""
        SELECT *
        FROM biens
    """)

    biens = curseur.fetchall()
    connexion.close()

    return biens


def rechercher_biens(
    type_bien=None,
    quartier=None,
    loyer_max=None,
    nombre_pieces=None,
    disponible=1
):
    """Rechercher des biens immobiliers selon plusieurs critères."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    conditions = []
    valeurs = []

    if type_bien is not None:
        conditions.append("LOWER(type_bien) = LOWER(?)")
        valeurs.append(type_bien)

    if quartier is not None:
        conditions.append("quartier LIKE ?")
        valeurs.append(f"%{quartier}%")

    if loyer_max is not None:
        conditions.append("loyer <= ?")
        valeurs.append(loyer_max)

    if nombre_pieces is not None:
        conditions.append("nombre_pieces = ?")
        valeurs.append(nombre_pieces)

    if disponible is not None:
        conditions.append("disponible = ?")
        valeurs.append(disponible)

    requete = "SELECT * FROM biens"

    if conditions:
        requete += " WHERE " + " AND ".join(conditions)

    curseur.execute(requete, valeurs)

    biens = curseur.fetchall()
    connexion.close()

    return biens


def modifier_bien(
    id_bien,
    type_bien=None,
    quartier=None,
    adresse=None,
    loyer=None,
    nombre_pieces=None,
    disponible=None
):
    """Modifier les informations d'un bien immobilier."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    modifications = []
    valeurs = []

    if type_bien is not None:
        modifications.append("type_bien = ?")
        valeurs.append(type_bien)

    if quartier is not None:
        modifications.append("quartier = ?")
        valeurs.append(quartier)

    if adresse is not None:
        modifications.append("adresse = ?")
        valeurs.append(adresse)

    if loyer is not None:
        modifications.append("loyer = ?")
        valeurs.append(loyer)

    if nombre_pieces is not None:
        modifications.append("nombre_pieces = ?")
        valeurs.append(nombre_pieces)

    if disponible is not None:
        modifications.append("disponible = ?")
        valeurs.append(disponible)

    if not modifications:
        connexion.close()
        return False

    requete = "UPDATE biens SET " + ", ".join(modifications)
    requete += " WHERE id = ?"

    valeurs.append(id_bien)

    curseur.execute(requete, valeurs)

    connexion.commit()

    resultat = curseur.rowcount > 0

    connexion.close()

    return resultat


def supprimer_bien(id_bien):
    """Supprimer un bien immobilier du catalogue."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("""
        DELETE FROM biens
        WHERE id = ?
    """, (id_bien,))

    connexion.commit()

    resultat = curseur.rowcount > 0

    connexion.close()

    return resultat


def obtenir_bien_par_id(id_bien):
    """Récupérer un bien immobilier à partir de son identifiant."""

    connexion = obtenir_connexion()
    curseur = connexion.cursor()

    curseur.execute("""
        SELECT *
        FROM biens
        WHERE id = ?
    """, (id_bien,))

    bien = curseur.fetchone()
    connexion.close()

    return bien


def attribuer_prochain_conseiller():
    """
    Attribuer automatiquement le prochain conseiller.

    La répartition suit l'ordre 1, 2, 3, puis recommence.
    """

    connexion = obtenir_connexion()

    try:
        # Empêcher deux traitements simultanés de lire
        # le même numéro de conseiller.
        connexion.execute("BEGIN IMMEDIATE")

        curseur = connexion.cursor()

        curseur.execute("""
            SELECT prochain_conseiller
            FROM repartition_conseillers
            WHERE id = 1
        """)

        resultat = curseur.fetchone()

        if resultat is None:
            raise RuntimeError(
                "La table de répartition n'est pas initialisée. "
                "Exécute d'abord creer_tables()."
            )

        numero_conseiller = resultat[0]

        prochain = (numero_conseiller % 3) + 1

        curseur.execute("""
            UPDATE repartition_conseillers
            SET prochain_conseiller = ?
            WHERE id = 1
        """, (prochain,))

        connexion.commit()

        return numero_conseiller

    except Exception:
        connexion.rollback()
        raise

    finally:
        connexion.close()



def revendiquer_email(id_message, thread_id):
    """
    Réserver un email pour éviter de le traiter deux fois.
    Retourne True si l'email peut être traité.
    """

    connexion = obtenir_connexion()

    try:
        connexion.execute("BEGIN IMMEDIATE")

        curseur = connexion.cursor()

        curseur.execute("""
            INSERT OR IGNORE INTO emails_suivis (
                id_message,
                thread_id,
                statut
            )
            VALUES (?, ?, 'en_cours')
        """, (id_message, thread_id))

        if curseur.rowcount == 0:
            # Autoriser une nouvelle tentative si le précédent
            # traitement s'est terminé en erreur.
            curseur.execute("""
                UPDATE emails_suivis
                SET statut = 'en_cours',
                    date_traitement = CURRENT_TIMESTAMP
                WHERE id_message = ?
                AND statut = 'erreur'
            """, (id_message,))

        autorise = curseur.rowcount > 0

        connexion.commit()

        return autorise

    except Exception:
        connexion.rollback()
        raise

    finally:
        connexion.close()


def terminer_traitement_email(id_message):
    """Marquer un email comme traité."""

    connexion = obtenir_connexion()

    try:
        curseur = connexion.cursor()

        curseur.execute("""
            UPDATE emails_suivis
            SET statut = 'traite'
            WHERE id_message = ?
        """, (id_message,))

        connexion.commit()

        return curseur.rowcount > 0

    finally:
        connexion.close()


def marquer_email_en_erreur(id_message):
    """Marquer un email dont le traitement a échoué."""

    connexion = obtenir_connexion()

    try:
        curseur = connexion.cursor()

        curseur.execute("""
            UPDATE emails_suivis
            SET statut = 'erreur'
            WHERE id_message = ?
        """, (id_message,))

        connexion.commit()

        return curseur.rowcount > 0

    finally:
        connexion.close()




def obtenir_messages_suivis():
    """Récupérer les identifiants, conversations et statuts des messages suivis."""

    connexion = obtenir_connexion()

    try:
        curseur = connexion.cursor()

        curseur.execute("""
            SELECT id_message, thread_id, statut
            FROM emails_suivis
        """)

        messages = curseur.fetchall()

        return [
            {
                "id_message": message[0],
                "thread_id": message[1],
                "statut": message[2]
            }
            for message in messages
        ]

    finally:
        connexion.close()
