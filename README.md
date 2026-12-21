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
  <img src="https://img.shields.io/badge/UI-Streamlit-red?logo=streamlit" />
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

### Architecture du pipeline

```mermaid
flowchart LR
    A["📧 Email du client<br/>(Gmail · libellé « à traiter »)"] --> B["Agent Sama Kër<br/>classification · critères · préférence horaire"]
    B --> C["Serveur MCP<br/>catalogue SQLite"]
    B --> D["Google Calendar<br/>créneaux libres"]
    B --> E["Brouillon Gmail<br/>dans le fil du client"]
    E --> F{"✋ Validation 1<br/>conseiller"}
    F -->|approuvée| G["Réponse envoyée<br/>(3 créneaux proposés)"]
    G --> H["📧 Le client choisit un créneau"]
    H --> B
    B --> I{"✋ Validation 2<br/>conseiller"}
    I -->|approuvée| J["Visite créée dans l'agenda<br/>+ confirmation envoyée"]
    B -. hors périmètre .-> K{"✋ Validation<br/>transfert"} --> L["Conseiller humain"]
    B --> M["Traces SQLite"]
    N["Interface Streamlit"] --> F & I & K
```

### Les composants principaux

| Composant | Rôle |
|---|---|
| Agent IA | Comprend les demandes et orchestre les actions |
| Groq | Fournit le modèle d'intelligence artificielle |
| LangGraph | Gère le fonctionnement de l'agent et ses étapes |
| FastMCP | Expose les outils métier via le protocole MCP |
| SQLite | Stocke le catalogue des biens immobiliers |
| Google Calendar | Gère les disponibilités et les visites des conseillers |
| Gmail API | Lit les demandes, crée les brouillons et envoie les réponses validées |
| Streamlit | Interface des conseillers : validations, suivi, agenda, traces |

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

### 4. Intégration Google Calendar

- Un agenda par conseiller (Amina, Mamadou, Binetou).
- Recherche de créneaux réellement libres (API freebusy).
- Visites de 45 minutes, du lundi au samedi de 9 h à 18 h, fuseau Africa/Dakar.
- Adresse du bien dans l'événement.
- Création, déplacement et annulation uniquement après validation humaine.
- Prévention des doublons : vérification freebusy + verrou SQLite par (conseiller, créneau).

### 5. Intégration Gmail

- Lecture des emails portant le libellé « à traiter » et des nouvelles réponses dans les fils suivis.
- Brouillons de réponse créés dans le bon fil (`In-Reply-To`, `References`, `threadId`).
- Libellés d'état : « à traiter », « en attente de validation », « répondu », « transmis à un conseiller ».
- Contenu des emails traité comme une donnée : les prompts l'encadrent dans des balises et interdisent d'en suivre les instructions.
- Envoi uniquement après validation humaine.

### 6. Pipeline complet (exercice 5)

Le module [agent/traitement_emails.py](agent/traitement_emails.py) enchaîne les étapes, et [agent/validations.py](agent/validations.py) exécute les décisions des conseillers. C'est le **seul** code qui envoie un email ou écrit dans l'agenda.

| Étape | Ce qui se passe | Outil |
|---|---|---|
| 1. Nouvel email | Lecture du message et de l'historique du fil | Gmail |
| 2. Compréhension | Classification, critères (type, quartier, budget, pièces), préférence horaire | Groq |
| 3. Catalogue | Recherche des biens disponibles | SQLite / MCP |
| 4. Créneaux | 3 créneaux libres, sans chevauchement, dans le moment demandé | Google Calendar |
| 5. Brouillon | Réponse en français dans le fil du client | Gmail |
| 6. **Validation 1** | Le conseiller relit, corrige si besoin, approuve → envoi | Streamlit |
| 7. Confirmation | Le client répond « le créneau 2 » : l'agent identifie le créneau et le bien | Groq |
| 8. **Validation 2** | Le conseiller approuve → visite créée, puis confirmation envoyée | Calendar + Gmail |

**État de chaque conversation.** La table `conversations` conserve, par fil Gmail, les critères, les biens et créneaux proposés, le conseiller, et la visite créée. Un nouveau message rend obsolètes les actions encore en attente sur le même fil.

**Sorties de route prévues.**

| Situation | Comportement |
|---|---|
| Outil en erreur (Gmail, modèle) | L'email est marqué « erreur » et repris au relevé suivant |
| Google Calendar indisponible | La réponse part quand même (après validation) en annonçant qu'un conseiller recontactera le client |
| Créneau pris entre-temps | Vérifié à la confirmation et à la validation ; de nouveaux créneaux sont préparés automatiquement |
| Deux validations sur le même créneau | Une seule visite créée (verrou SQLite), l'autre client reçoit de nouveaux créneaux |
| Demande incomplète | Brouillon demandant des précisions (besoin, numéro du créneau ou logement) |
| Hors périmètre / injection | Aucune réponse automatique : transfert à un conseiller, après validation |
| Panne pendant l'exécution d'une validation | L'action reste dans la file et peut être relancée ; aucune visite n'est créée deux fois |

### 7. Interface Streamlit

Une interface moderne pour les conseillers ([interface/app.py](interface/app.py)) :

| Page | Rôle |
|---|---|
| 📊 Tableau de bord | Chiffres clés, parcours d'une demande, conversations par étape, activité récente |
| ✅ Validations | File d'attente : message du client, biens, créneaux, texte modifiable, approuver / refuser |
| 📥 Boîte de réception | Relever Gmail et lancer le traitement par l'agent |
| 💬 Conversations | État de chaque fil, critères compris, créneaux, visite, trace détaillée |
| 📅 Agenda | Créneaux libres et visites planifiées par conseiller |
| 🧾 Traces | Journal filtrable de chaque étape, durées, erreurs, export JSON |
| 🏘️ Catalogue | Les 30 biens en cartes ou en tableau, avec filtres |
| 🤖 Assistant IA | Discussion avec l'agent LangGraph via MCP, avec validation des actions sensibles |

### 8. Site public

Un site pour les personnes qui cherchent un logement ([interface/site.py](interface/site.py)), séparé de l'espace des conseillers :

| Page | Contenu |
|---|---|
| Accueil | Accroche, recherche rapide (quartier, type, budget, pièces), chiffres tirés du catalogue, sélection de logements, fonctionnement de l'agent |
| Logements | Catalogue complet avec filtres (quartiers, budget, type, pièces, disponibilité) et tri |
| Fiche logement | Galerie, prix, description, caractéristiques, localisation (Google Maps), conditions de location, vrais créneaux libres des conseillers, demande de visite |
| Assistant IA | Conversation avec l'agent : bulles, suggestions, indicateur d'attente, cartes des logements renvoyés par les outils du catalogue |

Choix de conception :

- **Palette** : bleu nuit `#142B45`, émeraude `#159B83` (texte et boutons en `#0F7A67` pour un contraste AA de 5,2:1), blanc cassé `#F8F9F6`, sable `#EDE6DA`, anthracite `#25313D`, doré `#D5AE70` réservé aux accents.
- **Typographie** : Fraunces pour les titres, Plus Jakarta Sans pour le texte.
- **Responsive** : grilles CSS qui passent à une colonne sur mobile, panneau de visite placé sous la galerie sur téléphone.
- **Accessibilité** : contrastes vérifiés, textes alternatifs, animations désactivées si `prefers-reduced-motion`.
- **Honnêteté des données** : le catalogue ne contient pas de photos, les visuels sont des **illustrations générées** et sont étiquetés comme tels. Pour afficher une vraie photo, déposez `<id>.jpg` (ou png, webp) dans [interface/assets/biens/](interface/assets/biens/). La superficie et les équipements, absents du catalogue, sont signalés comme « non renseignés ». Le site n'affiche aucun avis client.
- **Demande de visite** : un email pré-rempli vers l'adresse `AGENCE_EMAIL` du fichier `.env`. Sans cette adresse, le bouton reste désactivé avec une explication. Les créneaux affichés viennent de Google Calendar (si `token.json` existe).

## Sécurité et validation humaine

La sécurité constitue un élément important de la conception du projet.

Les règles prévues sont les suivantes :

- Aucun email ne devra être envoyé sans validation humaine.
- Aucune visite ne devra être créée, déplacée ou annulée sans autorisation.
- L'agent devra s'appuyer sur les informations disponibles dans le catalogue et les agendas.
- Les demandes hors périmètre devront être transmises à un conseiller.
- Les contenus des emails devront être considérés comme des données non fiables.
- Les clés API, identifiants et jetons OAuth ne devront jamais être publiés sur GitHub.

Ces règles sont appliquées dans le code : toute écriture passe par la file `validations`, une action ne peut être exécutée qu'une seule fois, et un refus supprime le brouillon correspondant.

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
| Google Calendar API | Gestion des visites |
| Gmail API | Lecture et envoi des emails |
| Streamlit | Interface des conseillers |
| Git & GitHub | Versionnement et collaboration |

## Organisation du projet

Voici l'organisation actuelle du dépôt :

```text
sama-ker-ai/
│
├── agent/                      # Code de l'agent
│   ├── graph.py                # Agent LangGraph (client MCP + outils Calendar/Gmail)
│   ├── modele.py               # Modèle Groq
│   ├── traitement_emails.py    # Pipeline complet email → brouillon → validation
│   ├── creneaux.py             # Préférence horaire et choix des créneaux
│   ├── validations.py          # Exécution des décisions des conseillers
│   ├── calendar_service.py     # Google Calendar
│   ├── gmail_service.py        # Gmail
│   ├── outils_calendar.py      # Outils agent avec validation (interrupt)
│   └── outils_gmail.py
│
├── mcp_server/                 # Serveur MCP du catalogue
│   └── server.py
│
├── database/
│   ├── database.py             # Catalogue, suivi, conversations, validations, traces
│   └── initialiser_catalogue.py
│
├── interface/                  # Interfaces Streamlit
│   ├── app.py                  # Espace des conseillers
│   ├── style.py
│   ├── commun.py
│   ├── vues/
│   ├── site.py                 # Site public
│   ├── site_ui.py              # Design system du site (CSS, cartes, composants)
│   ├── site_donnees.py         # Catalogue, informations agence, créneaux
│   ├── illustrations.py        # Illustrations SVG des logements
│   ├── site_vues/              # Accueil, logements, fiche, assistant
│   └── assets/                 # Logo, photos éventuelles des biens
│
├── evaluation/                 # Jeu de 15 emails, script d'évaluation, résultats
│   ├── jeu_de_test.json
│   ├── evaluer.py
│   ├── corrections.py
│   ├── analyse_echecs.md
│   └── resultats/
│
├── tests/
├── .streamlit/config.toml
├── .env.example
├── requirements.txt
└── README.md
```

Le dossier `evaluation/` contient le jeu de test, le script d'évaluation et les résultats.

## Installation et lancement

### Prérequis

- Python 3.12 ou supérieur.
- Git.
- Node.js et npm (pour utiliser MCP Inspector).
- Une clé API Groq.
- Un compte Google réservé à l'atelier (jamais un compte personnel).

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

### 7. Configurer les accès Google

1. Dans la Google Cloud Console du compte de test, activer **Gmail API** et **Google Calendar API**.
2. Créer un identifiant OAuth de type « Application de bureau » et enregistrer le fichier sous `credentials/credentials.json` (dossier ignoré par Git).
3. Créer les trois agendas des conseillers :

```powershell
python -c "from agent.calendar_service import creer_agendas_conseillers; creer_agendas_conseillers()"
python -m agent.calendar_service
```

4. Copier les identifiants affichés dans `CALENDAR_ID_CONSEILLER_1..3` du fichier `.env`, et renseigner `EMAIL_CONSEILLER_1..3`.
5. Dans Gmail, créer le libellé `à traiter` et l'appliquer aux demandes à traiter (un filtre Gmail peut le faire automatiquement).

Au premier lancement, une page Google demande l'autorisation ; le jeton est enregistré dans `credentials/token.json`. Les autorisations se limitent à `gmail.modify` (lecture, brouillons, envoi, libellés) et `calendar` (gestion des événements).

### 8. Initialiser le catalogue immobilier

Depuis la racine du projet :

```powershell
python -m database.initialiser_catalogue
```

### 9. Lancer le serveur MCP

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

### 10. Tester l'agent IA

Ouvrir un deuxième terminal PowerShell, activer l'environnement virtuel, puis exécuter :

```powershell
python -c "import asyncio; from agent.graph import executer_agent; print(asyncio.run(executer_agent('demo', 'Recherche un F3 à Mermoz à moins de 400 000 FCFA.')))"
```

L'agent pourra interroger le catalogue immobilier à travers les outils du serveur MCP.

### 11. Lancer l'interface des conseillers

```powershell
streamlit run interface/app.py
```

L'interface s'ouvre sur `http://localhost:8501`. Le parcours de démonstration :

1. **Boîte de réception** → « Relever et traiter » : l'agent prépare un brouillon avec biens et créneaux.
2. **Validations** → relire puis « Approuver et envoyer » (validation 1).
3. Le client répond en choisissant un créneau → nouveau relevé.
4. **Validations** → « Créer la visite et confirmer » (validation 2) : la visite apparaît dans l'agenda du conseiller.

La page **Assistant IA** nécessite que le serveur MCP soit lancé (étape 9).

### 12. Lancer le site public

```powershell
streamlit run interface/site.py
```

Le catalogue, les filtres et les fiches fonctionnent sans autre service. L'assistant demande le serveur MCP (étape 9) et une clé Groq. Renseignez `AGENCE_EMAIL` dans `.env` pour activer la demande de visite.

### 13. Lancer les tests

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

## Évaluation (exercice 6)

Le jeu de test [evaluation/jeu_de_test.json](evaluation/jeu_de_test.json) contient 15 emails avec leur résultat attendu (décision, biens, créneaux) : demandes simples, biens inexistants, créneau déjà pris, créneau pris entre-temps, confirmation jusqu'à la visite, demandes ambiguës, réclamation, négociation, litige, injections et message mêlant français et wolof.

**Une seule commande** rejoue le jeu avant puis après correction et écrit le tableau comparatif :

```powershell
python -m evaluation.evaluer
```

- Le pipeline réel est exécuté (classification, critères, catalogue SQLite, choix des créneaux, file de validation, exécution des décisions). Gmail et Google Calendar sont remplacés par une boîte et un agenda simulés, décrits dans le jeu de test, et la date est figée au lundi 16 novembre 2026 : les résultats ne dépendent pas de l'état du compte Google.
- Les réponses du modèle sont conservées dans `evaluation/cache_modele.json`, avec leurs tokens et leur durée d'origine. Le jury rejoue donc exactement les mêmes réponses, sans clé API ni quota. `--rafraichir` interroge de nouveau Groq.
- Mesures par email : réussite, appels d'outils (Gmail, catalogue, Calendar, comptés dans les traces), appels au modèle, tokens, temps de traitement.

| Fichier | Contenu |
|---|---|
| [evaluation/resultats/tableau.md](evaluation/resultats/tableau.md) | Tableau avant / après correction |
| [evaluation/analyse_echecs.md](evaluation/analyse_echecs.md) | Analyse de trois échecs à partir des traces, et correction |
| `evaluation/resultats/traces/<version>/E01.json` … | Trace complète de chaque traitement : étapes, brouillons, envois, événements |
| [evaluation/corrections.py](evaluation/corrections.py) | Correction appliquée, et comment la version « avant » la retire |

## État d'avancement

Le projet est développé progressivement en six exercices.

- [x] Exercice 1 : Création du catalogue immobilier et des outils métier.
- [x] Exercice 2 : Création du serveur MCP et connexion avec l'agent LangGraph.
- [x] Exercice 3 : Intégration de Google Calendar.
- [x] Exercice 4 : Intégration de Gmail.
- [x] Exercice 5 : Mise en place du pipeline complet.
- [x] Exercice 6 : Évaluation et fiabilisation de l'agent.
- [x] Création d'une interface utilisateur moderne avec Streamlit.
- [x] Site public responsive (accueil, catalogue, fiche logement, assistant).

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