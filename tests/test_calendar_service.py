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


def test_modifier_rendez_vous_avec_succes(monkeypatch):
    """Vérifie le déplacement d'un rendez-vous existant."""

    monkeypatch.setattr(
        calendrier,
        "obtenir_id_agenda_conseiller",
        lambda numero: "agenda-test"
    )

    service = MagicMock()

    # Simuler le rendez-vous qui existe déjà
    service.events.return_value.get.return_value.execute.return_value = {
        "id": "evenement-123",
        "summary": "Visite immobilière - Client Test",
        "status": "confirmed",
        "start": {"dateTime": "2026-12-03T16:00:00+00:00"},
        "end": {"dateTime": "2026-12-03T16:45:00+00:00"}
    }

    # Google retrouve le rendez-vous à déplacer
    service.events.return_value.list.return_value.execute.return_value = {
        "items": [
            {"id": "evenement-123"}
        ]
    }

    # Simuler la réponse de Google après modification
    service.events.return_value.update.return_value.execute.return_value = {
        "id": "evenement-123",
        "summary": "Visite immobilière - Client Test",
        "htmlLink": "https://calendar.google.com/event-test"
    }

    monkeypatch.setattr(
        calendrier,
        "obtenir_service_calendar",
        lambda: service
    )

    resultat = calendrier.modifier_rendez_vous(
        numero_conseiller=1,
        event_id="evenement-123",
        nouveau_debut="2026-12-03T17:00:00+00:00"
    )

    assert resultat["id"] == "evenement-123"
    assert resultat["debut"] == "2026-12-03T17:00:00+00:00"
    assert resultat["fin"] == "2026-12-03T17:45:00+00:00"

    service.events.return_value.update.assert_called_once()


def test_refuser_modification_si_creneau_occupe(monkeypatch):
    """Vérifie qu'un rendez-vous ne peut pas être déplacé sur un créneau occupé."""

    monkeypatch.setattr(
        calendrier,
        "obtenir_id_agenda_conseiller",
        lambda numero: "agenda-test"
    )

    service = MagicMock()

    # Le rendez-vous que nous voulons déplacer
    service.events.return_value.get.return_value.execute.return_value = {
        "id": "evenement-123",
        "summary": "Visite immobilière - Client Test",
        "status": "confirmed",
        "start": {"dateTime": "2026-12-03T16:00:00+00:00"},
        "end": {"dateTime": "2026-12-03T16:45:00+00:00"}
    }

    # Un autre rendez-vous occupe le nouvel horaire
    service.events.return_value.list.return_value.execute.return_value = {
        "items": [
            {"id": "evenement-123"},
            {
                "id": "autre-evenement",
                "start": {
                    "dateTime": "2026-12-03T17:00:00+00:00"
                },
                "end": {
                    "dateTime": "2026-12-03T17:45:00+00:00"
                }
            }
        ]
    }

    monkeypatch.setattr(
        calendrier,
        "obtenir_service_calendar",
        lambda: service
    )

    with pytest.raises(ValueError):
        calendrier.modifier_rendez_vous(
            numero_conseiller=1,
            event_id="evenement-123",
            nouveau_debut="2026-12-03T17:00:00+00:00"
        )

    service.events.return_value.update.assert_not_called()



def test_annuler_rendez_vous_avec_succes(monkeypatch):
    monkeypatch.setattr(
        calendrier,
        "obtenir_id_agenda_conseiller",
        lambda numero: "agenda-test"
    )

    service = MagicMock()

    service.events.return_value.get.return_value.execute.return_value = {
        "id": "evenement-123",
        "summary": "Visite immobilière - Client Test",
        "status": "confirmed"
    }

    monkeypatch.setattr(
        calendrier,
        "obtenir_service_calendar",
        lambda: service
    )

    resultat = calendrier.annuler_rendez_vous(
        numero_conseiller=1,
        event_id="evenement-123"
    )

    assert resultat["id"] == "evenement-123"
    assert resultat["titre"] == "Visite immobilière - Client Test"
    assert resultat["statut"] == "annulé"

    service.events.return_value.delete.assert_called_once()


def test_refuser_annulation_deja_effectuee(monkeypatch):
    monkeypatch.setattr(
        calendrier,
        "obtenir_id_agenda_conseiller",
        lambda numero: "agenda-test"
    )

    service = MagicMock()

    service.events.return_value.get.return_value.execute.return_value = {
        "id": "evenement-123",
        "summary": "Visite immobilière - Client Test",
        "status": "cancelled"
    }

    monkeypatch.setattr(
        calendrier,
        "obtenir_service_calendar",
        lambda: service
    )

    with pytest.raises(ValueError):
        calendrier.annuler_rendez_vous(
            numero_conseiller=1,
            event_id="evenement-123"
        )

    service.events.return_value.delete.assert_not_called()



def test_rechercher_rendez_vous_avec_succes(monkeypatch):
    evenement = {
        "id": "event-123",
        "summary": "Visite immobilière - Mamadou",
        "start": {
            "dateTime": "2026-12-03T10:00:00+00:00"
        },
        "end": {
            "dateTime": "2026-12-03T10:45:00+00:00"
        },
        "location": "Mermoz",
        "htmlLink": "https://calendar.google.com/event-123",
        "status": "confirmed"
    }

    service_mock = MagicMock()

    service_mock.events.return_value.list.return_value.execute.return_value = {
        "items": [evenement]
    }

    monkeypatch.setattr(
        calendrier,
        "obtenir_id_agenda_conseiller",
        lambda numero: "agenda-test"
    )

    monkeypatch.setattr(
        calendrier,
        "obtenir_service_calendar",
        lambda: service_mock
    )

    resultat = calendrier.rechercher_rendez_vous(
        1,
        "2026-12-03T00:00:00+00:00",
        "2026-12-04T00:00:00+00:00"
    )

    assert len(resultat) == 1
    assert resultat[0]["id"] == "event-123"
    assert resultat[0]["titre"] == "Visite immobilière - Mamadou"
    assert resultat[0]["adresse"] == "Mermoz"


def test_rechercher_rendez_vous_filtrer_par_nom(monkeypatch):
    evenements = [
        {
            "id": "event-123",
            "summary": "Visite immobilière - Mamadou",
            "start": {"dateTime": "2026-12-03T10:00:00+00:00"},
            "end": {"dateTime": "2026-12-03T10:45:00+00:00"},
            "status": "confirmed"
        },
        {
            "id": "event-456",
            "summary": "Visite immobilière - Awa",
            "start": {"dateTime": "2026-12-03T11:00:00+00:00"},
            "end": {"dateTime": "2026-12-03T11:45:00+00:00"},
            "status": "confirmed"
        }
    ]

    service_mock = MagicMock()

    service_mock.events.return_value.list.return_value.execute.return_value = {
        "items": evenements
    }

    monkeypatch.setattr(
        calendrier,
        "obtenir_id_agenda_conseiller",
        lambda numero: "agenda-test"
    )

    monkeypatch.setattr(
        calendrier,
        "obtenir_service_calendar",
        lambda: service_mock
    )

    resultat = calendrier.rechercher_rendez_vous(
        1,
        "2026-12-03T00:00:00+00:00",
        "2026-12-04T00:00:00+00:00",
        nom_client="Mamadou"
    )

    assert len(resultat) == 1
    assert resultat[0]["id"] == "event-123"


def test_rechercher_rendez_vous_ignore_annules(monkeypatch):
    evenements = [
        {
            "id": "event-123",
            "summary": "Visite immobilière - Mamadou",
            "start": {"dateTime": "2026-12-03T10:00:00+00:00"},
            "end": {"dateTime": "2026-12-03T10:45:00+00:00"},
            "status": "cancelled"
        }
    ]

    service_mock = MagicMock()

    service_mock.events.return_value.list.return_value.execute.return_value = {
        "items": evenements
    }

    monkeypatch.setattr(
        calendrier,
        "obtenir_id_agenda_conseiller",
        lambda numero: "agenda-test"
    )

    monkeypatch.setattr(
        calendrier,
        "obtenir_service_calendar",
        lambda: service_mock
    )

    resultat = calendrier.rechercher_rendez_vous(
        1,
        "2026-12-03T00:00:00+00:00",
        "2026-12-04T00:00:00+00:00"
    )

    assert resultat == []

def _agenda_libre(monkeypatch):
    """Google Calendar simulé, sans aucune période occupée."""

    monkeypatch.setattr(calendrier, "obtenir_id_agenda_conseiller", lambda numero: "agenda-test")
    service = MagicMock()
    service.freebusy.return_value.query.return_value.execute.return_value = {
        "calendars": {"agenda-test": {"busy": []}}
    }
    service.events.return_value.insert.return_value.execute.return_value = {
        "id": "evenement-samedi", "htmlLink": "", "summary": "Visite immobilière - Client Test"
    }
    monkeypatch.setattr(calendrier, "obtenir_service_calendar", lambda: service)
    return service


def test_creneaux_du_samedi_se_terminent_a_13_h(monkeypatch):
    """Le samedi, l'agence fait visiter de 9 h à 13 h seulement."""

    _agenda_libre(monkeypatch)

    # Vendredi 25 et samedi 26 décembre 2026
    creneaux = lister_creneaux_libres(date(2026, 12, 25), date(2026, 12, 26), 1)
    samedi = [c for c in creneaux if c["debut"].startswith("2026-12-26")]
    vendredi = [c for c in creneaux if c["debut"].startswith("2026-12-25")]

    assert samedi
    assert max(c["fin"] for c in samedi) == "2026-12-26T13:00:00+00:00"
    assert max(c["fin"] for c in vendredi) == "2026-12-25T18:00:00+00:00"


def test_refuser_une_visite_le_samedi_apres_13_h(monkeypatch):
    service = _agenda_libre(monkeypatch)

    with pytest.raises(ValueError, match="13 h"):
        calendrier.creer_rendez_vous(1, "2026-12-26T12:30:00+00:00", "Client Test", "Rue SC 15")

    service.events.return_value.insert.assert_not_called()

    resultat = calendrier.creer_rendez_vous(1, "2026-12-26T12:15:00+00:00", "Client Test", "Rue SC 15")
    assert resultat["fin"] == "2026-12-26T13:00:00+00:00"
