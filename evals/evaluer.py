"""Compare les erreurs trouvées par axe-core avec pages_test/attendus.json.

Usage : uv run python evals/evaluer.py
"""

import json
from pathlib import Path

from agent_a11y.audit import run_audit

PAGES = Path(__file__).parents[1] / "pages_test"


def main() -> None:
    attendus = json.loads((PAGES / "attendus.json").read_text(encoding="utf-8"))
    total_attendus = total_trouves = 0
    for nom, erreurs in attendus.items():
        url = (PAGES / nom).resolve().as_uri()
        trouves = {(r.id, cible) for r in run_audit(url).violations for cible in r.targets}
        attendu = {(e["regle"], e["cible"]) for e in erreurs}
        total_attendus += len(attendu)
        total_trouves += len(attendu & trouves)
        print(f"\n{nom} : {len(attendu & trouves)}/{len(attendu)} retrouvées")
        print("  manquantes (faux négatifs) :", sorted(attendu - trouves) or "aucune")
        print("  en trop (faux positifs)    :", sorted(trouves - attendu) or "aucune")
    print(f"\nTotal : {total_trouves}/{total_attendus} erreurs attendues retrouvées par axe-core")


if __name__ == "__main__":
    main()
