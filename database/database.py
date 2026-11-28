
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
