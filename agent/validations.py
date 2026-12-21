"""
Exécution des décisions des conseillers.

C'est le seul endroit du pipeline qui envoie un email ou écrit dans
l'agenda, et il ne le fait que pour une action approuvée de la file
de validation. Une action ne peut être exécutée qu'une seule fois.
"""

from agent.calendar_service import creer_rendez_vous
from agent.creneaux import formater_creneau
from agent.gmail_service import (
    envoyer_brouillon_valide,
    envoyer_transfert_valide,
    mettre_a_jour_brouillon,
    supprimer_brouillon,
)
from agent.traitement_emails import proposer_nouveaux_creneaux
from database.database import (
    cloturer_validation,
    confirmer_reservation_creneau,
    enregistrer_conversation,
    enregistrer_trace,
    liberer_creneau,
    obtenir_conversation,
    obtenir_reservation,
    obtenir_validation,
    remettre_en_attente,
    reserver_creneau,
    verrouiller_validation,
)


class CreneauIndisponible(Exception):
    """Le créneau a été pris entre la proposition et la validation."""


def _tracer(validation, etape, statut="ok", details=None):
    try:
        enregistrer_trace(
            etape,
            statut=statut,
            details={"id_validation": validation["id"], **(details or {})},
            thread_id=validation.get("thread_id"),
            id_message=validation.get("id_message"),
        )
    except Exception:
        pass


def _creer_visite(validation):
    """Créer l'événement en garantissant l'absence de doublon."""

    donnees = validation["donnees"]
    numero = donnees["numero_conseiller"]
    debut = donnees["debut"]

    # Reprise après une panne : la visite de ce fil existe déjà.
    reservation = obtenir_reservation(numero, debut)

    if (
        reservation
        and reservation["thread_id"] == validation["thread_id"]
        and reservation["event_id"]
    ):
        return {"id": reservation["event_id"], "lien": None, "debut": debut}

    if not reservation and not reserver_creneau(
        numero, debut, validation["thread_id"]
    ):
        raise CreneauIndisponible("Ce créneau vient d'être réservé.")

    if reservation and reservation["thread_id"] != validation["thread_id"]:
        raise CreneauIndisponible("Ce créneau est déjà réservé.")

    try:
        rendez_vous = creer_rendez_vous(
            numero_conseiller=numero,
            debut=debut,
            nom_client=donnees["nom_client"],
            adresse_bien=donnees["adresse_bien"],
        )

    except ValueError as erreur:
        liberer_creneau(numero, debut)
        raise CreneauIndisponible(str(erreur)) from erreur

    except Exception:
        liberer_creneau(numero, debut)
        raise

    confirmer_reservation_creneau(numero, debut, rendez_vous["id"])
    return rendez_vous


def _gerer_creneau_pris(service, validation, erreur):
    """Supprimer la confirmation et proposer de nouveaux créneaux."""

    donnees = validation["donnees"]

    if validation.get("id_brouillon"):
        try:
            supprimer_brouillon(service, validation["id_brouillon"])
        except Exception:
            pass

    cloturer_validation(
        validation["id"],
        "erreur",
        f"Créneau indisponible : {erreur}"
    )

    _tracer(validation, "creation_visite", "erreur", {"erreur": str(erreur)})

    conversation = obtenir_conversation(validation["thread_id"])
    id_nouvelle = None

    if conversation and conversation.get("derniere_demande"):
        motif = (
            "Le créneau du "
            f"{formater_creneau(donnees['debut'], donnees.get('fin'))} "
            "vient malheureusement d'être réservé par un autre client."
        )
        id_nouvelle = proposer_nouveaux_creneaux(service, conversation, motif)

    return {
        "statut": "creneau_indisponible",
        "message": (
            "Le créneau n'est plus libre : aucune visite n'a été créée. "
            "De nouveaux créneaux ont été préparés pour le client."
            if id_nouvelle else
            "Le créneau n'est plus libre : aucune visite n'a été créée."
        ),
        "id_nouvelle_validation": id_nouvelle,
    }


def executer_validation(
    service,
    id_validation: int,
    approuve: bool,
    texte_modifie: str | None = None
) -> dict:
    """
    Appliquer la décision d'un conseiller sur une action en attente.

    - refus : le brouillon est supprimé, rien n'est envoyé ;
    - approbation : l'email est envoyé et, pour une visite,
      l'événement est d'abord créé dans l'agenda.
    """

    validation = obtenir_validation(id_validation)

    if validation is None:
        return {"statut": "introuvable", "message": "Action introuvable."}

    # Empêche deux conseillers de valider la même action.
    if not verrouiller_validation(id_validation):
        return {
            "statut": "deja_traitee",
            "message": "Cette action a déjà été traitée."
        }

    thread_id = validation["thread_id"]
    donnees = validation["donnees"] or {}

    try:
        if not approuve:
            if validation.get("id_brouillon"):
                try:
                    supprimer_brouillon(service, validation["id_brouillon"])
                except Exception:
                    pass

            cloturer_validation(
                id_validation, "refusee", "Refusée par le conseiller."
            )
            enregistrer_conversation(thread_id, etat="refusee")
            _tracer(validation, "decision_conseiller", details={
                "decision": "refus"
            })

            return {"statut": "refusee", "message": "Action refusée."}

        _tracer(validation, "decision_conseiller", details={
            "decision": "approbation",
            "texte_modifie": bool(
                texte_modifie
                and texte_modifie.strip() != (validation["contenu"] or "").strip()
            )
        })

        # Le conseiller a corrigé le texte avant de l'approuver.
        contenu_final = None

        if (
            texte_modifie
            and validation.get("id_brouillon")
            and texte_modifie.strip() != (validation["contenu"] or "").strip()
        ):
            mettre_a_jour_brouillon(
                service, validation["id_brouillon"], texte_modifie
            )
            contenu_final = texte_modifie

        type_action = validation["type_action"]

        if type_action == "reponse_client":
            envoye = envoyer_brouillon_valide(
                service, validation["id_brouillon"], validation_humaine=True
            )
            enregistrer_conversation(
                thread_id,
                etat=donnees.get("etat_apres_envoi", "repondu")
            )
            message = "Réponse envoyée au client."
            resultat = {"id_message_envoye": envoye.get("id")}

        elif type_action == "transfert_conseiller":
            envoye = envoyer_transfert_valide(
                service, donnees["transfert"], validation_humaine=True
            )
            enregistrer_conversation(thread_id, etat="transmise_conseiller")
            message = "Demande transmise au conseiller."
            resultat = {"id_message_envoye": envoye.get("id")}

        elif type_action == "creation_visite":
            try:
                rendez_vous = _creer_visite(validation)
            except CreneauIndisponible as erreur:
                return _gerer_creneau_pris(service, validation, erreur)

            _tracer(validation, "creation_visite", details={
                "event_id": rendez_vous["id"],
                "conseiller": donnees["numero_conseiller"],
                "adresse": donnees["adresse_bien"],
            })

            envoye = envoyer_brouillon_valide(
                service, validation["id_brouillon"], validation_humaine=True
            )

            enregistrer_conversation(
                thread_id,
                etat="visite_confirmee",
                visite={
                    "event_id": rendez_vous["id"],
                    "lien": rendez_vous.get("lien"),
                    "debut": donnees["debut"],
                    "fin": donnees.get("fin"),
                    "numero_conseiller": donnees["numero_conseiller"],
                    "adresse": donnees["adresse_bien"],
                    "bien": donnees.get("bien"),
                }
            )
            message = "Visite inscrite dans l'agenda et confirmation envoyée."
            resultat = {
                "event_id": rendez_vous["id"],
                "lien": rendez_vous.get("lien"),
                "id_message_envoye": envoye.get("id"),
            }

        else:
            raise ValueError(f"Type d'action inconnu : {type_action}")

        cloturer_validation(
            id_validation, "approuvee", message, contenu=contenu_final
        )
        _tracer(validation, "action_executee", details={
            "type": type_action, **resultat
        })

        return {"statut": "approuvee", "message": message, **resultat}

    except Exception as erreur:
        # Panne technique (réseau, Google…) : l'action reste disponible.
        remettre_en_attente(id_validation, f"Échec technique : {erreur}")
        _tracer(validation, "action_executee", "erreur", {
            "erreur": f"{type(erreur).__name__} : {erreur}"
        })

        return {
            "statut": "erreur",
            "message": f"L'action n'a pas pu être exécutée : {erreur}"
        }
