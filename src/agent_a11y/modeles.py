from typing import Literal

from pydantic import BaseModel, Field


def cle_diagnostic(element: dict) -> str:
    """Identifiant unique d'un problème ou d'un diagnostic.
    Un même élément peut violer deux règles : la cible seule ne suffit pas."""
    return f"{element['cible']} (critère {element['critere']})"


class Problem(BaseModel):
    """Problème d'accessibilité identifié par l'audit : un par élément fautif."""

    regle: str  # règle axe (ex. "image-alt")
    critere: str  # critère RGAA (ex. "1.1")
    cible: str  # sélecteur CSS
    html: str  # extrait fautif de la page
    resume_axe: str  # ce qu'axe reproche précisément à l'élément
    fiche: dict  # fiche RGAA complète (pourquoi, comment corriger, exemple...)


class Diagnostic(BaseModel):
    cible: str
    critere: str
    gravite: Literal["bloquante", "elevee", "moyenne", "faible"]
    explication: str = Field(
        description="Impact pour l'utilisateur, en une ou deux phrases"
    )
    html_corrige: str = Field(
        description="L'élément complet corrigé, prêt à remplacer l'original"
    )
    confiance: float = Field(ge=0, le=1)


class Diagnostics(BaseModel):
    diagnostics: list[Diagnostic]
