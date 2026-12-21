"""
Tests du pipeline complet (exercice 5).

Gmail, Google Calendar et le modèle sont simulés : ces tests
vérifient l'enchaînement des étapes, l'état des conversations,
la file de validation et les sorties de route.
"""

import json
from datetime import date, datetime
from unittest.mock import MagicMock

import pytest

import agent.traitement_emails as traitement
import agent.validations as validations
from agent.calendar_service import TIMEZONE
from agent.creneaux import (
    choisir_creneaux,
    formater_creneau,
    valider_preference,
)
from database.database import (
    lister_traces,
    lister_validations,
    obtenir_conversation,
    obtenir_validation,
    reserver_creneau,
    statistiques_pipeline,
    verrouiller_validation,
    ajouter_validation,
)


BIEN_MERMOZ = {
    "id": 24,
    "type_bien": "Appartement",
    "quartier": "Mermoz",
    "adresse": "Cité Keur Gorgui",
    "loyer": 400000,
    "nombre_pieces": 3,
    "disponible": True,
}

CRITERES = {
    "type_bien": "appartement",
    "quartier": "Mermoz",
    "loyer_max": 400000,
    "nombre_pieces": 3,
}


def creneau(jour, heure, minute=0, conseiller=2):
    debut = datetime(2026, 12, jour, heure, minute, tzinfo=TIMEZONE)
    fin = debut.replace(minute=minute + 45) if minute < 15 else debut.replace(
        hour=heure + 1, minute=minute - 15
    )
    return {
        "conseiller": conseiller,
        "debut": debut.isoformat(),
        "fin": fin.isoformat(),
    }


CRENEAUX = [creneau(24, 16), creneau(24, 17), creneau(26, 16)]


DEMANDE = {
    "id": "msg-1",
    "thread_id": "fil-1",
    "expediteur": "Awa Diop <awa@exemple.com>",
    "sujet": "Recherche F3 Mermoz",
    "message_id": "<abc@mail>",
    "references": "",
    "contenu": "Bonjour, je cherche un F3 à Mermoz à moins de 400 000 F. "
               "Jeudi prochain en fin d'après-midi si possible.",
}


@pytest.fixture
def simulations(monkeypatch):
    """Remplacer tous les appels externes du pipeline."""

    brouillons = iter(f"draft-{i}" for i in range(1, 100))

    monkeypatch.setattr(
        traitement, "obtenir_historique_conversation",
        lambda service, thread_id, id_message_actuel=None: ""
    )
    monkeypatch.setattr(
        traitement, "classifier_demande_email",
        lambda contenu, historique_conversation="": "recherche_logement"
    )
    monkeypatch.setattr(
        traitement, "extraire_criteres_demande",
        lambda contenu, historique_conversation="": CRITERES
    )
    monkeypatch.setattr(
        traitement, "rechercher_logements_pour_demande",
        lambda criteres: [BIEN_MERMOZ]
    )
    monkeypatch.setattr(
        traitement, "extraire_preference_creneau",
        lambda contenu, historique_conversation="": {
            "date_debut": date(2026, 12, 24),
            "date_fin": date(2026, 12, 24),
            "moment": "fin_apres_midi",
        }
    )
    monkeypatch.setattr(
        traitement, "proposer_creneaux",
        lambda numero, preference: CRENEAUX
    )
    monkeypatch.setattr(
        traitement, "attribuer_prochain_conseiller", lambda: 2
    )

    def faux_generer(criteres, logements, creneaux=None):
        texte = "Bonjour,\n\nVoici un appartement à Mermoz.\n\n" \
                "Cordialement,\nL'équipe Sama Kër Immobilier"
        if creneaux is None:
            return texte
        return (
            traitement._retirer_signature(texte) + "\n\n"
            + traitement.rediger_bloc_creneaux(creneaux)
            + "\n\n" + traitement.SIGNATURE
        )

    monkeypatch.setattr(traitement, "generer_reponse_email", faux_generer)

    creer_brouillon = MagicMock(
        side_effect=lambda service, demande, texte: {"id": next(brouillons)}
    )
    monkeypatch.setattr(traitement, "creer_brouillon_reponse", creer_brouillon)
    monkeypatch.setattr(traitement, "supprimer_brouillon", MagicMock())
    monkeypatch.setattr(
        traitement, "creneau_toujours_libre",
        lambda numero, debut: True
    )

    envoyer = MagicMock(return_value={"id": "envoye-1"})
    monkeypatch.setattr(validations, "envoyer_brouillon_valide", envoyer)
    monkeypatch.setattr(validations, "supprimer_brouillon", MagicMock())
    monkeypatch.setattr(validations, "mettre_a_jour_brouillon", MagicMock())

    creer_rdv = MagicMock(return_value={
        "id": "event-1",
        "lien": "https://calendar.google.com/event-1",
        "titre": "Visite immobilière - Awa Diop",
        "debut": CRENEAUX[1]["debut"],
        "fin": CRENEAUX[1]["fin"],
    })
    monkeypatch.setattr(validations, "creer_rendez_vous", creer_rdv)

    return {
        "creer_brouillon": creer_brouillon,
        "envoyer": envoyer,
        "creer_rdv": creer_rdv,
    }


def confirmer(monkeypatch, numero=2, id_bien=None):
    monkeypatch.setattr(
        traitement, "analyser_reponse_creneaux",
        lambda contenu, conversation: {
            "intention": "confirmation",
            "numero_creneau": numero,
            "id_bien": id_bien,
        }
    )


REPONSE_CLIENT = {
    **DEMANDE,
    "id": "msg-2",
    "contenu": "Parfait, je prends le créneau 2.",
}


# ---------------------------------------------------------------------------
# Créneaux
# ---------------------------------------------------------------------------

def test_formater_creneau_en_francais():
    assert formater_creneau(CRENEAUX[0]["debut"], CRENEAUX[0]["fin"]) == (
        "jeudi 24 décembre 2026 de 16 h 00 à 16 h 45"
    )


def test_choisir_trois_creneaux_sans_chevauchement_en_fin_d_apres_midi():
    libres = [creneau(24, h, m) for h in range(9, 18) for m in (0, 15, 30)
              if h * 60 + m + 45 <= 18 * 60]

    choisis = choisir_creneaux(
        libres,
        moment="fin_apres_midi",
        apres=datetime(2026, 12, 21, tzinfo=TIMEZONE)
    )

    assert len(choisis) == 3

    debuts = [datetime.fromisoformat(c["debut"]) for c in choisis]
    fins = [datetime.fromisoformat(c["fin"]) for c in choisis]

    assert all(d.hour * 60 + d.minute >= 15 * 60 + 30 for d in debuts)
    assert all(fins[i] <= debuts[i + 1] for i in range(2))


def test_choisir_creneaux_ignore_le_passe():
    libres = [creneau(22, 10), creneau(24, 10)]

    choisis = choisir_creneaux(
        libres, apres=datetime(2026, 12, 23, tzinfo=TIMEZONE)
    )

    assert choisis == [libres[1]]


def test_preference_invalide_remplacee_par_la_semaine_suivante():
    preference = valider_preference(
        json.dumps({"date_debut": "2020-01-01", "date_fin": None,
                    "moment": "nuit"}),
        date(2026, 12, 21)
    )

    assert preference == {
        "date_debut": date(2026, 12, 22),
        "date_fin": date(2026, 12, 28),
        "moment": None,
    }


# ---------------------------------------------------------------------------
# Premier email : proposition de logements et de créneaux
# ---------------------------------------------------------------------------

def test_premier_email_propose_biens_et_creneaux(simulations):
    resultat = traitement.traiter_demande_email(MagicMock(), DEMANDE)

    assert resultat["categorie"] == "recherche_logement"
    assert resultat["creneaux"] == CRENEAUX

    texte = resultat["texte_reponse"]
    assert "jeudi 24 décembre 2026 de 16 h 00 à 16 h 45" in texte
    assert "Mamadou" in texte
    assert texte.rstrip().endswith("L'équipe Sama Kër Immobilier")

    # Rien n'est envoyé : une action attend le conseiller.
    simulations["envoyer"].assert_not_called()

    en_attente = lister_validations("en_attente")
    assert len(en_attente) == 1
    assert en_attente[0]["type_action"] == "reponse_client"
    assert en_attente[0]["donnees"]["etat_apres_envoi"] == "proposition_envoyee"

    conversation = obtenir_conversation("fil-1")
    assert conversation["etat"] == "reponse_a_valider"
    assert conversation["biens"] == [BIEN_MERMOZ]
    assert conversation["creneaux"] == CRENEAUX
    assert conversation["nom_client"] == "Awa Diop"


def test_panne_agenda_ne_bloque_pas_la_reponse(simulations, monkeypatch):
    def panne(numero, preference):
        raise ConnectionError("Google Calendar indisponible")

    monkeypatch.setattr(traitement, "proposer_creneaux", panne)

    resultat = traitement.traiter_demande_email(MagicMock(), DEMANDE)

    assert resultat["creneaux"] == []
    assert "conseiller vous recontactera" in resultat["texte_reponse"]

    erreurs = [t for t in lister_traces("fil-1") if t["statut"] == "erreur"]
    assert erreurs[0]["etape"] == "recherche_creneaux"


# ---------------------------------------------------------------------------
# Scénario complet : deux validations humaines
# ---------------------------------------------------------------------------

def test_scenario_complet_de_l_email_a_la_visite(simulations, monkeypatch):
    service = MagicMock()

    # 1. Email du client -> proposition en attente.
    traitement.traiter_demande_email(service, DEMANDE)
    premiere = lister_validations("en_attente")[0]

    # 2. Première validation : la réponse part.
    resultat = validations.executer_validation(service, premiere["id"], True)
    assert resultat["statut"] == "approuvee"
    assert obtenir_conversation("fil-1")["etat"] == "proposition_envoyee"

    # 3. Le client confirme le créneau 2.
    confirmer(monkeypatch, numero=2)
    resultat = traitement.traiter_demande_email(service, REPONSE_CLIENT)

    assert resultat["categorie"] == "confirmation_visite"
    assert resultat["creneau"] == CRENEAUX[1]
    simulations["creer_rdv"].assert_not_called()

    seconde = lister_validations("en_attente")[0]
    assert seconde["type_action"] == "creation_visite"
    assert seconde["donnees"]["adresse_bien"] == (
        "Cité Keur Gorgui, Mermoz, Dakar"
    )

    # 4. Seconde validation : visite créée puis confirmation envoyée.
    resultat = validations.executer_validation(service, seconde["id"], True)

    assert resultat["statut"] == "approuvee"
    assert resultat["event_id"] == "event-1"

    simulations["creer_rdv"].assert_called_once_with(
        numero_conseiller=2,
        debut=CRENEAUX[1]["debut"],
        nom_client="Awa Diop",
        adresse_bien="Cité Keur Gorgui, Mermoz, Dakar",
    )
    assert simulations["envoyer"].call_count == 2

    conversation = obtenir_conversation("fil-1")
    assert conversation["etat"] == "visite_confirmee"
    assert conversation["visite"]["event_id"] == "event-1"

    stats = statistiques_pipeline()
    assert stats["visites_confirmees"] == 1
    assert stats["validations_en_attente"] == 0


def test_refus_supprime_le_brouillon_et_n_envoie_rien(simulations):
    traitement.traiter_demande_email(MagicMock(), DEMANDE)
    action = lister_validations("en_attente")[0]

    resultat = validations.executer_validation(MagicMock(), action["id"], False)

    assert resultat["statut"] == "refusee"
    simulations["envoyer"].assert_not_called()
    validations.supprimer_brouillon.assert_called_once()
    assert obtenir_conversation("fil-1")["etat"] == "refusee"


def test_une_action_ne_peut_pas_etre_executee_deux_fois(simulations):
    traitement.traiter_demande_email(MagicMock(), DEMANDE)
    action = lister_validations("en_attente")[0]

    validations.executer_validation(MagicMock(), action["id"], True)
    second = validations.executer_validation(MagicMock(), action["id"], True)

    assert second["statut"] == "deja_traitee"
    assert simulations["envoyer"].call_count == 1


def test_texte_corrige_par_le_conseiller(simulations):
    traitement.traiter_demande_email(MagicMock(), DEMANDE)
    action = lister_validations("en_attente")[0]

    validations.executer_validation(
        MagicMock(), action["id"], True, texte_modifie="Texte corrigé."
    )

    validations.mettre_a_jour_brouillon.assert_called_once()
    assert obtenir_validation(action["id"])["contenu"] == "Texte corrigé."


def test_panne_technique_laisse_l_action_en_attente(simulations):
    traitement.traiter_demande_email(MagicMock(), DEMANDE)
    action = lister_validations("en_attente")[0]

    simulations["envoyer"].side_effect = ConnectionError("Gmail hors ligne")

    resultat = validations.executer_validation(MagicMock(), action["id"], True)

    assert resultat["statut"] == "erreur"
    assert obtenir_validation(action["id"])["statut"] == "en_attente"


# ---------------------------------------------------------------------------
# Sorties de route
# ---------------------------------------------------------------------------

def preparer_confirmation(simulations, monkeypatch, thread_id="fil-1"):
    service = MagicMock()
    demande = {**DEMANDE, "thread_id": thread_id, "id": f"{thread_id}-a"}
    traitement.traiter_demande_email(service, demande)
    premiere = lister_validations("en_attente")[0]
    validations.executer_validation(service, premiere["id"], True)

    confirmer(monkeypatch, numero=2)
    reponse = {**REPONSE_CLIENT, "thread_id": thread_id, "id": f"{thread_id}-b"}
    traitement.traiter_demande_email(service, reponse)

    return lister_validations("en_attente")[0]


def test_creneau_pris_entre_la_proposition_et_la_confirmation(
    simulations, monkeypatch
):
    service = MagicMock()
    traitement.traiter_demande_email(service, DEMANDE)
    validations.executer_validation(
        service, lister_validations("en_attente")[0]["id"], True
    )

    confirmer(monkeypatch, numero=2)
    monkeypatch.setattr(
        traitement, "creneau_toujours_libre", lambda numero, debut: False
    )

    resultat = traitement.traiter_demande_email(service, REPONSE_CLIENT)

    assert resultat["message"].startswith("Créneau déjà pris")

    nouvelle = lister_validations("en_attente")[0]
    assert nouvelle["type_action"] == "reponse_client"
    assert "vient malheureusement d'être réservé" in nouvelle["contenu"]
    simulations["creer_rdv"].assert_not_called()


def test_deux_validations_sur_le_meme_creneau_ne_creent_aucun_doublon(
    simulations, monkeypatch
):
    service = MagicMock()

    action_a = preparer_confirmation(simulations, monkeypatch, "fil-A")
    action_b = preparer_confirmation(simulations, monkeypatch, "fil-B")

    assert action_a["donnees"]["debut"] == action_b["donnees"]["debut"]

    premier = validations.executer_validation(service, action_a["id"], True)
    second = validations.executer_validation(service, action_b["id"], True)

    assert premier["statut"] == "approuvee"
    assert second["statut"] == "creneau_indisponible"

    # Un seul événement dans l'agenda.
    simulations["creer_rdv"].assert_called_once()

    # Le second client reçoit de nouveaux créneaux (à valider).
    nouvelle = obtenir_validation(second["id_nouvelle_validation"])
    assert nouvelle["thread_id"] == "fil-B"
    assert nouvelle["statut"] == "en_attente"


def test_confirmation_sans_numero_de_creneau_demande_une_precision(
    simulations, monkeypatch
):
    service = MagicMock()
    traitement.traiter_demande_email(service, DEMANDE)
    validations.executer_validation(
        service, lister_validations("en_attente")[0]["id"], True
    )

    confirmer(monkeypatch, numero=None)

    resultat = traitement.traiter_demande_email(service, REPONSE_CLIENT)

    assert "Créneau non précisé" in resultat["message"]
    action = lister_validations("en_attente")[0]
    assert action["type_action"] == "reponse_client"
    assert "numéro du créneau" in action["contenu"]


def test_reponse_sans_confirmation_reprend_le_parcours_normal(
    simulations, monkeypatch
):
    service = MagicMock()
    traitement.traiter_demande_email(service, DEMANDE)
    validations.executer_validation(
        service, lister_validations("en_attente")[0]["id"], True
    )

    monkeypatch.setattr(
        traitement, "analyser_reponse_creneaux",
        lambda contenu, conversation: {
            "intention": "autre", "numero_creneau": None, "id_bien": None
        }
    )

    resultat = traitement.traiter_demande_email(
        service, {**REPONSE_CLIENT, "contenu": "Avez-vous plutôt à Ngor ?"}
    )

    assert resultat["categorie"] == "recherche_logement"


def test_nouveau_message_rend_l_ancienne_action_obsolete(simulations):
    service = MagicMock()

    traitement.traiter_demande_email(service, DEMANDE)
    ancienne = lister_validations("en_attente")[0]

    traitement.traiter_demande_email(service, {**DEMANDE, "id": "msg-3"})

    assert obtenir_validation(ancienne["id"])["statut"] == "refusee"
    assert len(lister_validations("en_attente")) == 1
    traitement.supprimer_brouillon.assert_called_once()


# ---------------------------------------------------------------------------
# Base de données
# ---------------------------------------------------------------------------

def test_verrou_de_creneau_unique():
    debut = CRENEAUX[0]["debut"]

    assert reserver_creneau(1, debut, "fil-1") is True
    assert reserver_creneau(1, debut, "fil-2") is False
    assert reserver_creneau(2, debut, "fil-2") is True


def test_verrouiller_validation_une_seule_fois():
    id_validation = ajouter_validation("reponse_client", "Test")

    assert verrouiller_validation(id_validation) is True
    assert verrouiller_validation(id_validation) is False


def test_traces_enregistrees_pour_chaque_etape(simulations):
    traitement.traiter_demande_email(MagicMock(), DEMANDE)

    etapes = [trace["etape"] for trace in reversed(lister_traces("fil-1"))]

    assert etapes[:2] == ["email_recu", "historique"]
    for etape in (
        "classification", "extraction_criteres", "recherche_catalogue",
        "preference_creneau", "recherche_creneaux", "redaction_reponse",
        "creation_brouillon", "validation_demandee",
    ):
        assert etape in etapes
