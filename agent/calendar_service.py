
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from dotenv import load_dotenv




# Chemin racine du projet
BASE_DIR = Path(__file__).resolve().parent.parent

# Charger les variables du fichier .env
load_dotenv(BASE_DIR / ".env")

# Paramètres des visites
TIMEZONE = ZoneInfo("Africa/Dakar")
DUREE_VISITE = timedelta(minutes=45)
PAS_CRENEAUX = timedelta(minutes=15)

HEURE_DEBUT = time(9, 0)
HEURE_FIN = time(18, 0)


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


def obtenir_id_agenda_conseiller(numero_conseiller: int):
    """Retourne l'identifiant Google Calendar d'un conseiller."""

    if numero_conseiller not in (1, 2, 3):
        raise ValueError("Le numéro du conseiller doit être 1, 2 ou 3.")

    nom_variable = f"CALENDAR_ID_CONSEILLER_{numero_conseiller}"

    calendar_id = os.getenv(nom_variable)

    if not calendar_id:
        raise ValueError(
            f"La variable {nom_variable} est absente du fichier .env."
        )

    return calendar_id




def lister_creneaux_libres(
    date_debut: date,
    date_fin: date,
    numero_conseiller: int
):
    """Recherche les créneaux libres d'un conseiller sur une période."""

    if date_fin < date_debut:
        raise ValueError("La date de fin doit être après la date de début.")

    calendar_id = obtenir_id_agenda_conseiller(numero_conseiller)

    debut_periode = datetime.combine(
        date_debut,
        HEURE_DEBUT,
        tzinfo=TIMEZONE
    )

    fin_periode = datetime.combine(
        date_fin,
        HEURE_FIN,
        tzinfo=TIMEZONE
    )

    service = obtenir_service_calendar()

    resultat = service.freebusy().query(
        body={
            "timeMin": debut_periode.isoformat(),
            "timeMax": fin_periode.isoformat(),
            "timeZone": "Africa/Dakar",
            "items": [{"id": calendar_id}]
        }
    ).execute()

    periodes_occupees = resultat["calendars"][calendar_id].get("busy", [])

    periodes_occupees = [
        {
            "start": datetime.fromisoformat(
                periode["start"].replace("Z", "+00:00")
            ).astimezone(TIMEZONE),
            "end": datetime.fromisoformat(
                periode["end"].replace("Z", "+00:00")
            ).astimezone(TIMEZONE)
        }
        for periode in periodes_occupees
    ]

    creneaux_libres = []
    jour = date_debut

    while jour <= date_fin:

        if jour.weekday() != 6:  # Exclure le dimanche

            debut_journee = datetime.combine(
                jour, HEURE_DEBUT, tzinfo=TIMEZONE
            )

            fin_journee = datetime.combine(
                jour, HEURE_FIN, tzinfo=TIMEZONE
            )

            debut_creneau = debut_journee

            while debut_creneau + DUREE_VISITE <= fin_journee:

                fin_creneau = debut_creneau + DUREE_VISITE

                est_disponible = not any(
                    debut_creneau < periode["end"]
                    and fin_creneau > periode["start"]
                    for periode in periodes_occupees
                )

                if est_disponible:
                    creneaux_libres.append({
                        "conseiller": numero_conseiller,
                        "debut": debut_creneau.isoformat(),
                        "fin": fin_creneau.isoformat()
                    })

                debut_creneau += PAS_CRENEAUX

        jour += timedelta(days=1)

    return creneaux_libres



