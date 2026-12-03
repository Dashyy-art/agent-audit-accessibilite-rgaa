# Rapport d'accessibilité : Sac à dos Randonnée 30L - Boutique Plein Air

- **Page :** `pages_test/page1_boutique.html`
- **Date :** 2026-12-01
- **Règles vérifiées :** image-alt, color-contrast, label, html-has-lang, link-name
- **Problèmes détectés (axe-core) :** 4
- **Correctifs proposés (LLM) :** 4
- **Correctifs approuvés :** 3 / 4

##  `#prix-barre` : critère RGAA 3.2

**Gravité :** elevee · **Confiance du modèle :** 90% · **Décision :**  approuvé

Le texte '#prix-barre' a un contraste insuffisant avec son arrière-plan, ce qui rend le texte difficile à lire pour les personnes ayant une déficience visuelle.

**Avant**
```html
<span id="prix-barre" class="prix-barre">69,90 €</span>
```
**Correctif proposé**
```html
<span id="prix-barre" class="prix-barre" style="color: #000000; background-color: #FFFFFF;">69,90 €</span>
```

##  `#photo-principale` : critère RGAA 1.1

**Gravité :** bloquante · **Confiance du modèle :** 80% · **Décision :**  approuvé

L'image '#photo-principale' n'a pas de texte alternatif, ce qui rend impossible son interprétation par les lecteurs d'écran.

**Avant**
```html
<img id="photo-principale" src="images/sac-face.jpg" width="400" height="400">
```
**Correctif proposé**
```html
<img id="photo-principale" src="images/sac-face.jpg" width="400" height="400" alt="Sac à dos 30L en face, avec des compartiments et un logo visible">
```

##  `#vignette-2` : critère RGAA 1.1

**Gravité :** bloquante · **Confiance du modèle :** 80% · **Décision :**  approuvé

L'image '#vignette-2' n'a pas de texte alternatif, ce qui rend impossible son interprétation par les lecteurs d'écran.

**Avant**
```html
<img id="vignette-2" src="images/sac-cote.jpg">
```
**Correctif proposé**
```html
<img id="vignette-2" src="images/sac-cote.jpg" alt="Vue de côté d'un sac à dos 30L, avec compartiments et fermeture">
```

##  `#lien-panier` : critère RGAA 6.2

**Gravité :** elevee · **Confiance du modèle :** 90% · **Décision :**  refusé

Le lien '#lien-panier' ne contient pas de texte accessible, ce qui rend impossible son interprétation par les lecteurs d'écran.

**Avant**
```html
<a href="/panier" id="lien-panier">
      <svg width="24" height="24" aria-hidden="true"><rect x="2" y="6" width="20" height="14"></rect></svg>
    </a>
```
**Correctif proposé**
```html
<a href="/panier" id="lien-panier">Panier</a>
```
