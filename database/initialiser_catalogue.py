
from database.database import (
    creer_tables,
    obtenir_tous_les_biens,
    ajouter_bien
)


BIENS_INITIAUX = [
    ("Appartement", "Almadies", "Route des Almadies", 350000, 3),
    ("Maison", "Mermoz", "Rue MZ 12", 500000, 5),
    ("Appartement", "Sacré-Cœur", "Rue SC 15", 250000, 3),
    ("Maison", "Ngor", "Route de Ngor", 450000, 4),
    ("Appartement", "Liberté 6", "Rue 6.25", 200000, 2),

    ("Appartement", "Ouakam", "Cité Assemblée", 180000, 2),
    ("Maison", "Yoff", "Route de l'aéroport", 400000, 4),
    ("Appartement", "Plateau", "Avenue Léopold Sédar Senghor", 550000, 3),
    ("Maison", "Parcelles Assainies", "Unité 15", 220000, 4),
    ("Appartement", "Grand Yoff", "Rue GY 10", 175000, 2),

    ("Maison", "Rufisque", "Route de Bargny", 250000, 4),
    ("Appartement", "Fann", "Rue Fann Résidence", 450000, 3),
    ("Maison", "Dieuppeul", "Rue DD 45", 300000, 4),
    ("Appartement", "HLM", "HLM Grand Médine", 150000, 2),
    ("Maison", "Keur Massar", "Cité Mame Dior", 180000, 3),

    ("Appartement", "Diamniadio", "Cité administrative", 200000, 3),
    ("Maison", "Diamniadio", "Zone résidentielle", 350000, 4),
    ("Appartement", "Thiès", "Quartier Randoulène", 125000, 2),
    ("Maison", "Thiès", "Route de Khombole", 200000, 4),
    ("Appartement", "Saly", "Résidence touristique", 275000, 3),

    ("Maison", "Saly", "Route de Ngaparou", 400000, 5),
    ("Appartement", "Yoff", "Virage", 325000, 3),
    ("Maison", "Almadies", "Cité des Magistrats", 650000, 5),
    ("Appartement", "Mermoz", "Cité Keur Gorgui", 400000, 3),
    ("Maison", "Sacré-Cœur", "Villa SC 3", 375000, 4),

    ("Appartement", "Liberté 5", "Rue L5 20", 190000, 2),
    ("Maison", "Ouakam", "Cité Avion", 280000, 4),
    ("Appartement", "Ngor", "Village de Ngor", 300000, 2),
    ("Maison", "Rufisque", "Cité Tacko", 175000, 3),
    ("Appartement", "Grand Yoff", "Cité Millionnaire", 225000, 3),
]


def initialiser_catalogue():
    """Ajouter les biens initiaux si le catalogue est vide."""

    creer_tables()

    biens_existants = obtenir_tous_les_biens()

    if biens_existants:
        print("Le catalogue contient déjà des biens.")
        return

    for bien in BIENS_INITIAUX:
        ajouter_bien(*bien)

    print(f"{len(BIENS_INITIAUX)} biens ajoutés au catalogue.")


if __name__ == "__main__":
    initialiser_catalogue()
