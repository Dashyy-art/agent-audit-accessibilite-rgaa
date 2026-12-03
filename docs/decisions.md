# Décisions techniques

## axe-core détecte, le LLM explique
Le LLM ne cherche pas les erreurs : il en inventerait et en oublierait. axe-core est déterministe
et reconnu. Le LLM ne travaille que sur la liste fournie, avec l'extrait HTML et la fiche RGAA.

## LangGraph plutôt qu'une boucle d'agent libre
Le processus a des étapes imposées (audit, interprétation, validation humaine, rapport).
Le graphe garantit cet ordre et la validation humaine par sa structure, au lieu de la laisser
au choix du modèle. LangGraph fournit aussi `interrupt` et la reprise grâce au checkpointer.

## Sortie structurée contrainte (`method="json_schema"`)
Sans contrainte, le modèle répondait en Markdown et le parsing échouait. Avec `json_schema`,
Ollama contraint la génération au schéma Pydantic `Diagnostics`.

## Le code contrôle la sortie du LLM
`controler()` rejette les diagnostics sur des cibles absentes de l'audit et les doublons, et
réécrit le critère depuis la fiche RGAA. Constaté : le modèle renvoyait `"RGAA 3.2"` au lieu de `"3.2"`.

## Modèle : qwen3:8b en local (Ollama)
Gratuit et local, donc aucune donnée envoyée à l'extérieur. `qwen3.5:9b` a été écarté :
sous Ollama 0.30, sans raisonnement il ignore la contrainte de format ; avec raisonnement,
la réponse revenait vide après plus de 4 minutes.

## Clé d'un problème : cible + critère
Un même élément peut violer deux règles (un lien vide et peu contrasté) : la cible seule
ne suffit pas à identifier une décision.

## Référentiel
RGAA 4.1 : critères 1.1 (images), 3.2 (contraste), 6.2 (liens), 8.3 (langue), 11.1 (étiquettes).
