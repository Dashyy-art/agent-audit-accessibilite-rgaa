"""Tests sans navigateur ni LLM : on remplace axe-core et le modèle par des faux."""

import pytest
from langgraph.types import Command

from agent_a11y import graphe
from agent_a11y.audit import AuditResult, NoeudFautif, ResultatAudit, regrouper
from agent_a11y.interpretation import controler, numero_critere
from agent_a11y.modeles import Diagnostic, Diagnostics
from agent_a11y.rapport import ecrire_rapport

IMG = NoeudFautif("#photo", '<img id="photo" src="sac.jpg">', "Element does not have an alt attribute")
LIEN = NoeudFautif("#panier", '<a id="panier" href="/panier"></a>', "Element does not have text")
VIOLATIONS = [
    AuditResult("image-alt", "critical", [IMG]),
    AuditResult("link-name", "serious", [LIEN]),
]


def diagnostic(cible: str, critere: str) -> Diagnostic:
    return Diagnostic(
        cible=cible,
        critere=critere,
        gravite="elevee",
        explication="...",
        html_corrige=f'<x id="{cible[1:]}">corrigé</x>',
        confiance=0.9,
    )


# --- Fonctions pures ---------------------------------------------------------


def test_regrouper_relie_chaque_noeud_a_sa_fiche_rgaa():
    problemes = regrouper(VIOLATIONS)
    assert [(p.cible, p.critere) for p in problemes] == [("#photo", "1.1"), ("#panier", "6.2")]
    assert problemes[0].html == IMG.html


@pytest.mark.parametrize("texte", ["3.2", "RGAA 3.2", "critère 3.2"])
def test_numero_critere_normalise(texte):
    assert numero_critere(texte) == "3.2"


def test_controler_rejette_les_cibles_inventees_et_les_doublons():
    lot = [p.model_dump() for p in regrouper(VIOLATIONS)]
    sortie = [
        diagnostic("#photo", "RGAA 1.1"),  # gardé, critère normalisé
        diagnostic("#photo", "1.1"),  # doublon
        diagnostic("#invente", "1.1"),  # cible absente de l'audit
    ]
    gardes = controler(sortie, lot)
    assert [(d.cible, d.critere) for d in gardes] == [("#photo", "1.1")]


def test_router_saute_le_llm_sans_probleme():
    assert graphe.router_apres_audit({"url": "x", "problemes": []}) == "rapporter"
    assert graphe.router_apres_audit({"url": "x", "problemes": [{"cible": "#a"}]}) == "interpreter"


def test_rapport_sans_probleme():
    rapport = ecrire_rapport({"url": "file:///ok.html", "problemes": []})
    assert "Aucune erreur détectée" in rapport


# --- Graphe complet, avec pause et reprise -----------------------------------


class FauxModele:
    """Renvoie un diagnostic par problème reçu, comme le ferait le LLM."""

    def invoke(self, messages):
        texte = messages[-1].content
        return Diagnostics(
            diagnostics=[d for d in (diagnostic("#photo", "1.1"), diagnostic("#panier", "6.2")) if d.cible in texte]
        )


@pytest.fixture
def faux_outils(monkeypatch):
    monkeypatch.setattr(graphe, "run_audit", lambda url: ResultatAudit(VIOLATIONS, {"titre": "Test"}))
    monkeypatch.setattr(graphe, "creer_modele", lambda: FauxModele())


def test_graphe_pause_puis_reprend_avec_les_decisions(faux_outils):
    app = graphe.construire_graphe()
    config = {"configurable": {"thread_id": "test"}}

    resultat = app.invoke({"url": "file:///page.html"}, config)

    # 1. Le graphe s'est arrêté dans `valider`, avec les 2 propositions
    assert "__interrupt__" in resultat
    propositions = resultat["__interrupt__"][0].value
    assert [p["cle"] for p in propositions] == ["#photo (critère 1.1)", "#panier (critère 6.2)"]
    assert propositions[0]["avant"] == IMG.html

    # 2. L'humain approuve l'image et refuse le lien : le graphe reprend jusqu'au bout
    decisions = {"#photo (critère 1.1)": True, "#panier (critère 6.2)": False}
    resultat = app.invoke(Command(resume=decisions), config)

    assert resultat["decisions"] == decisions
    assert "**Correctifs approuvés :** 1 / 2" in resultat["rapport"]
    assert "**Décision :** refusé" in resultat["rapport"]
