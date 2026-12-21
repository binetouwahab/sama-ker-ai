
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(ENV_PATH)

MODELE_PAR_DEFAUT = "openai/gpt-oss-120b"


def nom_modele():
    """Modèle Groq utilisé, modifiable avec la variable GROQ_MODELE."""

    return os.getenv("GROQ_MODELE") or MODELE_PAR_DEFAUT


def obtenir_modele():
    cle_api = os.getenv("GROQ_API_KEY")

    if not cle_api:
        raise ValueError(
            "La clé API Groq est introuvable dans le fichier .env."
        )

    modele = ChatGroq(
        model=nom_modele(),
        temperature=0,
        timeout=30,
        max_retries=1
    )

    return modele
