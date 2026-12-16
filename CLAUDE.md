# Meridian — lire en premier

Meridian affiche un actif financier comme une **matrice métriques × temps** (granularité Day/Week/Month/Quarter/Year). Elle croise prix, fondamentaux, valorisation, macro et événements. On sélectionne une période en glissant sur l'en-tête, et un panneau « Period detail » s'ouvre à droite.

Principe produit : **faits descriptifs uniquement, jamais de conseil d'investissement.**

## Où on en est

Voir `docs/STATUS.md` (état courant et prochaine action), `docs/ROADMAP.md` (sous-projets) et `docs/DECISIONS.md` (décisions et raisons). **Mets `docs/STATUS.md` à jour à la fin de chaque session.**

## Références

- Spec de départ (modèle de données, vues, MVP) : `docs/reference/financial-timeline-research.md`
- Maquette (direction A « Financial OS ») : `docs/reference/design-canvas.md`

## Le contexte de travail avec l'utilisateur

L'utilisateur est développeur full-stack (Java/Angular au quotidien) et vise le passage de medium à senior. Le projet a deux buts : **un produit final réel** et **un apprentissage**. Il veut aussi progresser dans son usage de l'IA. Il parle français : réponds en français.

### Règles de collaboration

1. **Tu avances seul sur le long et répétitif** (boilerplate, configuration, migrations, tests mécaniques, documentation).
2. **Tu discutes avec lui des points critiques** (architecture, modèle de données, compromis, choix techniques) avant de les trancher. Présente 2-3 approches avec compromis et une recommandation. Il doit pouvoir défendre le choix ailleurs, par exemple en entretien.
3. **Challenge de façon non déterministe.** De temps en temps, et sans prévenir :
   - demande-lui ses propres raisons pour un choix ;
   - glisse parmi les options une approche que tu juges mauvaise ou non pertinente, pour voir s'il la choisit juste parce que tu l'as proposée.

   Après sa réponse, dis-lui si c'était un piège et donne un retour sur son raisonnement. Hors de ces moments, tes recommandations restent honnêtes.
4. **Une technologie se choisit sur le besoin, pas sur la familiarité.** Le multi-langage ne le dérange pas.
5. **Une question à la fois**, et un point de décision explicite avant d'implémenter quoi que ce soit de structurant.
6. **Mesure avant d'optimiser.** Pas de pré-calcul ni de cache sans mesure qui le justifie.

### Processus

On suit le flux des skills `superpowers` : brainstorming → spec écrite (`docs/superpowers/specs/YYYY-MM-DD-<sujet>-design.md`) → plan (skill writing-plans) → implémentation avec tests d'abord. **Chaque sous-projet** (voir roadmap) a son propre cycle spec → plan → code. Ne saute pas d'étape et n'écris pas de code produit avant l'approbation de la spec écrite et du plan du sous-projet concerné.

## Décisions structurantes déjà prises

(détails et raisons dans `docs/DECISIONS.md`)

- Construire d'abord pour l'utilisateur seul, avec des frontières propres pour ouvrir ensuite à d'autres.
- Stack proposée : PostgreSQL au centre, Python (ingestion + FastAPI), Angular. À valider dans la spec du sous-projet 1.
- Sources de données gratuites d'abord, derrière des interfaces par type (`ObservationProvider`, `PriceProvider`, `CorporateActionProvider` et `AssetDirectory`).
- Agrégation calculée à la volée en SQL (une fonction par méthode d'agrégation). On ne matérialise qu'après mesure d'un problème de performance.
- Modèle bitemporel : chaque observation porte sa date de mesure ET sa date de publication (`published_at`), plus un versionnage des révisions.

## Style de code (important pour l'utilisateur)

- **Commentaires rares, courts, seulement quand c'est nécessaire.** Le code doit être parlant (bons noms). Pas de commentaires longs ni intempestifs, pas de docstrings de remplissage.
- **Remplis chaque ligne jusqu'à la règle verticale de l'IDE, puis passe à la ligne.** Pas un élément par ligne quand ça tient sur la ligne. Colonne supposée : **120**, tant que l'utilisateur ne précise pas autre chose.

  Préféré :
  ```
  func(typeA: TYPEA, typeB: TYPEB, typeC: TYPEC){
    log(f'test {c}', varA, varB)
  }
  ```
  Refusé :
  ```
  func(typeA: TYPEA,
    typeB: TYPEB,
    typeC: TYPEC){
    log(f'test {c}',
      varA,
      varB)
  }
  ```
- S'applique à tout le code, SQL compris, et aux exemples dans les specs et plans. Si un formateur est configuré dans le projet, sa config doit respecter cette règle.

## Diagrammes

**Toute structure de données et toute pièce d'architecture logicielle s'accompagne d'un diagramme Mermaid ou D2**, pour que l'utilisateur la visualise. Schéma de base de données : diagramme ER. Composants et flux : diagramme d'architecture. Les diagrammes vivent dans le dépôt (`docs/diagrams/` ou intégrés aux specs) et se mettent à jour quand la structure change.

## Conventions

- Dépôt `yvans30/meridian`. **Tout travail commence par un ticket GitHub** : besoin, attendu, vérification.
- Commits au format Conventional Commits, avec en pied `Refs #N`, ou `Closes #N` sur le dernier commit du ticket.
- Rédige les documents en français. Le code, les noms de tables/colonnes et les messages de commit restent en anglais.
- Données NVIDIA de la maquette : illustratives uniquement, ne jamais les traiter comme réelles.
