
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(ENV_PATH)


def obtenir_modele():
    cle_api = os.getenv("GROQ_API_KEY")

    if not cle_api:
        raise ValueError(
            "La clé API Groq est introuvable dans le fichier .env."
        )

    modele = ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0,
        timeout=30,
        max_retries=1
    )

    return modele
