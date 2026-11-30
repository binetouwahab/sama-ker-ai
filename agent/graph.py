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



@tool   #rend la fonction utilisable par l'agent IA
def rechercher_biens(
    type_bien: str | None = None,
    quartier: str | None = None,
    loyer_max: int | None = None,
    nombre_pieces: int | None = None
) -> str:
    """
    Rechercher les logements disponibles dans le catalogue immobilier.

    Utiliser cet outil dès que le client donne au moins un critère :
    type de bien, quartier, budget maximum ou nombre de pièces.

    Les critères non précisés doivent rester à None.
    Ne jamais demander au client de compléter les critères manquants.

    Exemples :
    - Recherche dans les Almadies : quartier="Almadies"
    - Budget maximum de 300000 FCFA : loyer_max=300000
    - Appartement à Mermoz : type_bien="appartement", quartier="Mermoz"
    """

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


@tool  #rend la fonction utilisable par l'agent IA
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



# 6. FONCTION QUI APPELLE GROQ


def appeler_modele(etat: MessagesState):
    """Envoyer les messages au modèle Groq."""
    messages = [
        SystemMessage(content=INSTRUCTIONS)
    ] + etat["messages"]

    reponse = modele.invoke(messages)

    return {"messages": [reponse]}



# 7. CONSTRUCTION DU GRAPHE LANGGRAPH


graphe = StateGraph(MessagesState)

# Ajouter le nœud qui appelle GROQ
graphe.add_node("agent", appeler_modele)

# Ajouter le nœud qui exécute les outils
graphe.add_node("outils", ToolNode(OUTILS))

# Définir le point de départ
graphe.add_edge(START, "agent")

# Décider si GROQ doit appeler un outil ou terminer
graphe.add_conditional_edges(
    "agent",
    tools_condition,
    {
        "tools": "outils",
        END: END
    }
)

# Après l'exécution d'un outil, retourner vers GROQ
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

