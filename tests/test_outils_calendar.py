from unittest.mock import MagicMock

import agent.outils_calendar as outils_calendar


def test_rechercher_rendez_vous_visite_avec_nom(monkeypatch):
    rechercher_mock = MagicMock(return_value=[
        {
            "id": "event-123",
            "titre": "Visite immobilière - Mamadou",
            "debut": "2026-12-03T10:00:00+00:00",
            "fin": "2026-12-03T10:45:00+00:00",
            "adresse": "Mermoz",
            "conseiller": 1
        }
    ])

    monkeypatch.setattr(
        outils_calendar,
        "rechercher_rendez_vous",
        rechercher_mock
    )

    resultat = outils_calendar.rechercher_rendez_vous_visite.invoke({
        "numero_conseiller": 1,
        "date_debut": "2026-12-03T00:00:00+00:00",
        "date_fin": "2026-12-04T00:00:00+00:00",
        "nom_client": "Mamadou"
    })

    rechercher_mock.assert_called_once_with(
        numero_conseiller=1,
        date_debut="2026-12-03T00:00:00+00:00",
        date_fin="2026-12-04T00:00:00+00:00",
        nom_client="Mamadou"
    )

    assert len(resultat) == 1
    assert resultat[0]["id"] == "event-123"


def test_rechercher_rendez_vous_visite_sans_nom(monkeypatch):
    rechercher_mock = MagicMock(return_value=[])

    monkeypatch.setattr(
        outils_calendar,
        "rechercher_rendez_vous",
        rechercher_mock
    )

    resultat = outils_calendar.rechercher_rendez_vous_visite.invoke({
        "numero_conseiller": 1,
        "date_debut": "2026-12-03T00:00:00+00:00",
        "date_fin": "2026-12-04T00:00:00+00:00"
    })

    rechercher_mock.assert_called_once_with(
        numero_conseiller=1,
        date_debut="2026-12-03T00:00:00+00:00",
        date_fin="2026-12-04T00:00:00+00:00",
        nom_client=None
    )

    assert resultat == []