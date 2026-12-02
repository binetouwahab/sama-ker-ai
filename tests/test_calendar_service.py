from datetime import date
from unittest.mock import MagicMock

import agent.calendar_service as calendrier
from agent.calendar_service import lister_creneaux_libres


def test_rechercher_creneaux_calendrier():
    creneaux = lister_creneaux_libres(
        date_debut=date(2026, 12, 3),
        date_fin=date(2026, 12, 3),
        numero_conseiller=1
    )

    assert isinstance(creneaux, list)

    for creneau in creneaux:
        assert creneau["conseiller"] == 1
        assert creneau["debut"]
        assert creneau["fin"]

    print(creneaux)



def test_creer_rendez_vous_sans_appel_google_reel(monkeypatch):
    """Vérifie la création d'un rendez-vous avec Google simulé."""

    # Simuler l'identifiant de l'agenda d'Amina
    monkeypatch.setattr(
        calendrier,
        "obtenir_id_agenda_conseiller",
        lambda numero: "agenda-test"
    )

    # Simuler Google Calendar
    service = MagicMock()

    # Google indique que le créneau est libre
    service.freebusy.return_value.query.return_value.execute.return_value = {
        "calendars": {
            "agenda-test": {
                "busy": []
            }
        }
    }

    # Simuler la réponse de Google après création
    service.events.return_value.insert.return_value.execute.return_value = {
        "id": "evenement-test-123",
        "htmlLink": "https://calendar.google.com/event-test",
        "summary": "Visite immobilière - Client Test"
    }

    monkeypatch.setattr(
        calendrier,
        "obtenir_service_calendar",
        lambda: service
    )

    resultat = calendrier.creer_rendez_vous(
        numero_conseiller=1,
        debut="2026-12-03T16:00:00+00:00",
        nom_client="Client Test",
        adresse_bien="Rue des Almadies, Dakar"
    )

    assert resultat["id"] == "evenement-test-123"
    assert resultat["titre"] == "Visite immobilière - Client Test"
    assert resultat["debut"] == "2026-12-03T16:00:00+00:00"
    assert resultat["fin"] == "2026-12-03T16:45:00+00:00"

    # Vérifier que la création a bien été demandée
    service.events().insert.assert_called_once()



import pytest


def test_refuser_rendez_vous_sur_creneau_occupe(monkeypatch):
    monkeypatch.setattr(
        calendrier,
        "obtenir_id_agenda_conseiller",
        lambda numero: "agenda-test"
    )

    service = MagicMock()

    service.freebusy.return_value.query.return_value.execute.return_value = {
        "calendars": {
            "agenda-test": {
                "busy": [
                    {
                        "start": "2026-12-03T16:00:00Z",
                        "end": "2026-12-03T16:45:00Z"
                    }
                ]
            }
        }
    }

    monkeypatch.setattr(
        calendrier,
        "obtenir_service_calendar",
        lambda: service
    )

    with pytest.raises(ValueError):
        calendrier.creer_rendez_vous(
            numero_conseiller=1,
            debut="2026-12-03T16:00:00+00:00",
            nom_client="Client Test",
            adresse_bien="Rue des Almadies, Dakar"
        )

    service.events.return_value.insert.assert_not_called()
