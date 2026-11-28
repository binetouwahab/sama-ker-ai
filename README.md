
# Sama Kër AI — Intelligent Real Estate Assistant

<p align="center">
  <strong>Un agent IA intelligent pour automatiser la gestion des demandes immobilières et la planification des visites.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-blue?logo=python" />
  <img src="https://img.shields.io/badge/AI-Agent-purple" />
  <img src="https://img.shields.io/badge/MCP-FastMCP-orange" />
  <img src="https://img.shields.io/badge/Framework-LangGraph-green" />
  <img src="https://img.shields.io/badge/Interface-Streamlit-red?logo=streamlit" />
  <img src="https://img.shields.io/badge/Status-In%20Development-yellow" />
</p>

## Présentation

**Sama Kër AI** est un projet d'agent intelligent conçu pour accompagner une agence immobilière dans l'automatisation du traitement des demandes de visite.

Le projet repose sur une agence immobilière fictive, Sama Kër Immobilier, située à Dakar, au Sénégal.

Dans une agence immobilière, les conseillers reçoivent quotidiennement des demandes de clients par email. Ils doivent comprendre les besoins, rechercher les biens correspondants, vérifier leurs disponibilités et organiser les visites.

Ces opérations répétitives peuvent entraîner des retards, des erreurs et des réservations en double.

Sama Kër AI propose une solution basée sur les agents IA et les outils métier pour automatiser ce processus tout en conservant le contrôle humain sur les actions sensibles.

## Objectifs du projet

L'objectif est de développer un agent IA capable de :

- Lire et comprendre les demandes entrantes dans Gmail.
- Identifier les critères de recherche des clients.
- Interroger un catalogue immobilier pour retrouver les biens correspondants.
- Consulter les agendas Google Calendar des conseillers.
- Proposer des créneaux de visite réellement disponibles.
- Préparer automatiquement des réponses personnalisées.
- Soumettre les réponses à la validation d'un conseiller avant leur envoi.
- Planifier les visites après confirmation et validation humaine.
- Conserver les traces des interactions et des appels d'outils.
- Mesurer et évaluer les performances de l'agent.

## Architecture du projet

Le système est organisé autour de plusieurs composants indépendants qui communiquent entre eux.

```mermaid
flowchart TD
    A["Client"] --> B["Gmail"]
    B --> C["Agent IA - LangGraph"]
    C --> D["Serveur MCP - FastMCP"]
    D --> E["Catalogue SQLite"]
    C --> F["Google Calendar"]
    C --> G["Préparation réponse Gmail"]
    G --> H{"Validation humaine"}
    H -->|Approuvé| I["Envoi Gmail"]
    H -->|Refusé| J["Modification ou transmission"]
    F --> K{"Validation humaine"}
    K -->|Approuvé| L["Création de la visite"]
    C --> M["Traces et journalisation"]
    N["Interface Streamlit"] --> C
    N --> H
    N --> K
```

### Les composants principaux

| Composant | Rôle |
|---|---|
| Agent IA | Comprend les demandes et orchestre les actions |
| LangGraph | Gère le fonctionnement et l'état de l'agent |
| FastMCP | Expose les outils métier via le protocole MCP |
| SQLite | Stocke le catalogue des biens immobiliers |
| Google Calendar | Gère les disponibilités et les visites |
| Gmail API | Permet la lecture et la préparation des emails |
| Streamlit | Fournit une interface de gestion et de supervision |

##  Fonctionnalités

### 1. Gestion du catalogue immobilier
- Consultation des biens disponibles.
- Recherche par quartier, type de logement, budget et nombre de pièces.
- Consultation des détails d'un bien.
- Gestion d'un catalogue de 30 biens fictifs.

### 2. Agent IA et outils métier
- Compréhension du langage naturel.
- Appels d'outils selon les besoins du client.
- Orchestration des différentes étapes.
- Gestion des erreurs et des limites d'exécution.
- Journalisation des interactions.

### 3. Serveur MCP
- Exposition des outils de recherche immobilière.
- Consultation des détails des biens.
- Mise à disposition des informations de l'agence.
- Communication entre l'agent et les outils métier.

### 4. Intégration Google Calendar
- Consultation des créneaux disponibles.
- Gestion des agendas des conseillers.
- Planification des visites de 45 minutes.
- Déplacement et annulation des visites.
- Prévention des doubles réservations.

### 5. Intégration Gmail
- Lecture des demandes entrantes.
- Création de brouillons personnalisés.
- Gestion des états des emails.
- Envoi uniquement après validation humaine.
- Protection contre les injections de prompt.

### 6. Interface Streamlit
Une interface moderne et intuitive permettra aux conseillers de :

- Consulter un tableau de bord.
- Visualiser les demandes reçues.
- Consulter les biens proposés par l'agent.
- Examiner les créneaux disponibles.
- Valider ou refuser les réponses préparées.
- Approuver les opérations sur les agendas.
- Consulter les traces et les performances de l'agent.

##  Sécurité et validation humaine

La sécurité constitue un élément central de Sama Kër AI.

Le système applique les règles suivantes :

- Aucun email ne peut être envoyé sans validation humaine.
- Aucune visite ne peut être créée, déplacée ou annulée sans autorisation.
- L'agent répond uniquement à partir des informations disponibles dans le catalogue et les agendas.
- Les demandes hors périmètre sont transmises à un conseiller.
- Les contenus des emails sont considérés comme des données non fiables.
- Les identifiants, clés API et jetons OAuth ne sont jamais publiés dans le dépôt GitHub.

##  Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python | Langage principal |
| LangGraph | Orchestration de l'agent |
| Google Gemini | Modèle d'intelligence artificielle |
| FastMCP | Développement du serveur MCP |
| SQLite | Base de données immobilière |
| Google Calendar API | Gestion des visites |
| Gmail API | Gestion des emails |
| Streamlit | Interface utilisateur |
| Pytest | Tests et validation |
| Git & GitHub | Versionnement et collaboration |

##  Organisation du projet

L'organisation cible du dépôt est la suivante :

```text
sama-ker-ai/
│
├── agent/
│   ├── __init__.py
│   ├── agent.py
│   ├── graph.py
│   ├── prompts.py
│   └── tools.py
│
├── mcp_server/
│   ├── __init__.py
│   ├── server.py
│   └── database.py
│
├── integrations/
│   ├── gmail.py
│   └── google_calendar.py
│
├── database/
│   ├── schema.sql
│   └── seed.py
│
├── interface/
│   └── app.py
│
├── evaluation/
│   ├── test_emails.json
│   └── evaluate.py
│
├── logs/
│
├── tests/
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

*Cette arborescence représente l'organisation cible et pourra évoluer pendant le développement.*

##  Installation et lancement

### Prérequis

- Python 3.12 ou supérieur.
- Git.
- Un compte Google de test.
- Un accès à une API de modèle IA.

### 1. Cloner le dépôt

```bash
git clone https://github.com/binetouwahab/sama-ker-ai.git
```

### 2. Accéder au projet

```bash
cd sama-ker-ai
```

### 3. Créer un environnement virtuel

```bash
python -m venv .venv
```

### 4. Activer l'environnement virtuel

Windows :

```powershell
.venv\Scripts\Activate.ps1
```

Linux / macOS :

```bash
source .venv/bin/activate
```

### 5. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 6. Configurer les variables d'environnement

Créer un fichier `.env` à partir de `.env.example`, puis renseigner les informations nécessaires aux connexions.

Ne jamais publier ce fichier sur GitHub.

### 7. Lancer l'application

Une fois les composants configurés :

```bash
streamlit run interface/app.py
```

*Les commandes de lancement des différents services seront précisées au fur et à mesure de leur implémentation.*

##  Évaluation

Le projet prévoit un jeu de 15 emails de test couvrant différents scénarios :

- Demandes immobilières simples.
- Biens inexistants.
- Créneaux déjà occupés.
- Demandes ambiguës.
- Demandes hors périmètre.
- Tentatives d'injection de prompt.
- Messages mêlant français et wolof.

Les performances seront évaluées à partir de plusieurs indicateurs :

- Taux de réussite.
- Nombre d'appels d'outils.
- Consommation de tokens.
- Temps moyen de traitement.
- Analyse des erreurs.

##  État d'avancement

Le projet est développé progressivement en six exercices.

- [ ] Exercice 1 : Modèle IA et outils métier.
- [ ] Exercice 2 : Serveur MCP.
- [ ] Exercice 3 : Intégration Google Calendar.
- [ ] Exercice 4 : Intégration Gmail.
- [ ] Exercice 5 : Pipeline complet.
- [ ] Exercice 6 : Évaluation et fiabilisation.
- [ ] Interface Streamlit moderne et professionnelle.

##  Contexte du projet

Ce projet est réalisé dans le cadre du programme Data & IA de l'Orange Digital Center.

Il permet de mettre en pratique plusieurs concepts avancés :

- Intelligence artificielle générative.
- Agents autonomes et orchestration.
- Tool Calling et Function Calling.
- Model Context Protocol (MCP).
- Retrieval et accès aux données métier.
- Intégration d'API externes.
- Human-in-the-loop.
- Évaluation et observabilité des agents IA.

##  Auteur

**Binetouwahab**

GitHub : [@binetouwahab](https://github.com/binetouwahab)

---

<p align="center">
  <strong>Sama Kër AI — L'intelligence artificielle au service de l'immobilier.</strong>
  <br/>
  <em>Built with Python, AI and MCP 🇸🇳</em>
</p>
