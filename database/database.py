
import sqlite3
from pathlib import Path


# Déterminer le chemin de la base de données
BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "sama_ker.db"


def obtenir_connexion():
    """Créer une connexion à la base de données SQLite."""
    connexion = sqlite3.connect(DB_PATH)

    return connexion
