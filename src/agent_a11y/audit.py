"""De la page web aux problèmes : axe-core détecte les erreurs, puis chacune est reliée à sa fiche RGAA."""

import json
from dataclasses import dataclass, field
from pathlib import Path

from playwright.sync_api import sync_playwright

from agent_a11y.modeles import Problem

REGLES = ["image-alt", "color-contrast", "label", "html-has-lang", "link-name"]

RACINE_PROJET = Path(__file__).parents[2].resolve()
# Chemins absolus : le code fonctionne quel que soit le dossier d'où on le lance
AXE_JS = RACINE_PROJET / "node_modules" / "axe-core" / "axe.min.js"
CRITERES_RGAA = json.loads((RACINE_PROJET / "rgaa" / "criteres.json").read_text())
FICHES_PAR_REGLE = {fiche["regle_axe"]: fiche for fiche in CRITERES_RGAA}


@dataclass
class NoeudFautif:
    """Un élément de la page qui viole une règle."""

    cible: str  # sélecteur CSS, ex. "#photo-principale"
    html: str  # extrait HTML de l'élément
    resume: str  # ce qu'axe lui reproche précisément


@dataclass
class AuditResult:
    """Une règle axe violée, avec tous les éléments concernés."""

    id: str
    impact: str
    noeuds: list[NoeudFautif]

    @property
    def targets(self) -> list[str]:
        return [noeud.cible for noeud in self.noeuds]


@dataclass
class ResultatAudit:
    """Tout ce que l'audit capture : la suite du graphe ne rouvre pas la page."""

    violations: list[AuditResult]
    contexte: dict[str, str] = field(default_factory=dict)  # titre et h1


# --- 1. Audit de la page --------------------------------------------------------


def run_audit(url: str) -> ResultatAudit:
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        page = navigateur.new_page()
        page.goto(url)
        page.add_script_tag(path=str(AXE_JS))
        rapport_axe = page.evaluate(
            "async (regles) => await axe.run({runOnly: {type: 'rule', values: regles}})",
            REGLES,
        )
        contexte = lire_contexte(page)
        navigateur.close()
    return ResultatAudit(violations=lire_violations(rapport_axe), contexte=contexte)


def lire_violations(rapport_axe: dict) -> list[AuditResult]:
    violations = []
    for violation in rapport_axe["violations"]:
        noeuds = [
            NoeudFautif(cible=noeud["target"][0], html=noeud["html"], resume=noeud["failureSummary"])
            for noeud in violation["nodes"]
        ]
        violations.append(AuditResult(id=violation["id"], impact=violation["impact"], noeuds=noeuds))
    return violations


def lire_contexte(page) -> dict[str, str]:
    """Le titre et le h1 aident le LLM, par exemple pour écrire un alt pertinent."""
    h1 = page.locator("h1").first
    return {
        "titre": page.title(),
        "h1": h1.inner_text() if h1.count() else "",
    }


# --- 2. Une erreur par élément, reliée à sa fiche RGAA ------------------------


def regrouper(violations: list[AuditResult]) -> list[Problem]:
    problemes = []
    for violation in violations:
        fiche = FICHES_PAR_REGLE.get(violation.id)
        if not fiche:
            continue  # règle sans fiche RGAA : impossible à expliquer, on l'ignore
        for noeud in violation.noeuds:
            problemes.append(
                Problem(
                    regle=violation.id,
                    critere=fiche["critere"],
                    cible=noeud.cible,
                    html=noeud.html,
                    resume_axe=noeud.resume,
                    fiche=fiche,
                )
            )
    return problemes
