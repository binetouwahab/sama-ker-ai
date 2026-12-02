
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


# Chemin racine du projet
BASE_DIR = Path(__file__).resolve().parent.parent

# Emplacement des fichiers OAuth
FICHIER_CREDENTIALS = BASE_DIR / "credentials" / "credentials.json"
FICHIER_TOKEN = BASE_DIR / "credentials" / "token.json"

# Autorisation de gérer les agendas et les événements
SCOPES = ["https://www.googleapis.com/auth/calendar"]


def obtenir_service_calendar():
    """Authentifie le compte Google et retourne le service Calendar."""

    if not FICHIER_CREDENTIALS.exists():
        raise FileNotFoundError(
            f"Fichier OAuth introuvable : {FICHIER_CREDENTIALS}"
        )

    identifiants = None

    # Réutiliser le jeton s'il existe déjà
    if FICHIER_TOKEN.exists():
        identifiants = Credentials.from_authorized_user_file(
            str(FICHIER_TOKEN), SCOPES
        )

    # Vérifier si les identifiants sont valides
    if not identifiants or not identifiants.valid:

        # Renouveler le jeton s'il a expiré
        if (
            identifiants
            and identifiants.expired
            and identifiants.refresh_token
        ):
            identifiants.refresh(Request())

        else:
            # Première connexion : ouvrir la page Google
            flow = InstalledAppFlow.from_client_secrets_file(
                str(FICHIER_CREDENTIALS),
                SCOPES
            )
            identifiants = flow.run_local_server(port=0)

        # Sauvegarder le jeton pour les prochaines connexions
        FICHIER_TOKEN.write_text(
            identifiants.to_json(),
            encoding="utf-8"
        )

    # Construire le service Google Calendar
    service = build(
        "calendar",
        "v3",
        credentials=identifiants
    )

    return service


def lister_agendas():
    """Retourne les agendas accessibles par le compte Google."""

    service = obtenir_service_calendar()

    resultat = service.calendarList().list().execute()

    return resultat.get("items", [])


if __name__ == "__main__":
    agendas = lister_agendas()

    print("\nConnexion Google Calendar réussie !")
    print("\nAgendas accessibles :")

    for agenda in agendas:
        print(f"- {agenda['summary']} | ID : {agenda['id']}")




def creer_agendas_conseillers():
    """Crée les trois agendas s'ils n'existent pas déjà."""

    service = obtenir_service_calendar()

    noms_agendas = [
        "Amina - Sama Ker",
        "Mamadou - Sama Ker",
        "Binetou - Sama Ker",
    ]

    agendas_existants = lister_agendas()

    noms_existants = {
        agenda["summary"] for agenda in agendas_existants
    }

    for nom in noms_agendas:

        if nom in noms_existants:
            print(f"Agenda déjà existant : {nom}")
            continue

        nouvel_agenda = {
            "summary": nom,
            "timeZone": "Africa/Dakar"
        }

        agenda = service.calendars().insert(
            body=nouvel_agenda
        ).execute()

        print(f"Agenda créé : {agenda['summary']}")
