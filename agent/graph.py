
import asyncio
from langgraph.types import Command
from langgraph.checkpoint.memory import InMemorySaver
from agent.outils_calendar import reserver_visite_avec_validation

from langchain_core.messages import SystemMessage, HumanMessage
from langchain.mcp import MCPAdapter

from langgraph.graph import START, END, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.errors import GraphRecursionError

from agent.modele import obtenir_modele


# 1. ADRESSE DE NOTRE SERVEUR MCP

URL_SERVEUR_MCP = "http://127.0.0.1:8000/mcp"


# 2. RÉCUPÉRATION DES OUTILS DEPUIS MCP

async def charger_outils_mcp():
    """
    Se connecter au serveur MCP et récupérer ses outils.
    """
    async with MCPAdapter(URL_SERVEUR_MCP) as adapter:
        outils = await adapter.list_tools()
        return outils


# Récupérer les outils au démarrage de l'agent
OUTILS = asyncio.run(charger_outils_mcp())

# Ajouter l'outil de réservation avec validation humaine
OUTILS.append(reserver_visite_avec_validation)


# 3. CONNEXION DU MODÈLE AUX OUTILS MCP

modele = obtenir_modele().bind_tools(OUTILS)


# 4. INSTRUCTIONS DE L'AGENT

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
"""


# 5. FONCTION QUI APPELLE GROQ

def appeler_modele(etat: MessagesState):
    """Envoyer les messages au modèle Groq."""

    messages = [
        SystemMessage(content=INSTRUCTIONS)
    ] + etat["messages"]

    reponse = modele.invoke(messages)

    return {"messages": [reponse]}


# 6. CONSTRUCTION DU GRAPHE LANGGRAPH

graphe = StateGraph(MessagesState)

graphe.add_node("agent", appeler_modele)

graphe.add_node("outils", ToolNode(OUTILS))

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


# 7. COMPILATION DE L'AGENT

# Conserver l'état du graphe pour permettre sa reprise
memoire = InMemorySaver()

agent = graphe.compile(checkpointer=memoire)


# 8. FONCTION D'EXÉCUTION



def executer_agent(
    question: str,
    thread_id: str = "conversation-1",
    approbation: bool | None = None,
    max_etapes: int = 8
):
    try:
        configuration = {
            "configurable": {"thread_id": thread_id},
            "recursion_limit": max_etapes
        }

        if approbation is None:
            resultat = asyncio.run(
                agent.ainvoke(
                    {"messages": [HumanMessage(content=question)]},
                    config=configuration
                )
            )
        else:
            resultat = asyncio.run(
                agent.ainvoke(
                    Command(resume={"approuve": approbation}),
                    config=configuration
                )
            )

        # Vérifier si le graphe est en pause
        etat = agent.get_state(configuration)

        if etat.interrupts:
            return {
                "statut": "validation_requise",
                "demande": etat.interrupts[0].value
            }

        return {
            "statut": "termine",
            "reponse": resultat["messages"][-1].content
        }

    except GraphRecursionError:
        return {
            "statut": "erreur",
            "message": "La recherche a dépassé le nombre maximum d'étapes."
        }

    except Exception as erreur:
        print(f"Erreur technique : {erreur}")
        return {
            "statut": "erreur",
            "message": "Une erreur technique est survenue."
        }
