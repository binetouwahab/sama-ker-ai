
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from email.mime.text import MIMEText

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



def obtenir_ou_creer_libelle(service, nom_libelle):
    """Récupérer un libellé Gmail ou le créer s'il n'existe pas."""

    libelles = service.users().labels().list(
        userId="me"
    ).execute().get("labels", [])

    for libelle in libelles:
        if libelle["name"] == nom_libelle:
            return libelle["id"]

    nouveau_libelle = service.users().labels().create(
        userId="me",
        body={
            "name": nom_libelle,
            "labelListVisibility": "labelShow",
            "messageListVisibility": "show"
        }
    ).execute()

    return nouveau_libelle["id"]


def extraire_corps_message(payload):
    """Extraire le texte d'un email."""

    if payload.get("mimeType") == "text/plain":
        donnees = payload.get("body", {}).get("data")

        if donnees:
            contenu = base64.urlsafe_b64decode(donnees)
            return contenu.decode("utf-8", errors="replace")

    for partie in payload.get("parts", []):
        contenu = extraire_corps_message(partie)

        if contenu:
            return contenu

    return ""


def lister_demandes_a_traiter(service):
    """Lire les emails portant le libellé 'à traiter'."""

    id_libelle = obtenir_ou_creer_libelle(
        service,
        "à traiter"
    )

    resultats = service.users().messages().list(
        userId="me",
        labelIds=[id_libelle],
        maxResults=20
    ).execute()

    messages = resultats.get("messages", [])
    demandes = []

    for message in messages:
        details = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="full"
        ).execute()

        entetes = details["payload"].get("headers", [])

        informations = {
            entete["name"].lower(): entete["value"]
            for entete in entetes
        }

        demandes.append({
            "id": details["id"],
            "thread_id": details["threadId"],
            "expediteur": informations.get("from", ""),
            "sujet": informations.get("subject", ""),
            "date": informations.get("date", ""),
            "message_id": informations.get("message-id", ""),
            "references": informations.get("references", ""),
            "contenu": extraire_corps_message(
                details["payload"]
            )
        })

    return demandes




def creer_brouillon_reponse(service, demande, texte_reponse):
    """Créer un brouillon de réponse dans le fil de discussion original."""

    message = MIMEText(texte_reponse, "plain", "utf-8")

    message["To"] = demande["expediteur"]

    sujet = demande["sujet"]
    if not sujet.lower().startswith("re:"):
        sujet = f"Re: {sujet}"

    message["Subject"] = sujet

    if demande.get("message_id"):
        message["In-Reply-To"] = demande["message_id"]

    if demande.get("references"):
        message["References"] = demande["references"]
    elif demande.get("message_id"):
        message["References"] = demande["message_id"]

    message_brut = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode("utf-8")

    brouillon = service.users().drafts().create(
        userId="me",
        body={
            "message": {
                "threadId": demande["thread_id"],
                "raw": message_brut
            }
        }
    ).execute()

    return brouillon




def changer_libelle_message(service, id_message, ancien_libelle, nouveau_libelle):
    """Remplacer le libellé d'un email par un autre."""

    id_ancien = obtenir_ou_creer_libelle(
        service,
        ancien_libelle
    )

    id_nouveau = obtenir_ou_creer_libelle(
        service,
        nouveau_libelle
    )

    service.users().messages().modify(
        userId="me",
        id=id_message,
        body={
            "removeLabelIds": [id_ancien],
            "addLabelIds": [id_nouveau]
        }
    ).execute()
