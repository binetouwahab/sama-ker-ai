
from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from langgraph.graph import START, END, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from agent.modele import obtenir_modele
from agent.outils import (
    rechercher_biens as rechercher_biens_db,
    detail_bien as detail_bien_db
)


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


OUTILS = [rechercher_biens, detail_bien]

modele = obtenir_modele().bind_tools(OUTILS)


INSTRUCTIONS = """
Tu es Sama Kër AI, un assistant immobilier spécialisé au Sénégal.

Ton rôle est d'aider les clients à trouver des logements.

Règles :
- Utilise les outils immobiliers pour rechercher les logements.
- Ne fabrique jamais de logements ni de prix.
- Présente les loyers en FCFA par mois.
- Ne propose que les logements disponibles.
- Si aucun logement ne correspond, dis-le clairement.
- Si les critères sont insuffisants, demande une précision.
- Réponds toujours en français simple et naturel.
"""


def appeler_modele(etat: MessagesState):
    messages = [
        SystemMessage(content=INSTRUCTIONS)
    ] + etat["messages"]

    reponse = modele.invoke(messages)

    return {"messages": [reponse]}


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

agent = graphe.compile()

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from langgraph.graph import START, END, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from agent.modele import obtenir_modele
from agent.outils import (
    rechercher_biens as rechercher_biens_db,
    detail_bien as detail_bien_db
)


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


OUTILS = [rechercher_biens, detail_bien]

modele = obtenir_modele().bind_tools(OUTILS)


INSTRUCTIONS = """
Tu es Sama Kër AI, un assistant immobilier spécialisé au Sénégal.

Ton rôle est d'aider les clients à trouver des logements.

Règles :
- Utilise les outils immobiliers pour rechercher les logements.
- Ne fabrique jamais de logements ni de prix.
- Présente les loyers en FCFA par mois.
- Ne propose que les logements disponibles.
- Si aucun logement ne correspond, dis-le clairement.
- Si les critères sont insuffisants, demande une précision.
- Réponds toujours en français simple et naturel.
"""


def appeler_modele(etat: MessagesState):
    messages = [
        SystemMessage(content=INSTRUCTIONS)
    ] + etat["messages"]

    reponse = modele.invoke(messages)

    return {"messages": [reponse]}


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

agent = graphe.compile()
