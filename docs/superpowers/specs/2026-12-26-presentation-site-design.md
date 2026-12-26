# Page de présentation du produit (#26)

_2026-12-26 · spec · hébergement choisi avec l'utilisateur (option b), questions de contenu tranchées avec un sous-agent
web designer et rédacteur (autonomie accordée par l'utilisateur)_

## Besoin

Des futurs utilisateurs (investisseurs particuliers curieux, non professionnels) doivent comprendre Meridian en une
minute. Aucune page publique n'existe, et l'application est réservée à un usage local (D35). Le visiteur ne peut pas
encore l'essayer : la page le dit.

## Objectifs, non-objectifs, anti-objectifs

- **Objectifs :** faire comprendre la promesse (« Tout, au même instant. »), le geste (glisser sur l'en-tête), la lecture
  « connu au » et la règle des faits sans recommandation ; mener au dépôt GitHub.
- **Non-objectifs :** inscription, formulaire, analytique, démo en ligne, bouton « Ouvrir l'application » (viendra avec
  la démo, remplace un lien), vidéo, parler de la stack ou de l'apprentissage du développeur.
- **Anti-objectifs :** laisser croire que le produit est disponible ; afficher un chiffre de cours dont la
  redistribution n'est pas vérifiée ; une capture qui raconte une envolée ou une chute ; tout vocabulaire interdit de
  `docs/brand/voice.md`.

## Approches

| Où vit la page | Verdict |
|---|---|
| Route de l'application Angular | Écartée : la page serait aussi locale que l'application. |
| **Dossier `site/` statique, publié ensuite par GitHub Pages (retenue)** | Public sans exposer l'API, versionné avec le produit, aucune dépendance. |
| Artifact claude.ai | Écartée : privé par défaut, hors du dépôt. |

| Montrer le produit | Verdict |
|---|---|
| Vidéo ou GIF du glissé | Écartée pour cette livraison : poids et mouvement pour peu de gain ; le glissé s'explique par une capture et sa légende. |
| **Trois captures statiques de l'application réelle (retenue)** | Fidèle, légère, reproductible par script. |

| Langues | Verdict |
|---|---|
| **Deux pages statiques, `/` en français et `/en/` en anglais, `hreflang` et lien de langue (retenue)** | Pas de JavaScript. |
| Bascule JavaScript | Écartée : contenu absent sans script, moins bon à indexer. |

## Décisions de conception

```mermaid
flowchart LR
  App["Application locale (Angular, API)"] -- "capture.mjs : DevTools, 3 états × 2 thèmes × 2 langues" --> Img["site/assets/img/*.webp"]
  Brand["docs/brand : tokens, logo"] -- "copie vérifiée par test" --> Css["site/assets/site.css, logo/"]
  Fonts["Geist, Geist Mono (woff2, licence OFL)"] --> Css
  Img --> FR["site/index.html (FR)"]
  Img --> EN["site/en/index.html (EN)"]
  Css --> FR
  Css --> EN
  FR -- "hreflang" --- EN
  FR -- "lien" --> Repo["github.com/yvans30/meridian"]
```

- **Contenu :** 6 écrans (en-tête, hero, grille, période, « connu au », faits et sources, état du projet et pied de
  page), textes FR et EN écrits dans le ton de `voice.md`. Pas de bouton « Ouvrir l'application » : un bouton grisé
  laisse croire à un produit presque prêt. La phrase « Pas de version en ligne pour l'instant. » reste visible dès le
  hero.
- **Captures :** AAPL, vue mensuelle, 12 colonnes, fenêtre de 1440 px, interface réelle. (1) grille ; (2) trois colonnes
  glissées et panneau ouvert ; (3) « Connu au » réglé sur une date passée. Chaque capture existe en sombre et en clair,
  en FR et en EN, servie par `<picture>` selon `prefers-color-scheme`. Aucune légende ne commente un chiffre.
- **Licence des cours (choix de prudence, à lever seulement après vérification) :** le dépôt est public, et je n'ai pas
  vérifié si les conditions de Massive autorisent à afficher des cours dans des captures publiques. Les captures
  masquent donc les groupes Performance et Marché et les lignes issues des cours dans le panneau ; elles montrent les
  fondamentaux (SEC) et la macro (FRED). La légende le dit. Le texte décrit toujours les quatre groupes.
- **Visuel :** thème qui suit `prefers-color-scheme` (sombre par défaut), tokens de `theme.css` et `brand-tokens.css`,
  Geist et Geist Mono hébergés dans le dépôt, deux graisses, violet seul accent (jamais un bouton), bouton principal
  plein en encre sur surface. Aucun mouvement hors survol ; `prefers-reduced-motion` respecté.
- **Mobile :** mêmes images dans un conteneur défilant horizontalement, focalisable et nommé.
- **Vie privée :** aucune requête vers un domaine tiers, aucun script, aucune police externe.
- **Accessibilité :** lien d'évitement, `lang`, `alt` descriptif, contrastes AA.

## Vérification

Un test (`node --test site/tests/site.test.mjs`) contrôle : fichiers présents ; aucune URL externe hors dépôt GitHub ; chaque image a
un `alt` ; liens internes valides ; `hreflang` réciproque ; aucun mot interdit de `voice.md` dans les pages ; les
tokens de `site.css` égaux à ceux de `theme.css` et de `brand-tokens.css`. Rendu regardé en sombre et en clair, sur
ordinateur et sur téléphone, avec Brave en mode sans interface.

## Reste à décider (hors de cette livraison)

Publication GitHub Pages (rend la page publique : à activer par l'utilisateur) ; vérification des conditions de
Massive pour afficher des cours ; démo publique et bouton « Ouvrir l'application » ; vidéo.
