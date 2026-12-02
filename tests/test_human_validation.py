
from typing import TypedDict
from unittest.mock import MagicMock

import pytest
import agent.outils_calendar as outils_calendar

from langgraph.graph import START, END, StateGraph
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver


class EtatValidation(TypedDict):
    resultat: str | None


def reserver(etat: EtatValidation):
    resultat = outils_calendar.reserver_visite_avec_validation.invoke({
        "numero_conseiller": 1,
        "debut": "2026-12-03T10:00:00+00:00",
        "nom_client": "Client test",
        "adresse_bien": "Mermoz"
    })

    return {"resultat": resultat}

def modifier(etat: EtatValidation):
    resultat = outils_calendar.modifier_visite_avec_validation.invoke({
        "numero_conseiller": 1,
        "event_id": "evenement-123",
        "nouveau_debut": "2026-12-03T17:00:00+00:00"
    })

    return {"resultat": resultat}


def creer_graphe_modification_test():
    graphe = StateGraph(EtatValidation)

    graphe.add_node("modification", modifier)

    graphe.add_edge(START, "modification")
    graphe.add_edge("modification", END)

    memoire = InMemorySaver()

    return graphe.compile(checkpointer=memoire)

def creer_graphe_test():
    graphe = StateGraph(EtatValidation)
    graphe.add_node("reservation", reserver)
    graphe.add_edge(START, "reservation")
    graphe.add_edge("reservation", END)

    memoire = InMemorySaver()
    return graphe.compile(checkpointer=memoire)


@pytest.mark.parametrize("approbation", [True, False])
def test_reservation_avec_validation_humaine(monkeypatch, approbation):
    creer_rendez_vous_mock = MagicMock(
    return_value={
        "id": "rendez-vous-test",
        "titre": "Visite immobilière - Client test",
        "debut": "2026-12-03T10:00:00+00:00",
        "fin": "2026-12-03T10:45:00+00:00"
    }
)

    monkeypatch.setattr(
        outils_calendar,
        "creer_rendez_vous",
        creer_rendez_vous_mock
    )

    agent_test = creer_graphe_test()

    configuration = {
        "configurable": {
            "thread_id": f"reservation-test-{approbation}"
        }
    }

    # Première exécution : le graphe doit s'interrompre.
    agent_test.invoke(
        {"resultat": None},
        config=configuration
    )

    etat = agent_test.get_state(configuration)
    assert len(etat.interrupts) == 1

    # Deuxième exécution : on transmet la décision humaine.
    resultat = agent_test.invoke(
        Command(resume={"approuve": approbation}),
        config=configuration
    )

    if approbation:
        creer_rendez_vous_mock.assert_called_once()
        assert "Rendez-vous créé avec succès" in resultat["resultat"]
    else:
        creer_rendez_vous_mock.assert_not_called()
        assert "refusée" in resultat["resultat"].lower()


@pytest.mark.parametrize("approbation", [True, False])
def test_modification_avec_validation_humaine(
    monkeypatch,
    approbation
):
    modifier_rendez_vous_mock = MagicMock(
        return_value={
            "id": "evenement-123",
            "titre": "Visite immobilière - Client test",
            "debut": "2026-12-03T17:00:00+00:00",
            "fin": "2026-12-03T17:45:00+00:00"
        }
    )

    monkeypatch.setattr(
        outils_calendar,
        "modifier_rendez_vous",
        modifier_rendez_vous_mock
    )

    agent_test = creer_graphe_modification_test()

    configuration = {
        "configurable": {
            "thread_id": f"modification-test-{approbation}"
        }
    }

    # Première exécution : demander la validation humaine.
    agent_test.invoke(
        {"resultat": None},
        config=configuration
    )

    etat = agent_test.get_state(configuration)

    assert len(etat.interrupts) == 1

    # Deuxième exécution : transmettre la décision humaine.
    resultat = agent_test.invoke(
        Command(resume={"approuve": approbation}),
        config=configuration
    )

    if approbation:
        modifier_rendez_vous_mock.assert_called_once()

        assert "modifié avec succès" in resultat["resultat"]

    else:
        modifier_rendez_vous_mock.assert_not_called()

        assert "refusée" in resultat["resultat"].lower()
        assert "reste inchangé" in resultat["resultat"].lower()



def annuler(etat: EtatValidation):
    resultat = outils_calendar.annuler_visite_avec_validation.invoke({
        "numero_conseiller": 1,
        "event_id": "evenement-123"
    })
    return {"resultat": resultat}



def annuler(etat: EtatValidation):
    resultat = outils_calendar.annuler_visite_avec_validation.invoke({
        "numero_conseiller": 1,
        "event_id": "evenement-123"
    })
    return {"resultat": resultat}


def creer_graphe_annulation_test():
    graphe = StateGraph(EtatValidation)
    graphe.add_node("annulation", annuler)
    graphe.add_edge(START, "annulation")
    graphe.add_edge("annulation", END)

    memoire = InMemorySaver()
    return graphe.compile(checkpointer=memoire)


@pytest.mark.parametrize("approbation", [True, False])
def test_annulation_avec_validation_humaine(monkeypatch, approbation):
    annuler_rendez_vous_mock = MagicMock(return_value={
        "id": "evenement-123",
        "titre": "Visite immobilière - Client test",
        "statut": "annulé"
    })

    monkeypatch.setattr(
        outils_calendar,
        "annuler_rendez_vous",
        annuler_rendez_vous_mock
    )

    agent_test = creer_graphe_annulation_test()

    configuration = {
        "configurable": {
            "thread_id": f"annulation-test-{approbation}"
        }
    }

    agent_test.invoke(
        {"resultat": None},
        config=configuration
    )

    etat = agent_test.get_state(configuration)
    assert len(etat.interrupts) == 1

    resultat = agent_test.invoke(
        Command(resume={"approuve": approbation}),
        config=configuration
    )

    if approbation:
        annuler_rendez_vous_mock.assert_called_once()
        assert "Rendez-vous annulé avec succès" in resultat["resultat"]
    else:
        annuler_rendez_vous_mock.assert_not_called()
        assert "refusée" in resultat["resultat"].lower()
        assert "reste inchangé" in resultat["resultat"].lower()