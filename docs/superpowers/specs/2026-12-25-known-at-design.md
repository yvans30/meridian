# Vue à une date passée

_2026-12-25 · statut : approuvée (autonomie) · ticket #23_

## Intention

Relire un actif comme on pouvait le lire un jour donné : sans les cours postérieurs, sans les dépôts SEC publiés
après, sans les révisions macro arrivées depuis. C'est ce que le modèle bitemporel permet ; c'est aussi la demande la
plus forte des relectures par profil.

## Approches

| Approche | Retenue ? | Pourquoi |
|---|---|---|
| La date de connaissance K remplace « aujourd'hui » dans toutes les requêtes ; `until` vaut K par défaut | oui | toutes les fonctions SQL prennent déjà `p_today` (splits connus, dépôts, macro quotidienne) ; un seul trou : `latest_values()` |
| Deuxième paramètre `known_at` passé à côté de `today` dans chaque fonction | non | double chaque signature pour un cas où les deux valent la même chose |
| Instantanés matérialisés par date | non | D3 : rien de matérialisé sans mesure |

## Règles

- `as_of` (date, facultatif) sur `/matrix` et `/summary`. Jour effectif = `min(as_of, aujourd'hui)` ; sans `until`,
  la dernière colonne est celle qui contient K.
- `latest_values()` est remplacée par `known_values(p_on)` : dernière version de chaque observation publiée au plus
  tard le jour `p_on`. Avec `p_on` = aujourd'hui, résultat identique à l'ancienne fonction.
- Prix : séances jusqu'à K ; ajustement par les seuls splits dont la date d'effet est au plus tard K (déjà le cas).
- Écran : champ « Connu au » dans la barre, bouton pour revenir à aujourd'hui, bandeau visible tant qu'une date est
  choisie. Le panneau de période suit la même date.

## Vérification

SQL : une valeur macro révisée vaut l'ancienne version avant la révision, la nouvelle après. API : avec `as_of`,
aucune séance après K, dépôt postérieur absent, révision absente. Écran : bandeau, requêtes avec `as_of`, retour à
aujourd'hui. Données réelles : chômage US révisé, NFLX avant et après un dépôt.
