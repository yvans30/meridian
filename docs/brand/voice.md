# Voix de marque — Meridian

Ce document fixe comment Meridian parle : dans l'interface, le README, le dépôt, un futur store. Il prolonge `docs/brand/brief.md` et ne le contredit pas. Les chiffres cités en exemple sont **illustratifs** (même statut que les données NVIDIA de la maquette) : aucun n'est un fait sur un actif réel.

## 1. Promesse et positionnement

**En une phrase.** Meridian montre sur une seule coupe ce qui se passe pour un actif et autour de lui, à la même date, sans jamais dire quoi en faire.

**Version ascenseur (3 phrases).**
Meridian affiche un actif financier comme une matrice : les métriques en lignes, le temps en colonnes. Prix, fondamentaux, valorisation, macro et événements se lisent au même instant, et on peut sélectionner n'importe quelle période pour en voir le détail. Meridian décrit, il ne recommande pas : c'est à vous de conclure.

## 2. Traits de voix

Quatre traits. Le ton est celui d'un bon rapport annuel écrit par quelqu'un de précis : calme, daté, sourcé.

### Précise

Un chiffre porte son unité, sa période et sa date. On écrit la valeur exacte, pas son impression.

| Oui | Non |
|---|---|
| « Clôture ajustée : 118,40 $ au 29 mars. » | « Un cours qui flambe en fin de mois. » |
| « Taux Fed : 5,50 % depuis juillet. » | « Les taux restent très élevés. » |
| EN : "Adjusted close: $118.40 on Mar 29." | EN : "The stock soars into month-end." |

### Calme

Pas de point d'exclamation, pas d'urgence, pas de verbe d'action boursière. Une variation est un écart, pas un événement dramatique. Une erreur est un état à expliquer, pas une alarme.

| Oui | Non |
|---|---|
| « Variation sur le mois : +4,2 %. » | « Belle envolée ce mois-ci ! » |
| « Les cours n'ont pas pu être chargés. » | « Oups, quelque chose a mal tourné ! » |
| EN : "Change over the month: +4.2%." | EN : "Huge rally this month!" |

### Honnête sur les limites

Meridian dit ce qu'il ne sait pas : donnée absente, période partielle, valeur révisée, source et date de publication. Une absence n'est jamais comblée ni masquée.

| Oui | Non |
|---|---|
| « Valeur absente : la source n'a rien publié pour cette période. » | « 0 » ou une cellule vide sans explication. |
| « Période partielle : 14 séances sur 21. » | Un total présenté comme complet. |
| EN : "Missing: the source published nothing for this period." | EN : "N/A" |

### Sobre

Phrases courtes, vocabulaire courant, vouvoiement discret (ou formes impersonnelles). Pas de superlatif, pas de jargon de salle de marché, pas de métaphore sportive ou militaire. Un terme technique reste, mais s'explique au survol.

| Oui | Non |
|---|---|
| « Ratio cours/bénéfices (12 derniers mois). » | « Le PER qui fait rêver les investisseurs. » |
| « Sélectionnez une période pour voir le détail. » | « Plongez au cœur de la donnée ! » |
| EN : "Select a period to see its detail." | EN : "Dive deep into the data!" |

## 3. La règle absolue : faits descriptifs, jamais de conseil

Meridian dit **ce qui est**, **depuis quand**, **d'après qui**. Il ne dit jamais ce qu'il faudrait faire, ni ce qui va arriver, ni si un prix est « juste ». Cela vaut pour l'interface, les info-bulles, les messages d'erreur, les slogans et les notes de version.

### Vocabulaire interdit

| Famille | Mots et tournures (FR / EN) |
|---|---|
| Ordre d'action | acheter, vendre, renforcer, alléger, conserver, saisir / buy, sell, hold, accumulate, take profit |
| Jugement de prix | sous-évalué, surévalué, bon marché, cher, aubaine, décote attractive / undervalued, overvalued, cheap, expensive, bargain |
| Promesse ou prédiction | va monter, devrait, objectif de cours, potentiel, perspective haussière / will rise, should, price target, upside, outlook is bullish |
| Signal | signal d'achat, opportunité, point d'entrée, momentum favorable / buy signal, opportunity, entry point |
| Qualificatif de valeur | excellent, solide, faible, mauvais résultats, décevant / strong, weak, great, disappointing |
| Dramatisation | s'envole, s'effondre, plonge, flambe, en péril / soars, crashes, plunges |
| Ton « trading » | gagner, battre le marché, ne manquez pas / beat the market, don't miss |

Les verbes de variation neutres restent permis : augmente, baisse, passe de X à Y, est inférieur à, est supérieur à.

### Formulations autorisées

- **Valeur + unité + période + source** : « 31,2 (cours/bénéfices, 12 derniers mois). »
- **Comparaison chiffrée sans verdict** : « 31,2, contre 27,8 il y a un an. »
- **Position dans une série** : « Plus haut des 5 dernières années pour cette métrique. » (un rang, pas un jugement)
- **Écart à une référence publique** : « 0,8 point au-dessus du consensus publié le 12 mars. » (si une source le fournit)
- **Simultanéité** : « Le mois où ce ratio atteint 31,2, le taux Fed est à 5,50 %. » (juxtaposition, jamais causalité)
- **Événement daté** : « Résultats publiés le 21 février, après clôture. »

Règle de causalité : Meridian n'écrit jamais « à cause de », « grâce à », « en réaction à ». Il écrit « le même mois », « dans les jours suivants ».

### 10 exemples avant / après

Tous illustratifs.

**Valorisation**

1. Avant : « Le titre est surévalué avec un PER de 31. »
   Après : « Ratio cours/bénéfices : 31,2 (12 derniers mois), contre 27,8 un an plus tôt. »
   EN : "Price/earnings: 31.2 (trailing 12 months), versus 27.8 a year earlier."

2. Avant : « Valorisation attractive : le P/S retombe à 9. »
   Après : « Cours/chiffre d'affaires : 9,0, en baisse de 1,3 point sur le trimestre. »
   EN : "Price/sales: 9.0, down 1.3 points over the quarter."

3. Avant : « Une décote de 15 % par rapport à la moyenne : aubaine ? »
   Après : « 15 % sous la moyenne des 5 dernières années pour ce ratio. »
   EN : "15% below the 5-year average for this ratio."

**Macro**

4. Avant : « La Fed durcit encore : mauvaise nouvelle pour les actions. »
   Après : « Taux Fed : 5,50 %, contre 5,25 % le mois précédent. »
   EN : "Fed funds rate: 5.50%, versus 5.25% the previous month."

5. Avant : « Une inflation qui s'envole menace les marges. »
   Après : « Inflation sur 12 mois : 3,4 %, contre 3,1 % en février. »
   EN : "12-month inflation: 3.4%, versus 3.1% in February."

6. Avant : « Le PIB américain résiste : signal favorable. »
   Après : « PIB américain : +2,8 % en rythme annualisé au trimestre (publication du 28 mars, première estimation). »
   EN : "US GDP: +2.8% annualized for the quarter (published Mar 28, first estimate)."

**Événements**

7. Avant : « Des résultats décevants font chuter le cours. »
   Après : « Résultats publiés le 21 février. Clôture ajustée : 118,40 $ le 21, 109,10 $ le 22. »
   EN : "Earnings published Feb 21. Adjusted close: $118.40 on the 21st, $109.10 on the 22nd."

8. Avant : « Le split 10 pour 1 : bon moment pour entrer ? »
   Après : « Division d'actions 10 pour 1, effective le 10 juin. Les cours antérieurs sont ajustés. »
   EN : "10-for-1 stock split, effective June 10. Earlier prices are adjusted."

9. Avant : « Dividende en hausse : le titre à conserver. »
   Après : « Dividende par action : 0,04 $, contre 0,03 $ au trimestre précédent. »
   EN : "Dividend per share: $0.04, versus $0.03 the previous quarter."

**Prix (cas transverse)**

10. Avant : « Excellent mois : +12 %, le momentum est là. »
    Après : « Variation sur le mois : +12,0 % (clôture ajustée, 29 février au 29 mars). »
    EN : "Change over the month: +12.0% (adjusted close, Feb 29 to Mar 29)."

Test rapide avant d'écrire une phrase : si on peut y répondre « et alors ? » par « donc j'achète / je vends », elle contient déjà un conseil.

## 4. Signature et slogans

Contraintes : pas de promesse de performance, pas de métaphore boursière, pas de jargon, court. Le nom lui-même (la ligne de référence, le midi) est la meilleure matière.

| # | FR | EN | Avis honnête |
|---|---|---|---|
| 1 | Tout, au même instant. | Everything, at the same moment. | Claire et exacte : c'est la vraie promesse du produit. Un peu abstraite seule : « tout » est vague sans le contexte. |
| 2 | Lire un actif à sa date. | Read an asset at its date. | Précise, sobre, et elle dit qu'on lit au lieu de décider. Légèrement austère, et « à sa date » demande un instant de réflexion. |
| 3 | La coupe qui situe. | The cut that places you. | Fidèle à l'image du méridien, mais « coupe » prête à confusion (coupe de cheveux, de champagne) et la version EN ne marche pas. À écarter. |
| 4 | Un actif, son monde, ce jour-là. | An asset, its world, that day. | Dit bien « ce qui se passe autour ». Rythme agréable en FR, plus maladroit en EN. Trois fragments, cela sonne un peu slogan de pub. |
| 5 | Les faits, à la même heure. | The facts, at the same hour. | Met en avant le refus du conseil. « À la même heure » est joli mais approximatif : la granularité va du jour à l'année. |
| 6 | Midi pour la donnée. | Noon for your data. | Joue sur l'étymologie, mais « midi » seul n'évoque rien pour qui ne connaît pas l'idée. Trop obscur, et « your data » est faux (ce ne sont pas leurs données). |
| 7 | Voir sans être conseillé. | See, without being advised. | Affirme la règle absolue. Défensive, formulée par la négative, et elle donne envie de se demander pourquoi on parle de conseil. À réserver à une page « Principes ». |
| 8 | Situez l'actif. | Place the asset. | Courte, fidèle à la ligne de référence. Impérative : le ton « ordre » est à l'opposé de la voix calme, et « situer » reste flou. |

**Recommandation.** Signature principale : **n° 1, « Tout, au même instant. » / "Everything, at the same moment."** C'est la vraie promesse du produit (voir l'actif et son contexte à la fois). Le web designer l'a préférée à la n° 2, jugée ambiguë et dont l'anglais est peu idiomatique. **« Lire un actif à sa date. »** (n° 2) reste comme descriptif, par exemple en sous-titre ou dans la description du dépôt. Le n° 7 sert de ligne de principe, pas de slogan.

## 5. Microcopy

Principes : on dit ce qui s'est passé, puis ce qu'on peut faire. Pas d'excuse théâtrale, pas d'émoticône, pas de « Oups ». Le code technique (HTTP 502) vient après la phrase humaine, dans un détail repliable.

### États vides

| Situation | FR | EN |
|---|---|---|
| Aucun actif suivi | « Aucun actif suivi. Ajoutez un ticker pour afficher sa matrice. » | "No tracked asset. Add a ticker to see its matrix." |
| Recherche sans résultat | « Aucun actif ne correspond à « XYZ ». Vérifiez le ticker (actions et ETF américains cotés en USD). » | "No asset matches “XYZ”. Check the ticker (US stocks and ETFs listed in USD)." |
| Aucune période sélectionnée | « Sélectionnez une période en glissant sur l'en-tête. » | "Select a period by dragging across the header." |
| Groupe sans donnée | « Aucune métrique de ce groupe pour cet actif. » | "No metric in this group for this asset." |

### Chargement

| FR | EN |
|---|---|
| « Chargement de la matrice… » | "Loading the matrix…" |
| « Chargement du détail de la période… » | "Loading the period detail…" |
| (au-delà de 5 s) « Toujours en cours. La source met plus de temps que d'habitude. » | (after 5 s) "Still loading. The source is slower than usual." |

### Erreur

| Situation | FR | EN |
|---|---|---|
| API injoignable | « Le service ne répond pas. Vérifiez qu'il est démarré, puis réessayez. » + détail : HTTP 502 | "The service is not responding. Check that it is running, then try again." + detail: HTTP 502 |
| Source de données en échec | « La source n'a pas répondu. Les dernières valeurs connues restent affichées (au 14 mars). » | "The source did not respond. The last known values remain shown (as of Mar 14)." |
| Ticker inconnu | « Ce ticker n'existe pas dans les sources suivies. » | "This ticker does not exist in the tracked sources." |
| Action | Bouton « Réessayer » | Button "Try again" |

### Données révisées

Meridian garde les versions (modèle bitemporel) : on l'écrit sans dramatiser.

| Situation | FR | EN |
|---|---|---|
| Marqueur de cellule | « Révisée » | "Revised" |
| Info-bulle | « Valeur révisée le 25 avril : 2,8 %. Première publication, le 28 mars : 2,5 %. » | "Revised Apr 25: 2.8%. First published Mar 28: 2.5%." |
| Détail de période | « 2 valeurs de cette période ont été révisées depuis leur première publication. » | "2 values in this period were revised after first publication." |

### Donnée manquante et période partielle

| Situation | FR | EN |
|---|---|---|
| Cellule absente (symbole `-`) | Info-bulle : « Aucune valeur pour cette période. La source n'a rien publié. » | Tooltip: "No value for this period. The source published nothing." |
| Pas encore publiée | « Pas encore publiée. Publication prévue le 12 juin. » | "Not yet published. Scheduled for Jun 12." |
| Hors couverture | « Avant la date de cotation (18 mai 2012). » | "Before the listing date (May 18, 2012)." |
| Période partielle (symbole `*`) | « Période partielle : 14 séances sur 21. » | "Partial period: 14 sessions out of 21." |

### Info-bulles de métriques

Modèle : **définition courte, unité, source, fréquence.** Jamais d'interprétation.

| Métrique | FR | EN |
|---|---|---|
| Clôture ajustée | « Dernier cours de la période, corrigé des divisions d'actions et dividendes. En USD. » | "Last price of the period, adjusted for splits and dividends. In USD." |
| Taux Fed | « Taux directeur de la Réserve fédérale américaine, en fin de période. En %. Source : FRED. » | "US Federal Reserve policy rate, end of period. In %. Source: FRED." |
| Cours/bénéfices | « Cours divisé par les bénéfices par action des 12 derniers mois. Sans unité. » | "Price divided by earnings per share over the trailing 12 months. Unitless." |

### Divers

| Élément | FR | EN |
|---|---|---|
| Mention permanente (pied de page) | « Données descriptives, sans recommandation d'investissement. » | "Descriptive data, not investment advice." |
| Thème | « Thème clair » / « Thème sombre » | "Light theme" / "Dark theme" |
| Ordre des colonnes | « Plus récent à gauche » / « Plus ancien à gauche » | "Newest on the left" / "Oldest on the left" |

## 6. Descriptions courtes

**README et dépôt GitHub (courte, 2 lignes).**
FR : Meridian affiche un actif financier comme une matrice métriques × temps : prix, fondamentaux, valorisation, macro et événements, lus au même instant.
Des faits descriptifs, sourcés et datés. Aucun conseil d'investissement.

EN: Meridian shows a financial asset as a metrics × time matrix: price, fundamentals, valuation, macro and events, read at the same moment.
Descriptive, sourced, dated facts. No investment advice.

**Store (2 lignes, sans jargon technique).**
FR : Voyez un actif et son contexte sur une seule grille : cours, résultats, ratios, taux et inflation, de la journée à l'année. Sélectionnez une période pour en lire le détail, avec les sources et les dates de publication.
Meridian décrit, il ne recommande pas.

EN: See an asset and its context on a single grid: price, earnings, ratios, rates and inflation, from one day to one year. Select a period to read its detail, with sources and publication dates.
Meridian describes; it does not recommend.

## Garde-fous de relecture

- Aucun mot du tableau « Vocabulaire interdit », en FR comme en EN.
- Aucun chiffre sans unité, période ni date.
- Pas de point d'exclamation, pas d'émoticône, pas de superlatif.
- Aucune phrase qui suppose une cause ou une suite à venir.
- Les données NVIDIA et les chiffres d'exemple restent signalés comme illustratifs.
