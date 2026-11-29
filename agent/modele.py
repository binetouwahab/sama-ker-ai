
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI


# Chemin vers la racine du projet
BASE_DIR = Path(__file__).resolve().parent.parent

# Chemin vers le fichier .env
ENV_PATH = BASE_DIR / ".env"

# Charger les variables d'environnement
load_dotenv(ENV_PATH)


def obtenir_modele():
    """Initialiser et retourner le modèle Gemini."""

    cle_api = os.getenv("GOOGLE_API_KEY")

    if not cle_api:
        raise ValueError(
            "La clé API Gemini est introuvable dans le fichier .env."
        )

    modele = ChatGoogleGenerativeAI(
        model="gemini-3.8-flash",
        temperature=0,
        timeout=30,
        max_retries=1
    )

    return modele
