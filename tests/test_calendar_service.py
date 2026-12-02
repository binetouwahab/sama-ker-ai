from datetime import date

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