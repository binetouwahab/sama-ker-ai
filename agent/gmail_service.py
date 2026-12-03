
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from agent.calendar_service import (
    FICHIER_CREDENTIALS,
    FICHIER_TOKEN,
    SCOPES,
)


def obtenir_service_gmail():
    """Créer une connexion avec l'API Gmail."""

    if not FICHIER_CREDENTIALS.exists():
        raise FileNotFoundError(
            "Le fichier credentials.json est introuvable."
        )

    identifiants = None

    if FICHIER_TOKEN.exists():
        identifiants = Credentials.from_authorized_user_file(
            str(FICHIER_TOKEN),
            SCOPES
        )

    if not identifiants or not identifiants.valid:

        if identifiants and identifiants.expired and identifiants.refresh_token:
            identifiants.refresh(Request())

        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(FICHIER_CREDENTIALS),
                SCOPES
            )

            identifiants = flow.run_local_server(port=0)

        FICHIER_TOKEN.write_text(
            identifiants.to_json(),
            encoding="utf-8"
        )

    service = build(
        "gmail",
        "v1",
        credentials=identifiants
    )

    return service
