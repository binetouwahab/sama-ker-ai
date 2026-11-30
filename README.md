# Sama Kër AI — Intelligent Real Estate Assistant

<p align="center">
  <strong>Un agent IA intelligent pour automatiser la gestion des demandes immobilières et la planification des visites.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-blue?logo=python" />
  <img src="https://img.shields.io/badge/AI-Agent-purple" />
  <img src="https://img.shields.io/badge/MCP-FastMCP-orange" />
  <img src="https://img.shields.io/badge/Framework-LangGraph-green" />
  <img src="https://img.shields.io/badge/LLM-Groq-black" />
  <img src="https://img.shields.io/badge/Status-In%20Development-yellow" />
</p>

## Présentation

**Sama Kër AI** est un projet d'agent intelligent conçu pour accompagner une agence immobilière dans l'automatisation du traitement des demandes de visite.

Le projet repose sur une agence immobilière fictive, Sama Kër Immobilier, située à Dakar, au Sénégal.

Dans une agence immobilière, les conseillers reçoivent quotidiennement des demandes de clients. Ils doivent comprendre leurs besoins, rechercher les biens correspondants, vérifier leurs disponibilités et organiser les visites.

Ces opérations répétitives peuvent entraîner des retards, des erreurs et des réservations en double.

Sama Kër AI propose une solution basée sur les agents IA et les outils métier pour automatiser progressivement ce processus, tout en conservant le contrôle humain sur les actions sensibles.

## Objectifs du projet

L'objectif est de développer un agent IA capable de :

- Comprendre les demandes des clients en langage naturel.
- Identifier les critères de recherche immobilière.
- Interroger un catalogue pour retrouver les biens correspondants.
- Consulter les agendas Google Calendar des conseillers.
- Proposer des créneaux de visite disponibles.
- Préparer des réponses personnalisées aux clients.
- Soumettre les réponses à la validation d'un conseiller.
- Planifier les visites après confirmation.
- Conserver les traces des interactions et des appels d'outils.
- Évaluer les performances et la fiabilité de l'agent.

## Architecture du projet

Le projet repose sur plusieurs composants qui communiquent entre eux.

### Architecture actuellement développée

```mermaid
flowchart TD
    A["Client"] --> B["Agent IA - LangGraph"]
    B <--> C["Modèle IA - Groq"]
    B --> D["Serveur MCP - FastMCP"]
    D --> E["Catalogue immobilier - SQLite"]
    D --> F["Informations de l'agence - Ressource MCP"]
```

### Architecture cible

Les fonctionnalités suivantes seront ajoutées progressivement :

```mermaid
flowchart TD
    A["Client"] --> B["Gmail"]
    B --> C["Agent IA - LangGraph"]
    C --> D["Serveur MCP - FastMCP"]
    D --> E["Catalogue SQLite"]
    C --> F["Google Calendar"]
    C --> G["Préparation de réponse"]
    G --> H{"Validation humaine"}
    H -->|Approuvé| I["Envoi Gmail"]
    F --> J["Proposition de visite"]
    J --> K{"Validation humaine"}
    K -->|Approuvé| L["Création du rendez-vous"]
    M["Interface Streamlit"] --> C
```

### Les composants principaux

| Composant | Rôle |
|---|---|
| Agent IA | Comprend les demandes et orchestre les actions |
| Groq | Fournit le modèle d'intelligence artificielle |
| LangGraph | Gère le fonctionnement de l'agent et ses étapes |
| FastMCP | Expose les outils métier via le protocole MCP |
| SQLite | Stocke le catalogue des biens immobiliers |
| Google Calendar | Permettra de gérer les disponibilités et les visites |
| Gmail API | Permettra de lire et de gérer les emails |
| Streamlit | Permettra de créer une interface de gestion |

## Fonctionnalités

### 1. Gestion du catalogue immobilier

- Consultation des biens disponibles.
- Recherche par quartier, type de logement, budget et nombre de pièces.
- Consultation des détails d'un bien.
- Gestion d'un catalogue de 30 biens fictifs.
- Stockage des données dans une base SQLite.

### 2. Agent IA et LangGraph

- Compréhension des demandes en langage naturel.
- Utilisation du modèle IA fourni par Groq.
- Appel des outils selon les besoins du client.
- Orchestration des actions avec LangGraph.
- Gestion des erreurs et des limites d'exécution.

### 3. Serveur MCP

Le serveur MCP permet d'exposer les fonctionnalités du catalogue immobilier à l'agent et à d'autres clients compatibles avec le protocole MCP.

**Outils disponibles :**

| Outil | Description | Paramètres |
|---|---|---|
| `rechercher_biens` | Recherche les logements disponibles | `type_bien`, `quartier`, `loyer_max`, `nombre_pieces` |
| `detail_bien` | Récupère les informations d'un logement | `id_bien` |

**Ressource disponible :**

| Ressource | Description |
|---|---|
| `agence://informations` | Fournit les horaires, les zones couvertes et les conditions de location de l'agence |

### 4. Intégration Google Calendar — À venir

- Consultation des créneaux disponibles.
- Gestion des agendas des conseillers.
- Planification des visites de 45 minutes.
- Déplacement et annulation des visites.
- Prévention des doubles réservations.

### 5. Intégration Gmail — À venir

- Lecture des demandes entrantes.
- Compréhension des besoins des clients.
- Création de brouillons personnalisés.
- Envoi des réponses après validation humaine.
- Protection contre les injections de prompt.

### 6. Interface Streamlit — À venir

Une interface moderne et intuitive permettra aux conseillers de :

- Consulter un tableau de bord.
- Visualiser les demandes reçues.
- Consulter les biens proposés par l'agent.
- Examiner les créneaux disponibles.
- Valider ou refuser les réponses préparées.
- Consulter les informations sur les visites.

## Sécurité et validation humaine

La sécurité constitue un élément important de la conception du projet.

Les règles prévues sont les suivantes :

- Aucun email ne devra être envoyé sans validation humaine.
- Aucune visite ne devra être créée, déplacée ou annulée sans autorisation.
- L'agent devra s'appuyer sur les informations disponibles dans le catalogue et les agendas.
- Les demandes hors périmètre devront être transmises à un conseiller.
- Les contenus des emails devront être considérés comme des données non fiables.
- Les clés API, identifiants et jetons OAuth ne devront jamais être publiés sur GitHub.

Ces mécanismes seront implémentés progressivement avec les intégrations Gmail et Google Calendar.

## Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python | Langage principal |
| Groq | Fournisseur du modèle d'intelligence artificielle |
| LangGraph | Orchestration de l'agent |
| LangChain | Intégration du modèle et des outils |
| FastMCP | Développement du serveur MCP |
| MCP | Communication avec les outils métier |
| SQLite | Base de données immobilière |
| Pytest | Tests et validation |
| Google Calendar API | Gestion future des visites |
| Gmail API | Gestion future des emails |
| Streamlit | Interface utilisateur future |
| Git & GitHub | Versionnement et collaboration |

## Organisation du projet

Voici l'organisation actuelle du dépôt :

```text
sama-ker-ai/
│
├── agent/
│   ├── graph.py
│   └── modele.py
│
├── database/
│   ├── database.py
│   ├── initialiser_catalogue.py
│   └── sama_ker.db
│
├── mcp_server/
│   └── server.py
│
├── tests/
│   ├── conftest.py
│   ├── test_database.py
│   ├── test_initialiser_catalogue.py
│   └── test_outils.py
│
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

Cette arborescence correspond à l'état actuel du projet. De nouveaux dossiers seront ajoutés au fur et à mesure du développement, notamment pour les intégrations, l'évaluation et l'interface.

## Installation et lancement

### Prérequis

- Python 3.12 ou supérieur.
- Git.
- Node.js et npm (pour utiliser MCP Inspector).
- Une clé API Groq.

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

Créer un fichier `.env` à partir de `.env.example`, puis renseigner les variables nécessaires, notamment la clé API Groq.

Ne jamais publier le fichier `.env` sur GitHub.

### 7. Initialiser le catalogue immobilier

Depuis la racine du projet :

```powershell
python -m database.initialiser_catalogue
```

### 8. Lancer le serveur MCP

Le serveur MCP doit être démarré avant l'agent, car celui-ci se connecte au serveur pour récupérer ses outils.

Dans un premier terminal PowerShell :

```powershell
$env:PYTHONPATH = (Get-Location).Path
python mcp_server/server.py --transport streamable-http
```

Le serveur sera accessible à l'adresse :

```text
http://127.0.0.1:8000/mcp
```

Garder ce terminal ouvert pendant l'utilisation de l'agent.

### 9. Tester l'agent IA

Ouvrir un deuxième terminal PowerShell, activer l'environnement virtuel, puis exécuter :

```powershell
python -c "from agent.graph import executer_agent; print(executer_agent('Recherche un F3 à Mermoz à moins de 400 000 FCFA.'))"
```

L'agent pourra interroger le catalogue immobilier à travers les outils du serveur MCP.

### 10. Lancer les tests

```powershell
python -m pytest -v
```

## Tester le serveur MCP avec MCP Inspector

MCP Inspector permet de visualiser et de tester les outils et les ressources exposés par le serveur MCP.

Avec le serveur HTTP déjà lancé dans un premier terminal, exécuter dans un autre terminal :

```powershell
npx -y @modelcontextprotocol/inspector --server-url http://127.0.0.1:8000/mcp --transport http
```

L'interface de MCP Inspector permettra notamment de :

- Consulter les outils disponibles.
- Tester `rechercher_biens`.
- Tester `detail_bien`.
- Lire la ressource `agence://informations`.

## Évaluation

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

Cette partie sera développée dans un exercice ultérieur.

## État d'avancement

Le projet est développé progressivement en six exercices.

- [x] Exercice 1 : Création du catalogue immobilier et des outils métier.
- [x] Exercice 2 : Création du serveur MCP et connexion avec l'agent LangGraph.
- [ ] Exercice 3 : Intégration de Google Calendar.
- [ ] Exercice 4 : Intégration de Gmail.
- [ ] Exercice 5 : Mise en place du pipeline complet.
- [ ] Exercice 6 : Évaluation et fiabilisation de l'agent.
- [ ] Création d'une interface utilisateur moderne avec Streamlit.

## Contexte du projet

Ce projet est réalisé dans le cadre du programme Data & IA de l'Orange Digital Center.

Il permet de mettre en pratique plusieurs concepts :

- Intelligence artificielle générative.
- Agents IA et orchestration.
- Tool Calling et Function Calling.
- Model Context Protocol (MCP).
- Accès aux données métier.
- Intégration d'API externes.
- Human-in-the-loop.
- Évaluation et observabilité des agents IA.

## Auteur

**Binetouwahab**

GitHub : [@binetouwahab](https://github.com/binetouwahab)

---

<p align="center">
  <strong>Sama Kër AI — L'intelligence artificielle au service de l'immobilier.</strong>
  <br/>
  <em>Built with Python, AI and MCP 🇸🇳</em>
</p>