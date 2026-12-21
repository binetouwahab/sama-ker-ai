
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import os

from database.database import obtenir_messages_suivis
from dotenv import load_dotenv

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


def obtenir_email_conseiller(numero_conseiller):
    """Récupérer l'adresse email d'un conseiller depuis le fichier .env."""

    load_dotenv()

    if numero_conseiller not in (1, 2, 3):
        raise ValueError("Le numéro du conseiller doit être 1, 2 ou 3.")

    nom_variable = f"EMAIL_CONSEILLER_{numero_conseiller}"
    adresse_email = os.getenv(nom_variable)

    if not adresse_email:
        raise ValueError(
            f"L'adresse email du conseiller {numero_conseiller} "
            "n'est pas configurée dans le fichier .env."
        )

    if "@" not in adresse_email:
        raise ValueError("L'adresse email du conseiller est invalide.")

    return adresse_email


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
    """Récupérer les emails à traiter, les nouvelles réponses et les emails en erreur."""

    id_libelle = obtenir_ou_creer_libelle(
        service,
        "à traiter"
    )

    # 1. Récupérer les emails portant le libellé « à traiter ».
    resultats = service.users().messages().list(
        userId="me",
        labelIds=[id_libelle],
        maxResults=20
    ).execute()

    messages_libelles = resultats.get("messages", [])

    # 2. Récupérer les conversations déjà connues de notre application.
    messages_suivis = obtenir_messages_suivis()

    # Associer chaque identifiant de message à son statut.
    statuts_suivis = {
        message["id_message"]: message.get("statut")
        for message in messages_suivis
    }

    ids_suivis = set(statuts_suivis.keys())

    threads_suivis = {
        message["thread_id"]
        for message in messages_suivis
    }

    demandes = []
    ids_ajoutes = set()

    def construire_demande(details):
        """Transformer un message Gmail en demande exploitable."""

        entetes = details["payload"].get("headers", [])

        informations = {
            entete["name"].lower(): entete["value"]
            for entete in entetes
        }

        return {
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
        }

    # 3. Traiter les emails portant le libellé.
    for message in messages_libelles:
        details = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="full"
        ).execute()

        id_message = details["id"]

        # Ignorer les messages déjà traités ou en cours.
        # En revanche, autoriser la récupération des messages en erreur.
        if (
            id_message in ids_suivis
            and statuts_suivis.get(id_message) != "erreur"
        ):
            continue

        if id_message in ids_ajoutes:
            continue

        demandes.append(construire_demande(details))
        ids_ajoutes.add(id_message)

    # 4. Rechercher les nouvelles réponses et les messages en erreur
    # dans les conversations suivies.
    for thread_id in threads_suivis:

        conversation = service.users().threads().get(
            userId="me",
            id=thread_id,
            format="full"
        ).execute()

        messages_conversation = conversation.get("messages", [])

        for details in messages_conversation:
            id_message = details["id"]

            # Ignorer les messages déjà traités ou en cours.
            # Autoriser ceux dont le statut est "erreur".
            if (
                id_message in ids_suivis
                and statuts_suivis.get(id_message) != "erreur"
            ):
                continue

            # Ne pas récupérer les messages envoyés par notre agence.
            libelles_message = details.get("labelIds", [])

            if "SENT" in libelles_message:
                continue

            if "DRAFT" in libelles_message or "TRASH" in libelles_message:
                continue

            # Éviter les doublons entre les deux recherches.
            if id_message in ids_ajoutes:
                continue

            demandes.append(construire_demande(details))
            ids_ajoutes.add(id_message)

    return demandes


def obtenir_historique_conversation(service, thread_id, id_message_actuel=None):
    """
    Récupérer les anciens messages d'une conversation Gmail.

    Le message actuel est exclu pour éviter de le répéter :
    son contenu est déjà présent dans demande["contenu"].
    """

    conversation = service.users().threads().get(
        userId="me",
        id=thread_id,
        format="full"
    ).execute()

    messages = conversation.get("messages", [])

    # Trier les messages du plus ancien au plus récent.
    messages = sorted(
        messages,
        key=lambda message: int(message.get("internalDate", 0))
    )

    historique = []

    for message in messages:

        # Ne pas inclure le message que nous sommes en train de traiter.
        if message["id"] == id_message_actuel:
            continue

        entetes = message.get("payload", {}).get("headers", [])

        informations = {
            entete["name"].lower(): entete["value"]
            for entete in entetes
        }

        expediteur = informations.get("from", "Expéditeur inconnu")
        date = informations.get("date", "")

        contenu = extraire_corps_message(
            message.get("payload", {})
        )

        if contenu.strip():
            historique.append(
                f"Expéditeur : {expediteur}\n"
                f"Date : {date}\n"
                f"Message :\n{contenu}"
            )

    return "\n\n".join(historique)


def lister_emails_spam_a_verifier(service):
    """Lister les emails classés comme spam pour vérification humaine."""

    resultats = service.users().messages().list(
        userId="me",
        q="in:spam",
        maxResults=20,
        includeSpamTrash=True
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
            ),
            "statut": "spam_a_verifier"
        })

    return demandes





def creer_brouillon_reponse(service, demande, texte_reponse):
    """Créer un brouillon et placer la demande en attente de validation."""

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

    changer_libelle_message(
        service,
        demande["id"],
        "à traiter",
        "en attente de validation"
    )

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




def envoyer_brouillon_valide(
    service,
    id_brouillon,
    validation_humaine=False
):
    """Envoyer un brouillon uniquement après validation humaine."""

    if validation_humaine is not True:
        raise PermissionError(
            "Envoi refusé : une validation humaine est obligatoire."
        )

    # Récupérer les informations du brouillon
    brouillon = service.users().drafts().get(
        userId="me",
        id=id_brouillon
    ).execute()

    thread_id = brouillon["message"]["threadId"]

    # Envoyer le brouillon
    message_envoye = service.users().drafts().send(
        userId="me",
        body={
            "id": id_brouillon
        }
    ).execute()

    # Remplacer le libellé d'attente par le libellé répondu
    id_attente = obtenir_ou_creer_libelle(
        service,
        "en attente de validation"
    )

    id_repondu = obtenir_ou_creer_libelle(
        service,
        "répondu"
    )

    service.users().threads().modify(
        userId="me",
        id=thread_id,
        body={
            "removeLabelIds": [id_attente],
            "addLabelIds": [id_repondu]
        }
    ).execute()

    return message_envoye


def creer_brouillon_transfert(service, demande, numero_conseiller):
    """Créer un brouillon de transfert vers un conseiller."""

    adresse_conseiller = obtenir_email_conseiller(
        numero_conseiller
    )

    sujet = demande.get("sujet", "Demande d'un client")

    if not sujet.lower().startswith(("tr:", "fwd:")):
        sujet = f"Tr : {sujet}"

    contenu_transfert = f"""
Bonjour,

Je vous transfère cette demande pour prise en charge.

Voici les informations du client :

Expéditeur : {demande.get("expediteur", "")}
Date : {demande.get("date", "")}
Sujet : {demande.get("sujet", "")}

Message original :
----------------------------------------

{demande.get("contenu", "")}

----------------------------------------

Merci de prendre en charge cette demande.

Cordialement,
L'équipe de l'agence
"""

    message = MIMEText(
        contenu_transfert,
        "plain",
        "utf-8"
    )

    message["To"] = adresse_conseiller
    message["Subject"] = sujet

    message_brut = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode("utf-8")

    brouillon = service.users().drafts().create(
        userId="me",
        body={
            "message": {
                "raw": message_brut
            }
        }
    ).execute()

    changer_libelle_message(
        service,
        demande["id"],
        "à traiter",
        "en attente de validation"
    )

    return {
        "id_brouillon": brouillon["id"],
        "id_message_original": demande["id"],
        "numero_conseiller": numero_conseiller,
        "destinataire": adresse_conseiller,
        "statut": "en attente de validation"
    }


def envoyer_transfert_valide(
    service,
    transfert,
    validation_humaine=False
):
    """Envoyer un transfert uniquement après validation humaine."""

    if validation_humaine is not True:
        raise PermissionError(
            "Transfert refusé : une validation humaine est obligatoire."
        )

    brouillon = service.users().drafts().get(
        userId="me",
        id=transfert["id_brouillon"]
    ).execute()

    # Vérifier que le destinataire du brouillon est bien le conseiller prévu.
    entetes = brouillon["message"]["payload"].get("headers", [])

    destinataire = next(
        (
            entete["value"]
            for entete in entetes
            if entete["name"].lower() == "to"
        ),
        ""
    )

    if destinataire.lower() != transfert["destinataire"].lower():
        raise PermissionError(
            "Transfert refusé : le destinataire du brouillon a changé."
        )

    message_envoye = service.users().drafts().send(
        userId="me",
        body={
            "id": transfert["id_brouillon"]
        }
    ).execute()

    changer_libelle_message(
        service,
        transfert["id_message_original"],
        "en attente de validation",
        "transmis à un conseiller"
    )

    return message_envoye

def mettre_a_jour_brouillon(service, id_brouillon, nouveau_texte):
    """
    Remplacer le texte d'un brouillon en conservant son destinataire,
    son sujet et son fil de discussion.

    Permet au conseiller de corriger la réponse avant de l'approuver.
    """

    brouillon = service.users().drafts().get(
        userId="me",
        id=id_brouillon,
        format="full"
    ).execute()

    ancien_message = brouillon["message"]

    entetes = {
        entete["name"].lower(): entete["value"]
        for entete in ancien_message.get("payload", {}).get("headers", [])
    }

    message = MIMEText(nouveau_texte, "plain", "utf-8")

    for nom_entete in ("To", "Subject", "In-Reply-To", "References"):
        valeur = entetes.get(nom_entete.lower())
        if valeur:
            message[nom_entete] = valeur

    corps = {
        "raw": base64.urlsafe_b64encode(
            message.as_bytes()
        ).decode("utf-8")
    }

    if ancien_message.get("threadId"):
        corps["threadId"] = ancien_message["threadId"]

    return service.users().drafts().update(
        userId="me",
        id=id_brouillon,
        body={"id": id_brouillon, "message": corps}
    ).execute()


def supprimer_brouillon(service, id_brouillon):
    """Supprimer un brouillon refusé pour qu'il ne puisse pas partir."""

    service.users().drafts().delete(
        userId="me",
        id=id_brouillon
    ).execute()
