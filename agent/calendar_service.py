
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

# Horaires de visite publiés par l'agence (ressource agence://informations)
HEURE_DEBUT = time(9, 0)
HEURE_FIN = time(18, 0)
HEURE_FIN_SAMEDI = time(13, 0)


def heure_fin(jour: date) -> time:
    """Heure de fermeture des visites pour ce jour (13 h le samedi)."""

    return HEURE_FIN_SAMEDI if jour.weekday() == 5 else HEURE_FIN


def _verifier_horaires(debut_visite: datetime, fin_visite: datetime):
    """Refuse une visite hors des horaires de l'agence."""

    if debut_visite.weekday() == 6:
        raise ValueError("Les visites ne sont pas autorisées le dimanche.")

    if debut_visite.time().replace(tzinfo=None) < HEURE_DEBUT:
        raise ValueError("Les visites commencent à 9 h.")

    fermeture = heure_fin(debut_visite.date())
    if (
        fin_visite.date() != debut_visite.date()
        or fin_visite.time().replace(tzinfo=None) > fermeture
    ):
        raise ValueError(
            f"Les visites doivent se terminer avant {fermeture.hour} h ce jour-là."
        )


# Emplacement des fichiers OAuth
FICHIER_CREDENTIALS = BASE_DIR / "credentials" / "credentials.json"
FICHIER_TOKEN = BASE_DIR / "credentials" / "token.json"

# Autorisation de gérer les agendas et les événements
SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/gmail.modify"
]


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
                jour, heure_fin(jour), tzinfo=TIMEZONE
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




def creer_rendez_vous(
    numero_conseiller: int,
    debut: str,
    nom_client: str,
    adresse_bien: str
):
    """Crée un rendez-vous de visite dans l'agenda d'un conseiller."""

    # Récupérer l'agenda du conseiller
    calendar_id = obtenir_id_agenda_conseiller(numero_conseiller)

    # Convertir la date reçue en objet datetime
    debut_visite = datetime.fromisoformat(debut)

    # Vérifier que la date contient un fuseau horaire
    if debut_visite.tzinfo is None:
        raise ValueError("La date doit contenir un fuseau horaire.")

    debut_visite = debut_visite.astimezone(TIMEZONE)

    # Calculer automatiquement la fin de la visite
    fin_visite = debut_visite + DUREE_VISITE

    # Vérifier les horaires autorisés
    _verifier_horaires(debut_visite, fin_visite)

    # Vérifier que l'heure de début respecte les intervalles de 15 minutes
    if debut_visite.minute % 15 != 0 or debut_visite.second != 0:
        raise ValueError("L'heure doit être un multiple de 15 minutes.")

    service = obtenir_service_calendar()

    # Vérifier une dernière fois que le créneau est libre
    disponibilite = service.freebusy().query(
        body={
            "timeMin": debut_visite.isoformat(),
            "timeMax": fin_visite.isoformat(),
            "timeZone": "Africa/Dakar",
            "items": [{"id": calendar_id}]
        }
    ).execute()

    periodes_occupees = disponibilite["calendars"][calendar_id].get(
        "busy", []
    )

    if periodes_occupees:
        raise ValueError(
            "Ce créneau n'est plus disponible pour ce conseiller."
        )

    # Préparer les informations du rendez-vous
    evenement = {
        "summary": f"Visite immobilière - {nom_client}",
        "location": adresse_bien,
        "description": (
            f"Client : {nom_client}\n"
            f"Conseiller : {numero_conseiller}\n"
            f"Adresse du logement : {adresse_bien}"
        ),
        "start": {
            "dateTime": debut_visite.isoformat(),
            "timeZone": "Africa/Dakar"
        },
        "end": {
            "dateTime": fin_visite.isoformat(),
            "timeZone": "Africa/Dakar"
        }
    }

    # Enregistrer le rendez-vous dans Google Calendar
    resultat = service.events().insert(
        calendarId=calendar_id,
        body=evenement
    ).execute()

    return {
        "id": resultat["id"],
        "lien": resultat.get("htmlLink"),
        "titre": resultat["summary"],
        "debut": debut_visite.isoformat(),
        "fin": fin_visite.isoformat()
    }




def modifier_rendez_vous(
    numero_conseiller: int,
    event_id: str,
    nouveau_debut: str
):
    """Déplace un rendez-vous existant vers un nouveau créneau."""

    if not event_id:
        raise ValueError("L'identifiant du rendez-vous est obligatoire.")

    calendar_id = obtenir_id_agenda_conseiller(numero_conseiller)

    debut_visite = datetime.fromisoformat(nouveau_debut)

    if debut_visite.tzinfo is None:
        raise ValueError("La date doit contenir un fuseau horaire.")

    debut_visite = debut_visite.astimezone(TIMEZONE)
    fin_visite = debut_visite + DUREE_VISITE

    # Vérifier les horaires autorisés
    _verifier_horaires(debut_visite, fin_visite)

    if (
        debut_visite.minute % 15 != 0
        or debut_visite.second != 0
        or debut_visite.microsecond != 0
    ):
        raise ValueError("L'heure doit être un multiple de 15 minutes.")

    service = obtenir_service_calendar()

    # Récupérer le rendez-vous existant
    evenement = service.events().get(
        calendarId=calendar_id,
        eventId=event_id
    ).execute()

    if evenement.get("status") == "cancelled":
        raise ValueError("Ce rendez-vous a déjà été annulé.")

    # Rechercher les événements qui occupent le nouveau créneau.
    # On exclut le rendez-vous que nous sommes en train de déplacer.
    evenements = service.events().list(
        calendarId=calendar_id,
        timeMin=debut_visite.isoformat(),
        timeMax=fin_visite.isoformat(),
        singleEvents=True,
        maxResults=2500
    ).execute()

    for autre_evenement in evenements.get("items", []):

        if autre_evenement["id"] == event_id:
            continue

        debut_autre = autre_evenement["start"]

        # Un événement sur toute la journée bloque le créneau.
        if "date" in debut_autre:
            raise ValueError("Ce créneau est déjà occupé.")

        debut_autre = datetime.fromisoformat(
            debut_autre["dateTime"].replace("Z", "+00:00")
        ).astimezone(TIMEZONE)

        fin_autre = datetime.fromisoformat(
            autre_evenement["end"]["dateTime"].replace(
                "Z", "+00:00"
            )
        ).astimezone(TIMEZONE)

        # Vérifier le chevauchement des horaires
        if debut_visite < fin_autre and fin_visite > debut_autre:
            raise ValueError("Ce nouveau créneau est déjà occupé.")

    # Modifier uniquement les horaires du rendez-vous existant
    evenement["start"] = {
        "dateTime": debut_visite.isoformat(),
        "timeZone": "Africa/Dakar"
    }

    evenement["end"] = {
        "dateTime": fin_visite.isoformat(),
        "timeZone": "Africa/Dakar"
    }

    resultat = service.events().update(
        calendarId=calendar_id,
        eventId=event_id,
        body=evenement
    ).execute()

    return {
        "id": resultat["id"],
        "titre": resultat["summary"],
        "debut": debut_visite.isoformat(),
        "fin": fin_visite.isoformat(),
        "lien": resultat.get("htmlLink")
    }



def annuler_rendez_vous(
    numero_conseiller: int,
    event_id: str
):
    """Annule un rendez-vous existant dans Google Calendar."""

    # 1. Vérifier l'identifiant du rendez-vous
    if not event_id:
        raise ValueError(
            "L'identifiant du rendez-vous est obligatoire."
        )

    # 2. Récupérer l'agenda du conseiller
    calendar_id = obtenir_id_agenda_conseiller(numero_conseiller)

    service = obtenir_service_calendar()

    # 3. Vérifier que le rendez-vous existe
    evenement = service.events().get(
        calendarId=calendar_id,
        eventId=event_id
    ).execute()

    # 4. Vérifier qu'il n'est pas déjà annulé
    if evenement.get("status") == "cancelled":
        raise ValueError("Ce rendez-vous a déjà été annulé.")

    # 5. Supprimer le rendez-vous de Google Calendar
    service.events().delete(
        calendarId=calendar_id,
        eventId=event_id
    ).execute()

    # 6. Retourner une confirmation
    return {
        "id": event_id,
        "titre": evenement["summary"],
        "statut": "annulé"
    }


def rechercher_rendez_vous(
    numero_conseiller: int,
    date_debut: str,
    date_fin: str,
    nom_client: str | None = None
):
    """
    Recherche les rendez-vous d'un conseiller sur une période.

    Le nom du client est facultatif.
    """

    # 1. Récupérer l'agenda du conseiller
    calendar_id = obtenir_id_agenda_conseiller(numero_conseiller)

    # 2. Convertir les dates reçues
    debut_periode = datetime.fromisoformat(date_debut)
    fin_periode = datetime.fromisoformat(date_fin)

    # 3. Vérifier les fuseaux horaires
    if debut_periode.tzinfo is None or fin_periode.tzinfo is None:
        raise ValueError("Les dates doivent contenir un fuseau horaire.")

    debut_periode = debut_periode.astimezone(TIMEZONE)
    fin_periode = fin_periode.astimezone(TIMEZONE)

    if fin_periode <= debut_periode:
        raise ValueError("La date de fin doit être après la date de début.")

    # 4. Se connecter à Google Calendar
    service = obtenir_service_calendar()

    # 5. Récupérer les événements de la période
    resultat = service.events().list(
        calendarId=calendar_id,
        timeMin=debut_periode.isoformat(),
        timeMax=fin_periode.isoformat(),
        singleEvents=True,
        orderBy="startTime",
        maxResults=2500
    ).execute()

    evenements = resultat.get("items", [])

    rendez_vous = []

    # 6. Parcourir les événements trouvés
    for evenement in evenements:

        # Ignorer les rendez-vous annulés
        if evenement.get("status") == "cancelled":
            continue

        titre = evenement.get("summary", "")

        # 7. Filtrer selon le nom du client, si fourni
        if nom_client and nom_client.casefold() not in titre.casefold():
            continue

        debut = evenement.get("start", {})
        fin = evenement.get("end", {})

        rendez_vous.append({
            "id": evenement["id"],
            "titre": titre,
            "debut": debut.get("dateTime", debut.get("date")),
            "fin": fin.get("dateTime", fin.get("date")),
            "adresse": evenement.get("location", ""),
            "lien": evenement.get("htmlLink"),
            "conseiller": numero_conseiller
        })

    return rendez_vous