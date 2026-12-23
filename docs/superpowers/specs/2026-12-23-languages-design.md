# Écran en français et en anglais

_2026-12-23 · statut : approuvée (autonomie, avis d'un sous-agent architecte i18n) · ticket #12_

## Décisions

| Sujet | Retenu | Écarté | Raison |
|---|---|---|---|
| Outil | dictionnaire maison à l'exécution : `I18nService` (signal de langue, `t(key, params)`), clés typées sur le dictionnaire français, test de parité fr/en | `@angular/localize` (un build et une URL par langue) ; Transloco | ~60 chaînes, bascule sans rechargement, aucune dépendance |
| Libellés et définitions des lignes | l'API les donne dans la langue de `Accept-Language` (`fr` par défaut, `en`), réponse avec `Content-Language` et `Vary: Accept-Language` | l'écran traduit depuis la clé | D27 tient (les définitions décrivent un calcul du backend, partagées par la matrice et le résumé) ; D27 précisée « par langue » |
| Étiquette fiscale | `T3 2025` en français, `Q3 2025` en anglais, par l'API | champs séparés année et trimestre | même règle que les libellés |
| Avertissements et erreurs | `{code, params, message}` : `code` est une énumération du contrat, `message` reste l'anglais pour la ligne de commande et les journaux | reconnaître les phrases anglaises dans l'écran | un code sans traduction casse la compilation (`Record` exhaustif) |
| Nombres et dates | `Intl.NumberFormat` selon la langue : virgule décimale et espace fine en français, point et virgule en anglais ; signe moins U+2212 gardé | format fixe | un point décimal dans l'écran français contredit la vérification du ticket |
| Groupes | identifiant (`performance`, `market`, `fundamentals`, `macro`) séparé du libellé | libellés français comme identifiants | sinon la traduction casse le regroupement |
| Langue initiale | `localStorage` (`meridian-lang`), sinon langue du navigateur si elle commence par `en`, sinon `fr` | | |
| Changement de langue | recharge la matrice et le résumé (la langue fait partie de la demande) | | sinon des libellés restent dans l'ancienne langue |

Codes d'avertissement : `benchmark_untracked {ticker}`, `benchmark_gaps {ticker}`, `series_missing {series}`,
`series_stale {series, last}`. Codes d'erreur : `asset_untracked {ticker}`, `no_prices_until {ticker, until}`,
`no_prices_between {ticker, from, to}`, `range_reversed`, `invalid_parameter {name}`, `database_unavailable`,
`internal_error`. Les commandes en ligne affichent `message` (anglais, inchangé).

## Vérification

Pytest : `Accept-Language: en` donne libellés, définitions et `Q3 2025` en anglais ; sans en-tête, le français ; codes et
paramètres des avertissements et des erreurs ; `Content-Language` et `Vary`. Vitest : parité des clés fr/en ; en
anglais, aucun texte du dictionnaire français dans la grille, le panneau, les avertissements et les erreurs ; nombres
au format de la langue ; bascule qui recharge la matrice avec le nouvel en-tête.
