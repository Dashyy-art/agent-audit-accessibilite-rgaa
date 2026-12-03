# Agent d'audit d'accessibilité (RGAA)

Un agent **LangGraph** qui audite une page web, explique chaque erreur d'accessibilité selon le
**RGAA** (référentiel français) et propose un correctif. **Aucun correctif n'est retenu sans
validation humaine.**

> **Principe :** l'outil détecte, le LLM explique, l'humain décide.
> axe-core trouve les erreurs de façon fiable ; le LLM ne cherche pas d'erreurs (il en inventerait),
> il explique celles qu'on lui donne et propose une correction.

## Démo

```text
$ uv run agent-a11y pages_test/page1_boutique.html
Audit de file:///…/page1_boutique.html (axe-core puis LLM, patience)…

─── Correctif 2/4 : #photo-principale (critère 1.1) [bloquante]
Pourquoi : L'image ne possède pas d'alternative textuelle, son contenu est inaccessible aux lecteurs d'écran.
Avant    : <img id="photo-principale" src="images/sac-face.jpg" width="400" height="400">
Après    : <img id="photo-principale" src="images/sac-face.jpg" width="400" height="400" alt="Sac à dos 30L, vue de face">
Appliquer ce correctif ? [o/n] o
…
Rapport écrit dans sorties/page1_boutique_rapport.md
```

Exemple de rapport produit : [docs/exemple_rapport.md](docs/exemple_rapport.md).

## Architecture

![Quatre étapes : auditer (code, Playwright et axe-core), interpreter (LLM, explication et correctif), valider (humain, pause et décision oui ou non), rapporter (code, rapport Markdown). Si l'audit ne trouve aucun problème, l'agent passe directement au rapport.](docs/architecture.svg)

| Nœud | Type | Rôle |
| --- | --- | --- |
| `auditer` | Code | Ouvre la page (Playwright), lance axe-core, relie chaque erreur à sa fiche RGAA |
| `interpreter` | LLM | Explique l'impact et propose l'élément corrigé (sortie structurée Pydantic) |
| `valider` | Humain | `interrupt()` met le graphe en pause ; il reprend avec les décisions (`Command(resume=...)`) |
| `rapporter` | Code | Rapport Markdown : avant / après, gravité, décision |

Le code reste maître à chaque frontière :

- **Avant le LLM** : axe-core fournit la liste des erreurs, l'extrait HTML fautif et le contexte de la page.
- **Après le LLM** : `controler()` rejette les diagnostics sur des éléments inventés ou en double,
  et réécrit le numéro de critère depuis la fiche RGAA (le modèle renvoyait parfois `"RGAA 3.2"` au lieu de `"3.2"`).
- **Contenu de la page** : balisé comme *donnée* dans le prompt, jamais comme instruction
  (la page de test `page3_piege.html` contient une tentative d'injection).

## Lancer le projet

Prérequis : Python 3.13, [uv](https://docs.astral.sh/uv/), Node.js, [Ollama](https://ollama.com).

```bash
uv sync
uv run playwright install chromium
npm install                     # axe-core
ollama pull qwen3:8b
cp .env.example .env            # choix du modèle (MODELE_LLM)

uv run agent-a11y pages_test/page1_boutique.html          # validation interactive o/n
uv run agent-a11y pages_test/page1_boutique.html --tout-approuver
uv run agent-a11y --schema                                # graphe au format Mermaid
uv run pytest                                             # tests, sans navigateur ni LLM
uv run python evals/evaluer.py                            # axe-core vs erreurs attendues
```

## Structure

```text
src/agent_a11y/
├─ audit.py           # Playwright + axe-core, puis chaque erreur reliée à sa fiche RGAA
├─ modeles.py         # modèles Pydantic (Problem, Diagnostic)
├─ interpretation.py  # LLM : prompt, sortie structurée, contrôle de la sortie
├─ graphe.py          # le graphe LangGraph
├─ rapport.py         # mise en forme Markdown
└─ cli.py             # point d'entrée, boucle de validation humaine
pages_test/           # 3 pages aux erreurs connues + attendus.json
tests/                # tests unitaires et test du graphe complet (pause + reprise)
```

## Évaluation

Les 3 pages de `pages_test/` contiennent **12 erreurs volontaires**, listées dans
`attendus.json`, ainsi que des éléments corrects pour mesurer les faux positifs.
axe-core retrouve les 12, sans faux positif. Le LLM produit un diagnostic pour chacune.

## Limites connues

- **5 règles seulement** (images, contraste, étiquettes, langue, liens) : un audit RGAA complet en compte 106.
- **Modèle local de 8 milliards de paramètres** : il ne voit pas les images et extrapole parfois
  le texte alternatif, ou supprime une icône au lieu d'ajouter un `aria-label`. C'est précisément
  pourquoi chaque correctif passe par la validation humaine.
- Les correctifs sont proposés dans le rapport, **pas appliqués** à la page.
- Avec `qwen3.5:9b` sous Ollama 0.30, désactiver le raisonnement désactive aussi la contrainte
  de format JSON : d'où le choix de `qwen3:8b`.

## Pistes d'amélioration

- Appliquer les correctifs approuvés dans le DOM, puis **relancer axe-core** pour vérifier qu'ils
  corrigent l'erreur sans en créer de nouvelle.
- Évaluation automatisée de la qualité des correctifs, sur un jeu de pages plus large.
- Observabilité (Langfuse) : prompts, latence, coût par audit.
- API (FastAPI) et checkpointer PostgreSQL pour reprendre un audit après redémarrage.
