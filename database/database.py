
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
    """Créer les tables nécessaires au catalogue immobilier."""

    connexion = obtenir_connexion()

    curseur = connexion.cursor()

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




def modifier_bien(id_bien, type_bien=None, quartier=None, adresse=None,
                  loyer=None, nombre_pieces=None, disponible=None):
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