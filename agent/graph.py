
import json
from pathlib import Path

from langgraph.types import Command
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from agent.outils_gmail import envoyer_reponse_avec_validation

from agent.outils_calendar import (
    rechercher_creneaux_visite,
    reserver_visite_avec_validation,
    modifier_visite_avec_validation,
    annuler_visite_avec_validation,
    rechercher_rendez_vous_visite
)

from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from langchain.mcp import MCPAdapter

from langgraph.graph import START, END, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.errors import GraphRecursionError

from agent.modele import obtenir_modele


# 1. CONFIGURATION DU SERVEUR MCP

URL_SERVEUR_MCP = "http://127.0.0.1:8000/mcp"


# 2. CHEMIN DE LA MÉMOIRE SQLITE

CHEMIN_MEMOIRE = (
    Path(__file__).resolve().parent.parent
    / "database"
    / "sama_ker_checkpoints.sqlite"
)


# 3. INSTRUCTIONS DE L'AGENT

INSTRUCTIONS = """
Tu es Sama Kër AI, un assistant immobilier spécialisé au Sénégal.

Ton rôle est d'aider les clients à trouver des logements
en consultant exclusivement le catalogue immobilier.

RÈGLES DE RECHERCHE :

1. Dès que le client fournit au moins un critère
   (quartier, type de bien, budget ou nombre de pièces),
   appelle immédiatement rechercher_biens.

2. Les critères sont indépendants et facultatifs.
   Tu peux effectuer une recherche avec un seul critère.

3. Ne demande jamais un critère supplémentaire
   avant d'effectuer une recherche.

4. Si le client demande les logements d'un quartier,
   recherche tous les logements disponibles de ce quartier.

5. Si aucun critère n'est fourni, demande au client
   de préciser le type de logement ou le quartier recherché.

RÈGLES DE CONSULTATION :

6. Utilise detail_bien uniquement lorsque le client
   demande davantage d'informations sur un logement précis.

7. Utilise exclusivement les informations retournées
   par les outils immobiliers.

8. N'invente jamais de logement, d'adresse ou de prix.

9. Présente uniquement les logements disponibles.

10. Si aucun logement ne correspond, indique-le clairement.

RÈGLES DE COMMUNICATION :

11. Présente les loyers en FCFA par mois.

12. Réponds toujours en français simple et naturel.

13. Après avoir reçu les résultats de recherche,
    présente directement les logements au client.

RÈGLES DE GESTION DES VISITES :

14. Lorsqu'un client souhaite organiser une visite,
    utilise rechercher_creneaux_visite pour consulter
    les disponibilités réelles.

15. Ne propose jamais un créneau inventé.

16. Demande les informations nécessaires au client :
    son nom, le logement concerné et le créneau choisi.

17. Avant toute réservation, utilise
    reserver_visite_avec_validation.

18. Ne prétends jamais qu'une réservation est confirmée
    avant que l'outil ait réussi à créer le rendez-vous.

19. Ne contourne jamais la validation humaine.

20. Lorsqu'un client souhaite déplacer un rendez-vous existant,
    utilise modifier_visite_avec_validation.

21. Avant la modification, assure-toi de connaître
    le numéro du conseiller, l'identifiant du rendez-vous
    et le nouveau créneau souhaité.

22. Ne modifie jamais un rendez-vous sans validation humaine.

23. Si la modification est refusée, indique au client
    que son rendez-vous reste inchangé.

24. Ne prétends jamais qu'un rendez-vous a été modifié
    avant que l'outil confirme la réussite de l'opération.

25. Si le client souhaite annuler un rendez-vous existant,
    utilise l'outil annuler_visite_avec_validation.

26. Avant l'annulation, assure-toi de connaître le numéro
    du conseiller et l'identifiant du rendez-vous.

27. Ne procède jamais à une annulation sans validation humaine.

28. Si l'annulation est refusée, indique que le rendez-vous
    reste inchangé.

29. Ne confirme jamais une annulation avant que l'outil
    ait confirmé sa réussite.

30. Si le client souhaite retrouver, modifier ou annuler
    un rendez-vous, utilise d'abord rechercher_rendez_vous_visite.

31. Pour rechercher un rendez-vous, tu dois connaître
    le numéro du conseiller et une période de recherche précise.

32. Utilise le nom du client comme filtre lorsqu'il est disponible.

33. Si plusieurs rendez-vous correspondent à la recherche,
    demande au client de préciser celui qu'il souhaite retrouver.

34. Si aucun rendez-vous ne correspond, informe le client
    que tu n'as pas trouvé de rendez-vous correspondant.

35. Utilise l'identifiant event_id retourné par la recherche
    pour modifier ou annuler le rendez-vous.

36. Ne modifie ou n'annule jamais un rendez-vous
    sans validation humaine.

37. Lorsqu'un brouillon de réponse Gmail doit être envoyé,
utilise envoyer_reponse_avec_validation avec son identifiant.
Ne prétends jamais qu'un email a été envoyé avant que l'outil
confirme la réussite de l'envoi.
"""


# 4. CONSTRUCTION DU GRAPHE LANGGRAPH

def construire_agent(memoire, outils):
    """
    Construire le graphe avec les outils disponibles
    et la mémoire persistante SQLite.
    """

    modele = obtenir_modele().bind_tools(outils)

    async def appeler_modele(etat: MessagesState):
        """Envoyer les messages au modèle Groq."""

        messages = [
            SystemMessage(content=INSTRUCTIONS)
        ] + etat["messages"]

        reponse = await modele.ainvoke(messages)

        return {"messages": [reponse]}

    graphe = StateGraph(MessagesState)

    graphe.add_node("agent", appeler_modele)

    graphe.add_node("outils", ToolNode(outils))

    graphe.add_edge(START, "agent")

    graphe.add_conditional_edges(
        "agent",
        tools_condition,
        {
            "tools": "outils",
            END: END
        }
    )

    graphe.add_edge("outils", "agent")

    return graphe.compile(checkpointer=memoire)


# 5. BIENS RETOURNÉS PAR LES OUTILS DU CATALOGUE

OUTILS_CATALOGUE = {"rechercher_biens", "detail_bien"}


def _lire_resultat_outil(contenu):
    """Convertir le contenu d'un ToolMessage en données Python."""

    if isinstance(contenu, list):
        contenu = "".join(
            bloc.get("text", "") if isinstance(bloc, dict) else str(bloc)
            for bloc in contenu
        )

    if not isinstance(contenu, str):
        return contenu

    try:
        return json.loads(contenu)
    except ValueError:
        return None


def extraire_biens_trouves(messages):
    """
    Biens renvoyés par rechercher_biens et detail_bien pendant
    la dernière question. Ce sont les vraies données du catalogue :
    l'interface peut les afficher sans dépendre du texte du modèle.
    """

    biens = {}

    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            break

        if not isinstance(message, ToolMessage):
            continue

        if message.name not in OUTILS_CATALOGUE:
            continue

        donnees = _lire_resultat_outil(message.content)

        if isinstance(donnees, dict) and "result" in donnees:
            donnees = donnees["result"]

        if isinstance(donnees, dict):
            donnees = [donnees]

        for bien in donnees or []:
            if isinstance(bien, dict) and "id" in bien and "loyer" in bien:
                biens.setdefault(bien["id"], bien)

    return list(biens.values())


# 6. EXÉCUTION ASYNCHRONE DE L'AGENT

async def executer_agent(
    thread_id: str,
    question: str | None = None,
    approbation: bool | None = None,
    max_etapes: int = 8
):
    """
    Exécuter ou reprendre une conversation.

    Le thread_id permet de retrouver la conversation.
    La mémoire SQLite conserve son état entre les exécutions.
    """

    if approbation is None and not question:
        return {
            "statut": "erreur",
            "message": "Une question est nécessaire pour démarrer."
        }

    configuration = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": max_etapes
    }

    try:
        # Ouvrir la connexion au serveur MCP.
        async with MCPAdapter(URL_SERVEUR_MCP) as adapter:

            # Récupérer les outils immobiliers du serveur MCP.
            outils = await adapter.list_tools()

            # Ajouter les outils de gestion des visites.
            outils.extend([
                rechercher_creneaux_visite,
                reserver_visite_avec_validation,
                modifier_visite_avec_validation,
                annuler_visite_avec_validation,
                rechercher_rendez_vous_visite,
                envoyer_reponse_avec_validation
            ])

            # Ouvrir la mémoire persistante SQLite.
            CHEMIN_MEMOIRE.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            async with AsyncSqliteSaver.from_conn_string(
                str(CHEMIN_MEMOIRE)
            ) as memoire:

                # Préparer les tables de sauvegarde.
                await memoire.setup()

                # Construire le graphe avec cette mémoire.
                agent = construire_agent(memoire, outils)

                # Démarrer une nouvelle question ou reprendre
                # une validation humaine en attente.
                if approbation is None:

                    resultat = await agent.ainvoke(
                        {
                            "messages": [
                                HumanMessage(content=question)
                            ]
                        },
                        config=configuration
                    )

                else:

                    resultat = await agent.ainvoke(
                        Command(
                            resume={"approuve": approbation}
                        ),
                        config=configuration
                    )

                # Récupérer l'état actuel de la conversation.
                etat = await agent.aget_state(configuration)

                # Vérifier si une validation humaine est nécessaire.
                if etat.interrupts:
                    return {
                        "statut": "validation_requise",
                        "demande": etat.interrupts[0].value
                    }

                return {
                    "statut": "termine",
                    "reponse": resultat["messages"][-1].content,
                    "biens": extraire_biens_trouves(resultat["messages"])
                }

    except GraphRecursionError:
        return {
            "statut": "erreur",
            "message": (
                "La recherche a dépassé le nombre "
                "maximum d'étapes autorisées."
            )
        }

    except Exception as erreur:
        print(f"Erreur technique : {erreur}")

        return {
            "statut": "erreur",
            "message": "Une erreur technique est survenue."
        }
