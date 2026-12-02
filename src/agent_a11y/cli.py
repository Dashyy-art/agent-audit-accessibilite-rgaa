"""Point d'entrée : audite une page, demande la validation humaine, écrit le rapport.

Usage :
    uv run agent-a11y pages_test/page1_boutique.html
    uv run agent-a11y pages_test/page1_boutique.html --tout-approuver
    uv run agent-a11y --schema
"""

import argparse
import uuid
from pathlib import Path

from dotenv import load_dotenv
from langgraph.types import Command

from agent_a11y.graphe import construire_graphe

DOSSIER_SORTIES = Path("sorties")


def main() -> None:
    load_dotenv()
    args = lire_arguments()
    graphe = construire_graphe()

    if args.schema:
        print(graphe.get_graph().draw_mermaid())
        return

    est_url_web = args.page.startswith("http")
    url = args.page if est_url_web else Path(args.page).resolve().as_uri()
    rapport = auditer(graphe, url, args.tout_approuver)

    nom = "page_web" if est_url_web else Path(args.page).stem
    enregistrer(rapport, nom)


def lire_arguments() -> argparse.Namespace:
    parseur = argparse.ArgumentParser(description="Audit d'accessibilité (RGAA) assisté par un LLM.")
    parseur.add_argument("page", nargs="?", help="chemin d'un fichier HTML ou URL http(s)")
    parseur.add_argument("--tout-approuver", action="store_true", help="approuve tous les correctifs (démo, evals)")
    parseur.add_argument("--schema", action="store_true", help="affiche le graphe au format Mermaid et quitte")
    args = parseur.parse_args()
    if not args.page and not args.schema:
        parseur.error("indique une page à auditer")
    return args


def auditer(graphe, url: str, tout_approuver: bool) -> str:
    """Lance le graphe ; à chaque pause dans `valider`, recueille les décisions et reprend."""
    # Un thread_id par audit : c'est la clé qui permet de reprendre après la pause
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    print(f"Audit de {url} (axe-core puis LLM, patience)…")
    resultat = graphe.invoke({"url": url}, config)
    while "__interrupt__" in resultat:
        propositions = resultat["__interrupt__"][0].value
        decisions = demander_decisions(propositions, tout_approuver)
        resultat = graphe.invoke(Command(resume=decisions), config)
    return resultat["rapport"]


def demander_decisions(propositions: list[dict], tout_approuver: bool) -> dict[str, bool]:
    decisions = {}
    for numero, p in enumerate(propositions, start=1):
        print(f"\n─── Correctif {numero}/{len(propositions)} : {p['cle']} [{p['gravite']}]")
        print(f"Pourquoi : {p['explication']}")
        print(f"Avant    : {p['avant'].strip()}")
        print(f"Après    : {p['apres'].strip()}")
        if tout_approuver:
            print("→ approuvé automatiquement")
            decisions[p["cle"]] = True
        else:
            decisions[p["cle"]] = demander_oui_non("Appliquer ce correctif ? [o/n] ")
    return decisions


def demander_oui_non(question: str) -> bool:
    reponse = ""
    while reponse not in ("o", "n"):
        reponse = input(question).strip().lower()
    return reponse == "o"


def enregistrer(rapport: str, nom: str) -> None:
    DOSSIER_SORTIES.mkdir(exist_ok=True)
    chemin = DOSSIER_SORTIES / f"{nom}_rapport.md"
    chemin.write_text(rapport, encoding="utf-8")
    print(f"\nRapport écrit dans {chemin}")


if __name__ == "__main__":
    main()
