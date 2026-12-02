"""Mise en forme du rapport Markdown (aucune logique métier ici)."""

from datetime import date

from agent_a11y.audit import REGLES
from agent_a11y.modeles import cle_diagnostic

ICONES_GRAVITE = {"bloquante": "!!!!", "elevee": "!!!", "moyenne": "!!", "faible": "!"}


def ecrire_rapport(etat: dict) -> str:
    problemes = etat.get("problemes", [])
    diagnostics = etat.get("diagnostics", [])
    decisions = etat.get("decisions", {})

    rapport = entete(etat, problemes, diagnostics, decisions)
    if not problemes:
        return rapport + "\nAucune erreur détectée sur les règles vérifiées.\n"

    html_avant = {cle_diagnostic(p): p["html"] for p in problemes}
    for d in diagnostics:
        rapport += section_diagnostic(d, html_avant, decisions)
    return rapport + section_oublies(problemes, diagnostics)


def entete(etat: dict, problemes: list, diagnostics: list, decisions: dict) -> str:
    titre = etat.get("contexte", {}).get("titre") or etat["url"]
    approuves = sum(1 for d in diagnostics if decisions.get(cle_diagnostic(d)))
    return f"""# Rapport d'accessibilité : {titre}

- **Page :** `{etat["url"]}`
- **Date :** {date.today().isoformat()}
- **Règles vérifiées :** {", ".join(REGLES)}
- **Problèmes détectés (axe-core) :** {len(problemes)}
- **Correctifs proposés (LLM) :** {len(diagnostics)}
- **Correctifs approuvés :** {approuves} / {len(diagnostics)}
"""


def section_diagnostic(d: dict, html_avant: dict, decisions: dict) -> str:
    cle = cle_diagnostic(d)
    icone = ICONES_GRAVITE.get(d["gravite"], "")
    decision = "approuvé" if decisions.get(cle) else "refusé"
    return f"""
## {icone} `{d["cible"]}` : critère RGAA {d["critere"]}

**Gravité :** {d["gravite"]} · **Confiance du modèle :** {d["confiance"]:.0%} · **Décision :** {decision}

{d["explication"]}

**Avant**
```html
{html_avant.get(cle, "").strip()}
```
**Correctif proposé**
```html
{d["html_corrige"].strip()}
```
"""


def section_oublies(problemes: list, diagnostics: list) -> str:
    """Problèmes que le LLM n'a pas traités (leur diagnostic a été rejeté par controler())."""
    traites = {cle_diagnostic(d) for d in diagnostics}
    oublies = [p for p in problemes if cle_diagnostic(p) not in traites]
    if not oublies:
        return ""
    liste = "".join(f"- `{p['cible']}` : critère RGAA {p['critere']} ({p['regle']})\n" for p in oublies)
    return f"\n## Problèmes sans correctif proposé\n\n{liste}"
