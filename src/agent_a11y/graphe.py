from typing import Required, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from agent_a11y.audit import regrouper, run_audit
from agent_a11y.interpretation import (
    TAILLE_LOT,
    construire_messages,
    controler,
    creer_modele,
)
from agent_a11y.modeles import cle_diagnostic
from agent_a11y.rapport import ecrire_rapport


class Etat(TypedDict, total=False):
    url: Required[str]  # seule clé fournie au départ : toujours présente
    contexte: dict  # titre et h1 de la page, pour aider le LLM
    problemes: list[dict]  # sortie de regrouper()
    diagnostics: list[dict]  # sortie du LLM
    decisions: dict[str, bool]  # cle_diagnostic -> approuvé ? (validation humaine)
    rapport: str  # rapport Markdown final


def auditer(etat: Etat) -> dict:
    """Code : axe-core détecte les erreurs, regrouper() les relie aux fiches RGAA."""
    resultat = run_audit(etat["url"])
    problemes = regrouper(resultat.violations)
    return {
        "contexte": resultat.contexte,
        "problemes": [probleme.model_dump() for probleme in problemes],
    }


def interpreter(etat: Etat) -> dict:
    """LLM : explique chaque problème détecté par axe et propose un correctif."""
    modele = creer_modele()
    problemes = etat["problemes"]
    diagnostics = []
    # Par lots, pour limiter la taille du contexte envoyé au LLM
    for debut in range(0, len(problemes), TAILLE_LOT):
        lot = problemes[debut : debut + TAILLE_LOT]
        sortie = modele.invoke(construire_messages(lot, etat.get("contexte", {})))
        diagnostics.extend(controler(sortie.diagnostics, lot))
    return {"diagnostics": [diagnostic.model_dump() for diagnostic in diagnostics]}


def valider(etat: Etat) -> dict:
    """Humain : le graphe se met en pause jusqu'à ce que chaque correctif soit jugé.

    Attention : à la reprise, ce nœud est ré-exécuté depuis le début.
    Rien avant interrupt() ne doit donc avoir d'effet de bord.
    """
    html_avant = {cle_diagnostic(p): p["html"] for p in etat["problemes"]}
    propositions = [
        {
            "cle": cle_diagnostic(d),
            "gravite": d["gravite"],
            "explication": d["explication"],
            "avant": html_avant[cle_diagnostic(d)],
            "apres": d["html_corrige"],
        }
        for d in etat["diagnostics"]
    ]
    # Pause. À la reprise, `decisions` vaut ce qui est passé dans Command(resume=...)
    decisions = interrupt(propositions)
    return {"decisions": decisions}


def rapporter(etat: Etat) -> dict:
    """Code : met en forme le rapport Markdown."""
    return {"rapport": ecrire_rapport(etat)}


def router_apres_audit(etat: Etat) -> str:
    """Aucun problème détecté : inutile d'appeler le LLM, on passe au rapport."""
    if not etat.get("problemes"):
        return "rapporter"
    return "interpreter"


def construire_graphe():
    constructeur = StateGraph(Etat)
    constructeur.add_node("auditer", auditer)
    constructeur.add_node("interpreter", interpreter)
    constructeur.add_node("valider", valider)
    constructeur.add_node("rapporter", rapporter)

    constructeur.add_edge(START, "auditer")
    constructeur.add_conditional_edges("auditer", router_apres_audit, ["rapporter", "interpreter"])
    constructeur.add_edge("interpreter", "valider")
    constructeur.add_edge("valider", "rapporter")
    constructeur.add_edge("rapporter", END)

    # Le checkpointer sauvegarde l'état à chaque étape : indispensable pour interrupt()
    return constructeur.compile(checkpointer=InMemorySaver())
