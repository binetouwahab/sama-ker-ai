
from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from langgraph.graph import START, END, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from agent.modele import obtenir_modele
from agent.outils import (
    rechercher_biens as rechercher_biens_db,
    detail_bien as detail_bien_db
)



# 1. OUTIL DE RECHERCHE IMMOBILIÈRE


@tool
def rechercher_biens(
    type_bien: str = None,
    quartier: str = None,
    loyer_max: int = None,
    nombre_pieces: int = None
) -> str:
    """Rechercher les logements disponibles selon le type,
    le quartier, le loyer maximum et le nombre de pièces."""

    biens = rechercher_biens_db(
        type_bien=type_bien,
        quartier=quartier,
        loyer_max=loyer_max,
        nombre_pieces=nombre_pieces
    )

    if not biens:
        return "Aucun logement disponible ne correspond aux critères."

    resultats = []

    for bien in biens:
        resultats.append(
            f"ID : {bien[0]} | "
            f"Type : {bien[1]} | "
            f"Quartier : {bien[2]} | "
            f"Adresse : {bien[3]} | "
            f"Loyer mensuel : {bien[4]} FCFA | "
            f"Pièces : {bien[5]}"
        )

    return "\n".join(resultats)



# 2. OUTIL DE CONSULTATION DES DÉTAILS


@tool
def detail_bien(id_bien: int) -> str:
    """Consulter les informations détaillées d'un logement
    à partir de son identifiant."""

    bien = detail_bien_db(id_bien)

    if bien is None:
        return f"Aucun logement trouvé avec l'identifiant {id_bien}."

    return (
        f"ID : {bien[0]}\n"
        f"Type : {bien[1]}\n"
        f"Quartier : {bien[2]}\n"
        f"Adresse : {bien[3]}\n"
        f"Loyer mensuel : {bien[4]} FCFA\n"
        f"Nombre de pièces : {bien[5]}\n"
        f"Disponible : {'Oui' if bien[6] == 1 else 'Non'}"
    )



# 3. ENREGISTREMENT DES OUTILS


OUTILS = [
    rechercher_biens,
    detail_bien
]



# 4. CONNEXION DU MODÈLE AUX OUTILS


modele = obtenir_modele().bind_tools(OUTILS)



# 5. INSTRUCTIONS DE L'AGENT



INSTRUCTIONS = """
Tu es Sama Kër AI, un assistant immobilier spécialisé au Sénégal.

Ton rôle est d'aider les clients à trouver des logements
en consultant exclusivement le catalogue immobilier SQLite.

RÈGLES OBLIGATOIRES :

1. Dès que le client donne au moins un critère de recherche
   (quartier, type de bien, budget ou nombre de pièces),
   appelle immédiatement l'outil rechercher_biens.

2. Les autres critères sont facultatifs.
   Ne demande jamais un budget ou un type de bien
   si le client ne les a pas précisés.

3. Si le client demande les logements d'un quartier,
   recherche directement tous les logements disponibles
   dans ce quartier.

4. Si le client ne donne aucun critère de recherche,
   demande-lui ce qu'il recherche.

5. Utilise exclusivement les résultats retournés
   par les outils immobiliers.
   N'invente jamais de logement, d'adresse ou de prix.

6. Si aucun logement ne correspond aux critères,
   indique clairement qu'aucun logement n'a été trouvé.

7. Ne présente que les logements disponibles.

8. Présente les loyers en FCFA par mois.

9. Réponds toujours en français simple et naturel.

10. Après avoir reçu les résultats de l'outil,
    présente directement les logements au client.
"""




# 6. FONCTION QUI APPELLE GEMINI


def appeler_modele(etat: MessagesState):
    """Envoyer les messages au modèle Groq."""
    messages = [
        SystemMessage(content=INSTRUCTIONS)
    ] + etat["messages"]

    reponse = modele.invoke(messages)

    return {"messages": [reponse]}



# 7. CONSTRUCTION DU GRAPHE LANGGRAPH


graphe = StateGraph(MessagesState)

# Ajouter le nœud qui appelle Gemini
graphe.add_node("agent", appeler_modele)

# Ajouter le nœud qui exécute les outils
graphe.add_node("outils", ToolNode(OUTILS))

# Définir le point de départ
graphe.add_edge(START, "agent")

# Décider si Gemini doit appeler un outil ou terminer
graphe.add_conditional_edges(
    "agent",
    tools_condition,
    {
        "tools": "outils",
        END: END
    }
)

# Après l'exécution d'un outil, retourner vers Gemini
graphe.add_edge("outils", "agent")



# 8. COMPILATION DE L'AGENT

agent = graphe.compile()



from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError


def executer_agent(question: str, max_etapes: int = 8) -> str:
    """
    Exécuter l'agent avec une limite maximale d'étapes.
    """

    try:
        resultat = agent.invoke(
            {
                "messages": [
                    HumanMessage(content=question)
                ]
            },
            config={
                "recursion_limit": max_etapes
            }
        )

        return resultat["messages"][-1].content

    except GraphRecursionError:
        return (
            "La recherche a dépassé le nombre maximal "
            "d'étapes autorisées."
        )

    except Exception as erreur:
        if "429" in str(erreur) or "RESOURCE_EXHAUSTED" in str(erreur):
           return (
            "Le service Groq a atteint sa limite de requêtes. "
            "Veuillez réessayer ultérieurement."
        )

        return "Une erreur technique est survenue."

