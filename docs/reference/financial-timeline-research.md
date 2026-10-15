---
created: 2026-09-27
tags:
  - finance
  - investing
  - product
  - ux
  - data-model
  - financial-timeline
---

# Financial Timeline — Discussion complète

> [!note]
> Cette note rassemble la discussion sur l'idée d'un produit permettant d'explorer un actif financier dans le temps sous forme de calendrier/timeline, en croisant performance, fondamentaux, données macroéconomiques et événements.

Notes liées : [[Finance Learning/Income Statement — De Revenue à EPS]] (définitions des métriques EPS, gross margin, revenue évoquées tout au long de cette discussion).

## 1. Question initiale

**Utilisateur :**

> Est ce qu'il existe un produit qui permet de voir pour un produit financier son évolution en terme de pourcentage ou valeur mais pas sur un graphe mais dans un calendrier suivant le format jour semaine mois année ou autres. Et j'aurais également accès par rapport à une sélection d'une période voir également les kpi de l'entreprise telle que eps per gross margin etc ou d'autres indicateurs mondiaux sur la période comme les rates américains ou ceux lié au pays en question

## 2. Première analyse du concept

**Assistant :**

Oui. Ce que tu décris existe partiellement, mais il y a une nuance importante : les plateformes sont généralement très bonnes soit pour la performance temporelle, soit pour les fondamentaux + macro, mais beaucoup moins nombreuses à réunir les deux dans une véritable vue calendrier multidimensionnelle.

### Ce que tu sembles chercher

Pour une action, un ETF, une obligation, une devise, etc., tu voudrais quelque chose du genre :

| Période    | Performance | EPS  | Gross Margin | Revenue | Fed Funds | US 10Y | Inflation | EUR/USD |
|------------|------------:|-----:|-------------:|--------:|----------:|-------:|----------:|--------:|
| 01/09/26   | +1,2%       | —    | —            | —       | 3,75%     | 4,10%  | 2,7%      | 1,18    |
| 02/09/26   | -0,4%       | —    | —            | —       | 3,75%     | 4,12%  | 2,7%      | 1,17    |
| …          | …           | …    | …            | …       | …         | …      | …         | …       |
| Semaine 36 | +2,8%       | —    | —            | —       | …         | …      | …         | …       |
| Septembre  | +6,4%       | 1,42 | 47,2%        | 12,4 Md$| …         | …      | …         | …       |
| Q3         | +11,2%      | 4,31 | 46,8%        | 36,8 Md$| …         | …      | …         | …       |

Et idéalement, tu sélectionnes du 1er janvier au 30 juin, et l'application te montre simultanément :

- 📈 évolution du prix en % et en valeur
- 💰 rendement total avec dividendes
- 📊 EPS / EPS growth
- Revenue / Revenue growth
- Gross margin
- Operating margin
- EBITDA
- FCF
- ROIC / ROE
- P/E, EV/EBITDA, etc.
- 🏦 taux Fed / ECB
- 📉 2Y / 10Y Treasury
- inflation
- chômage
- PMI
- PIB
- devise du pays
- commodities pertinentes
- éventuellement VIX, crédit, spreads, etc.

### Les solutions existantes

Koyfin est probablement l'un des outils qui se rapproche le plus de ton besoin côté analyse financière + macro. Il permet d'avoir des dashboards avec les marchés mondiaux, les taux, devises, commodities et données économiques, ainsi qu'une analyse financière historique trimestrielle et annuelle des entreprises.

Stock Rover est très intéressant pour la partie entreprise + performance historique. Il propose plusieurs centaines de métriques, notamment EPS, croissance, gross/net/operating/EBITDA margins, ROE, ROIC, états financiers, etc. Il permet également d'analyser les performances sur différentes périodes.

TradingView possède quant à lui des calendriers d'EPS/revenus et des analyses de portefeuille par mois, mais son approche reste davantage orientée graphique/market analysis que véritable "tableau calendrier fondamental + macro".

### Mais ton idée va un peu plus loin

Ce que je trouve particulièrement intéressant dans ta description, c'est que tu ne cherches pas simplement un graphique.

Tu sembles vouloir une sorte de "Financial Calendar / Time Matrix".

Par exemple :

Apple — 2025

| Mois  | Action | EPS  | Revenue Growth | Gross Margin | Fed Rate | US10Y | CPI  |
|-------|-------:|-----:|----------------:|-------------:|---------:|------:|-----:|
| Jan   | +4.1%  | —    | —               | —            | 4.50%    | 4.54% | 3.0% |
| Fév   | -2.8%  | 1.40 | +4.0%           | 46.9%        | 4.50%    | 4.21% | 2.8% |
| Mars  | +8.2%  | —    | —               | —            | 4.50%    | 4.21% | 2.4% |
| Avril | -3.1%  | 1.65 | +5.1%           | 47.0%        | 4.50%    | 4.17% | 2.3% |
| Mai   | +7.4%  | —    | —               | —            | 4.50%    | 4.40% | 2.4% |
| Juin  | +2.2%  | —    | —               | —            | 4.25%    | 4.23% | 2.7% |

Puis tu pourrais changer l'agrégation :

Jour → semaine → mois → trimestre → semestre → année

et sélectionner une période pour obtenir automatiquement les KPI correspondants.

C'est beaucoup plus proche d'un outil d'analyse quantitative/fondamentale que d'un simple screener.

### Si ton objectif est vraiment celui-là

Je peux aller plus loin et te faire un benchmark des plateformes existantes (Koyfin, Bloomberg, FactSet, Capital IQ, Stock Rover, TradingView, etc.) pour déterminer :

1. lesquelles permettent réellement cette vue calendrier/tableau ;
2. lesquelles ont les données historiques EPS/marges/revenus ;
3. lesquelles ont les données macro par pays ;
4. lesquelles permettent de croiser automatiquement entreprise + macro + performance sur la même période ;
5. leurs prix ;
6. et surtout si une plateforme fait exactement ce que tu imagines ou si cela nécessite de construire ton propre outil.

Je peux également te proposer à quoi ressemblerait exactement l'interface que tu décris, car je pense qu'il y a une idée assez intéressante derrière ton besoin.

## 3. Demande de benchmark et de design

**Utilisateur :**

> Oui je veux bien et après ça donne moi un prompt que je donnerais à Claude design pour qu'il me donne plusieurs idées de design possible

## 4. Benchmark conceptuel et proposition de produit

**Assistant :**

Oui. Après vérification, ton idée existe en morceaux, mais je n'ai pas trouvé de produit grand public qui fasse exactement ce que tu décris : une timeline/calendrier d'un actif qui fusionne performance + fondamentaux de l'entreprise + contexte macroéconomique sur la même période.

Le produit qui s'en rapproche le plus aujourd'hui est probablement Koyfin, tandis que Stock Rover est très fort sur les données fondamentales et les performances historiques. TradingView possède de très bons calendriers économiques et de résultats, mais l'expérience reste davantage orientée marché/graphique.

### 4.1 Ce que j'imaginerais comme produit

Je partirais sur un concept que j'appellerais provisoirement :

Financial Timeline / Investment Timeline

L'idée fondamentale :

> **Au lieu de regarder un graphique pour comprendre ce qui s'est passé, tu regardes le temps comme une grille et tu peux descendre progressivement dans le niveau de détail.**

Par exemple tu sélectionnes :

Microsoft — 01/01/2024 → 31/12/2025

Puis :

Jour | Semaine | Mois | Trimestre | Année

Tu choisis Mois.

L'écran devient :

|                    | Jan 24 | Fév 24 | Mars 24 | Avr 24 | Mai 24 | Juin 24 |
|--------------------|-------:|-------:|--------:|-------:|-------:|--------:|
| **MSFT Return**    | +7.2%  | +1.8%  | +4.5%   | -3.1%  | +6.2%  | +2.1%   |
| **EPS**            | —      | —      | —       | **2.94** | —    | —       |
| **EPS Growth**     |        |        |         | **+20%** |      |         |
| **Revenue**        |        |        |         | **61.9B** |     |         |
| **Revenue Growth** |        |        |         | **+17%** |      |         |
| **Gross Margin**   |        |        |         | **69.4%** |     |         |
| **Fed Funds**      | 5.50%  | 5.50%  | 5.50%   | 5.50%  | 5.50%  | 5.50%   |
| **US 10Y**         | 3.91%  | 4.25%  | 4.20%   | 4.68%  | 4.40%  | 4.36%   |
| **CPI YoY**        | 3.1%   | 3.2%   | 3.5%    | 3.4%   | 3.3%   | 3.0%    |
| **VIX**            | 13.2   | 13.4   | 13.0    | 15.7   | 11.9   | 12.4    |

Et tu pourrais ensuite passer de :

Mois → Trimestre

et avoir automatiquement :

|                | Q1 24 | Q2 24 | Q3 24 | Q4 24 |
|----------------|------:|------:|------:|------:|
| Return         | +13.9%| +5.2% | +1.4% | +12.7%|
| EPS            | 2.94  | 2.95  | 3.30  | 3.23  |
| EPS Growth     | +20%  | +11%  | +10%  | +8%   |
| Revenue Growth | +17%  | +15%  | +16%  | +12%  |
| Gross Margin   | 69.4% | 69.7% | 70.1% | 69.8% |
| Fed Funds      | 5.50% | 5.50% | 5.25% | 4.50% |
| US 10Y         | 4.20% | 4.36% | 3.81% | 4.57% |

### Et là vient la partie vraiment intéressante

Tu sélectionnes Q2 2024.

Un panneau latéral apparaît :

> **Q2 2024 — Context**

Company

- Revenue : +15%
- EPS : +11%
- Gross Margin : +0.4 pt
- FCF : +18%
- Net Debt : -3%

Market

- Stock : +5.2%
- Nasdaq : +8.3%
- Sector : +6.1%
- Relative performance : -3.1%

Macro

- Fed Funds : 5.50% → 5.50%
- 10Y : 4.20% → 4.36%
- CPI : 3.5% → 3.0%
- USD : -1.2%

Events

- Earnings
- Fed meeting
- CPI release
- Product announcements
- Dividend
- Stock split
- Guidance changes

Tu obtiens donc une reconstruction contextuelle de la période.

### 4.2 Pourquoi je pense que c'est une bonne direction

Les outils existants montrent que les briques technologiques existent déjà.

Koyfin permet notamment de combiner données de marché, financials, marges, estimations, obligations, devises et données économiques mondiales. Il possède aussi des dashboards personnalisables et des tableaux personnalisables.

Stock Rover va très loin dans les métriques fondamentales : plus de 700 métriques selon leur documentation, avec notamment croissance, rentabilité, financial statements, performance, valorisation, etc. Il propose également des données historiques sur plusieurs périodes.

TradingView, de son côté, possède un véritable Economic Calendar, Earnings Calendar, Dividend Calendar et IPO Calendar, avec les événements organisés chronologiquement.

Ce qui manque surtout, c'est la couche UX qui relie ces données temporellement.

Et je pense que c'est là que ton idée devient intéressante.

### 4.3 Je verrais 4 écrans principaux

#### A. Timeline

L'écran central.

Une immense grille temporelle :

```
             JAN       FEB       MAR       APR       MAY
             ────────────────────────────────────────────
PRICE       +4.2%     -2.1%     +7.4%     -3.2%     +5.1%

EPS                              $2.91
EPS GROWTH                        +18%

REVENUE                           $61.9B
REV GROWTH                        +17%

GROSS MARGIN                      69.4%

FED RATE     5.50%     5.50%     5.50%     5.50%     5.50%
10Y          3.91%     4.25%     4.20%     4.68%     4.40%
CPI          3.1%      3.2%      3.5%      3.4%      3.3%

EVENTS       ●          ●                   ●●
```

Pas de graphique obligatoire.

La cellule devient le composant principal.

#### B. Period Detail

Tu cliques sur une cellule.

Exemple :

> **April 2024**

Le panneau montre :

Performance

- Price return
- Total return
- Relative return
- Volatility
- Max drawdown

Fundamentals

- Revenue
- EPS
- EBITDA
- FCF
- Margins
- ROIC

Macro

- Rates
- Inflation
- Yield curve
- FX
- Commodity

Events

Et surtout :

> **What changed during this period?**

Une timeline des événements.

#### C. Company × Macro

Ça serait probablement l'écran le plus différenciant.

Tu choisis :

Company: Nvidia
Country: USA
Period: 2022–2026

Et l'application construit :

| Metric              | 2022 | 2023 | 2024 | 2025 | 2026 |
|---------------------|:----:|:----:|:----:|:----:|:----:|
| NVIDIA RETURN       | ...  | ...  | ...  | ...  | ...  |
| REVENUE GROWTH      | ...  | ...  | ...  | ...  | ...  |
| EPS GROWTH          | ...  | ...  | ...  | ...  | ...  |
| GROSS MARGIN        | ...  | ...  | ...  | ...  | ...  |
| FED FUNDS           | ...  | ...  | ...  | ...  | ...  |
| 10Y                 | ...  | ...  | ...  | ...  | ...  |
| CPI                 | ...  | ...  | ...  | ...  | ...  |
| USD                 | ...  | ...  | ...  | ...  | ...  |
| SEMICONDUCTOR INDEX | ...  | ...  | ...  | ...  | ...  |

L'utilisateur peut ajouter/supprimer les lignes.

#### D. Event Timeline

Une quatrième vue serait entièrement chronologique :

```mermaid
graph TD
    Y2025[2025]
    Y2025 --> D1["Jan 15 — CPI 2.9%"]
    Y2025 --> D2["Jan 29 — FOMC"]
    Y2025 --> D3["Jan 30 — Company earnings<br/>EPS: $2.15 vs $2.10 expected<br/>Revenue: $12.4B"]
    Y2025 --> D4["Feb 03 — Product announcement"]
    Y2025 --> D5["Feb 12 — CPI 3.0%"]
    Y2025 --> D6["..."]
```

Cela permettrait de comprendre quand les informations sont arrivées, plutôt que seulement de regarder leur évolution.

### 4.4 Je rajouterais une fonctionnalité importante

"Explain the period"

Tu sélectionnes :

> **Nvidia — 1 Jan 2024 → 30 Jun 2024**

L'application pourrait produire une synthèse structurée :

Performance

> +149%

Fundamentals

> Revenue +262% YoY
> Gross margin +X pts
> EPS +XXX%

Macro

> US 10Y : X → X
> Fed Funds : X → X
> CPI : X → X

Major events

> Earnings / AI demand / guidance / etc.

Market context

> Semiconductor index +X%
> Nasdaq +X%

Important : ce ne serait pas un moteur qui donne un conseil d'investissement. Ce serait plutôt une machine à contextualiser historiquement les mouvements.

### 4.5 Architecture de navigation que je recommande

Je ferais quelque chose de très simple :

```mermaid
graph TD
    Search["🔎 Search asset — NVIDIA — 2022 → 2026 — ⚙"]
    Search --> Nav[Navigation latérale]
    Search --> Main[Panneau principal]

    Nav --> N1[TIMELINE]
    Nav --> N2[OVERVIEW]
    Nav --> N3[EVENTS]
    Nav --> N4[FUNDAMENT]
    Nav --> N5[MACRO]
    Nav --> N6[COMPARE]

    Main --> M1["Granularité : Day | Week | Month | Quarter | Year"]
    Main --> M2[Company]
    Main --> M3[Market]
    Main --> M4[Macro]
    Main --> M5[Events]
```

Le gros avantage serait de ne pas essayer de reproduire Bloomberg.

Il faut plutôt chercher quelque chose de beaucoup plus :

Linear × Notion × Bloomberg

avec une UX moderne.

### 4.6 Les 3 directions de design que je demanderais à Claude

Je demanderais à Claude Design de produire trois concepts très différents, pas trois variantes cosmétiques.

**Concept 1 — Financial OS**

Très professionnel.

Dense, sombre, informationnel.

Référence mentale :

Bloomberg + Linear + Trading Terminal

Pour l'utilisateur qui veut énormément d'informations.

**Concept 2 — Financial Notion**

Beaucoup plus élégant.

Grand espace blanc, typographie très travaillée, tableaux modulaires, possibilité de créer ses propres vues.

Référence :

Notion + Apple + Koyfin

**Concept 3 — Financial Timeline**

Le design est construit autour du calendrier.

Référence :

GitHub timeline + Apple Calendar + financial terminal

C'est celui que je pousserais particulièrement pour tester ton idée, parce que la timeline est précisément ce qui différencie le produit des outils existants.

### 4.7 Prompt Claude Design

> **Note :** Le prompt ci-dessous est conçu pour être copié directement dans Claude Design.

**Prompt**

Je veux concevoir une application web SaaS de recherche et d'analyse financière.

Le concept central est le suivant :

Je veux permettre à un utilisateur de sélectionner un actif financier (action, ETF, indice, obligation, devise, commodity, crypto, etc.) et d'explorer son évolution dans le temps non pas principalement sous forme de graphique, mais sous forme de CALENDRIER / TIMELINE / TABLEAU TEMPOREL.

L'objectif est de créer une nouvelle façon de comprendre l'évolution d'un actif en mettant sur le même axe temporel :

1. la performance du prix ;
2. les fondamentaux de l'entreprise ;
3. les données de valorisation ;
4. les données macroéconomiques ;
5. les événements importants.

Le produit doit être pensé comme un outil d'analyse financière moderne, et non comme une plateforme de trading.

**CONCEPT CENTRAL**

Imagine une combinaison entre :

- Bloomberg Terminal pour la profondeur des données ;
- Koyfin pour les dashboards et données financières ;
- Notion pour la flexibilité ;
- Linear pour la qualité UX ;
- Apple Calendar pour la dimension temporelle.

Mais je ne veux PAS copier leur interface.

Je veux créer une identité propre et très moderne.

Le concept différenciant est :

"Understand what happened, when it happened, and in what financial context."

#### 1. ÉCRAN PRINCIPAL : FINANCIAL TIMELINE

L'écran principal doit permettre de sélectionner :

- Asset : NVIDIA
- Period : 01/01/2024 → 31/12/2025
- Granularity : Day / Week / Month / Quarter / Year

La vue principale est une matrice temporelle.

Exemple :

| Metric            | JAN    | FEB    | MAR    | APR    | MAY    | JUN    |
|--------------------|-------:|-------:|-------:|-------:|-------:|-------:|
| PRICE RETURN       | +4.2%  | -2.1%  | +7.4%  | -3.2%  | +5.1%  | +2.4%  |
| EPS                | —      | —      | —      | 0.82   | —      | —      |
| EPS GROWTH         |        |        |        | +18%   |        |        |
| REVENUE            |        |        |        | $26B   |        |        |
| REVENUE GROWTH     |        |        |        | +262%  |        |        |
| GROSS MARGIN       |        |        |        | 76.0%  |        |        |
| FCF                |        |        |        | $14B   |        |        |
| P/E                |        |        |        | 35.2x  |        |        |
| FED FUNDS          | 5.50%  | 5.50%  | 5.50%  | 5.50%  | 5.50%  | 5.50%  |
| US 10Y             | 3.91%  | 4.25%  | 4.20%  | 4.68%  | 4.40%  | 4.36%  |
| CPI                | 3.1%   | 3.2%   | 3.5%   | 3.4%   | 3.3%   | 3.0%   |
| USD                | …      | …      | …      | …      | …      | …      |
| EVENTS             | ●      | ●      |        | ●●     |        |        |

La grille doit être le cœur visuel du produit.

Elle doit être extrêmement lisible.

Chaque cellule peut être cliquée.

#### 2. GRANULARITÉ TEMPORELLE

L'utilisateur doit pouvoir passer instantanément entre :

- Day
- Week
- Month
- Quarter
- Year

Le système doit automatiquement agréger les données selon la granularité sélectionnée.

Exemple :

Month → Quarter

Les colonnes deviennent :

Q1 2024 | Q2 2024 | Q3 2024 | Q4 2024

La transition doit être visuellement fluide.

#### 3. PERIOD DETAIL

Lorsqu'on clique sur une période, ouvrir un panneau latéral ou une vue détaillée.

Exemple :

"April 2024"

Afficher :

**PERFORMANCE**

- Price return
- Total return
- Relative return
- Volatility
- Maximum drawdown

**FUNDAMENTALS**

- Revenue
- Revenue growth
- EPS
- EPS growth
- EBITDA
- EBITDA margin
- Gross margin
- Operating margin
- FCF
- ROIC

**VALUATION**

- P/E
- EV/EBITDA
- Price/Sales
- FCF yield

**MACRO**

- Central bank rate
- 2Y yield
- 10Y yield
- Yield curve
- CPI
- Unemployment
- PMI
- GDP growth
- FX

**MARKET CONTEXT**

- S&P 500
- Nasdaq
- Sector
- Industry
- VIX
- Relevant commodity

**EVENTS**

- Earnings
- Guidance
- Dividends
- Stock split
- Central bank meetings
- CPI releases
- Major economic releases

#### 4. COMPANY × MACRO VIEW

Créer une deuxième vue appelée :

"Context"

Elle permet de mettre sur la même timeline :

**COMPANY**

- Market return
- Revenue growth
- EPS growth
- Margins
- FCF
- ROIC
- Valuation

**MACRO**

- Interest rates
- 10Y yield
- Inflation
- Unemployment
- GDP
- FX
- Commodity
- VIX

**MARKET**

- Index
- Sector
- Industry

Cette vue doit permettre de comprendre le contexte dans lequel une entreprise a évolué.

#### 5. EVENT TIMELINE

Créer une vue entièrement chronologique.

Exemple :

2024

JANUARY

- Jan 10 — CPI
- Jan 31 — FOMC
- Jan 31 — Company earnings

FEBRUARY

- Feb 13 — CPI
- Feb 21 — Company earnings

Chaque événement doit être affiché sur une timeline.

Les événements peuvent être filtrés par :

- All
- Company
- Earnings
- Macro
- Central Banks
- Market
- Dividends
- Corporate Actions
- News

#### 6. INTERACTION IMPORTANTE

Je veux une interaction extrêmement fluide :

L'utilisateur sélectionne une période avec la souris.

Exemple :

March 2024 → September 2024

L'interface doit immédiatement afficher un résumé :

**PERIOD PERFORMANCE**
+34.2%

**FUNDAMENTALS**

- Revenue growth +X%
- EPS growth +X%
- Gross margin +X pts

**MACRO**

- Fed rate X → X
- 10Y X → X
- CPI X → X

**MARKET**

- Nasdaq +X%
- Sector +X%

**EVENTS**
7 major events

Le produit doit donner l'impression que l'utilisateur vient de "sélectionner un morceau d'histoire financière".

#### 7. COMPARISON

Permettre de sélectionner plusieurs actifs :

- NVIDIA
- AMD
- TSM
- SOXX

Puis afficher les actifs sur la même timeline.

L'utilisateur doit pouvoir comparer :

- Performance
- EPS growth
- Revenue growth
- Gross margin
- Valuation
- Macro exposure
- Sector

La comparaison doit être lisible sans devenir un tableau Excel illisible.

#### 8. CUSTOM METRICS

L'utilisateur doit pouvoir ajouter ses propres lignes.

Exemple :

"Add metric"

Puis rechercher :

- Revenue growth
- Gross margin
- 10Y Treasury
- Brent
- EUR/USD
- VIX
- PMI
- etc.

L'utilisateur peut créer une vue personnalisée.

Exemple :

"AI Stocks Macro Context"

avec :

- NVIDIA
- AMD
- TSMC
- Nasdaq
- US 10Y
- Fed Funds
- VIX
- USD
- Semiconductor Index

#### 9. DESIGN SYSTEM

Je veux un produit :

- premium
- très moderne
- sérieux
- professionnel
- extrêmement lisible
- dense mais pas anxiogène
- élégant
- orienté data
- desktop-first
- responsive

Éviter :

- design de trading app classique ;
- trop de chandeliers ;
- interfaces surchargées ;
- gradients excessifs ;
- look crypto ;
- dashboards avec 25 cartes identiques ;
- esthétique "fintech générique".

La donnée doit être le design.

#### 10. JE VEUX 3 DIRECTIONS DE DESIGN TRÈS DIFFÉRENTES

Ne me donne pas trois variantes superficielles.

Je veux trois concepts UX réellement différents.

**DIRECTION A — FINANCIAL OS**

Inspirée de :

- Bloomberg
- Linear
- Arc
- Professional research terminals

Très dense.

Dark mode prioritaire.

Très forte hiérarchie de données.

Excellent pour les investisseurs professionnels.

**DIRECTION B — FINANCIAL NOTION**

Inspirée de :

- Notion
- Apple
- Koyfin
- Modern SaaS

Light mode prioritaire.

Beaucoup d'espace.

Tables élégantes.

Views personnalisables.

Très agréable pour les investisseurs particuliers et analystes.

**DIRECTION C — FINANCIAL TIMELINE**

La timeline est le concept principal.

Inspirations :

- Apple Calendar
- GitHub timeline
- Linear
- Modern data visualization

Le temps devient la structure principale de l'interface.

Les données fondamentales, macro et événements sont des couches de la timeline.

Cette direction doit être visuellement très différente des plateformes financières classiques.

#### 11. IMPORTANT : DESIGN FOR DISCOVERY

Je veux que tu réfléchisses également à la découverte de données.

L'utilisateur doit pouvoir découvrir facilement :

"Pourquoi cette période est-elle intéressante ?"

Sans que le produit donne de conseil d'investissement.

Par exemple :

Une cellule peut afficher :

+12.4%

Puis au hover :

"Highest monthly return in selected period"

Ou :

"EPS released this month"

Ou :

"Fed meeting"

Ou :

"Gross margin expanded +2.1 pts"

Ces indications doivent être descriptives et factuelles.

#### 12. RESPONSIVE

Conçois d'abord pour desktop 1440px / 1728px.

Mais réfléchis également à :

- Laptop
- Tablet
- Mobile

Sur mobile, la timeline peut devenir horizontalement scrollable.

#### 13. OUTPUT ATTENDU

Je veux que tu me proposes :

1. Trois directions de design complètement différentes.
2. Pour chaque direction :
   - philosophie UX ;
   - palette ;
   - typographie ;
   - navigation ;
   - structure de l'écran ;
   - interaction avec la timeline ;
   - comportement des cellules ;
   - filtres ;
   - period detail ;
   - comparison ;
   - event timeline.
3. Pour chaque direction, crée un wireframe détaillé de l'écran principal.
4. Montre comment fonctionne :
   - Day
   - Week
   - Month
   - Quarter
   - Year
5. Montre un exemple complet avec :
   - NVIDIA
   - 01/01/2024 → 31/12/2024
6. Propose ensuite une quatrième direction hybride si tu identifies une meilleure combinaison des trois.
7. Termine par une recommandation UX sur les principes qui semblent les plus importants pour rendre ce produit réellement différent des plateformes financières existantes.

**IMPORTANT :**

Ne transforme pas le produit en simple dashboard composé de cards.

Le cœur du produit doit rester :

TIME × ASSET × FUNDAMENTALS × MACRO × EVENTS

Je veux que la dimension temporelle soit immédiatement perceptible dès l'ouverture de l'application.

## 5. Question sur le modèle de données

**Utilisateur :**

> Vas-y fais moi voir ton modele de données proposé

## 6. Modèle de données proposé

**Assistant :**

Oui. Et je pense qu'il faut éviter de construire le modèle autour d'une simple table "date → valeur". Ton produit mélange des données qui n'ont pas la même fréquence, pas la même date de publication et pas la même signification temporelle.

Je construirais donc le modèle autour de 4 dimensions fondamentales : Asset × Metric × Time × Event, avec une cinquième dimension indispensable : Data Vintage / Source.

### 6.1 Le modèle conceptuel

Je partirais de cette architecture :

```mermaid
graph TD
    A[ASSET<br/>NVIDIA / MSFT<br/>S&amp;P500 / EURUSD] --> B[METRIC<br/>EPS / Revenue / CPI / 10Y<br/>Gross Margin / Return...]
    B --> C[OBSERVATION<br/>value + period + date<br/>source + vintage]
    C --> D[TIME ENGINE<br/>Day / Week / Month / Qtr<br/>Year / custom period]
    D --> E[USER VIEW<br/>Timeline / Matrix / Event<br/>Comparison / Context]
```

### 6.2 Une donnée financière possède plusieurs dates

Prenons :

> NVIDIA annonce ses résultats le 21 mai 2025.

Le chiffre d'EPS peut avoir :

- Fiscal period : Q1 FY2026
- Period start : 2025-01-27
- Period end : 2025-04-27
- Publication : 2025-05-21
- Data available : 2025-05-21 16:05
- Fiscal year : 2026
- Reported EPS : 0.96
- Expected EPS : 0.93

Ce sont six dimensions temporelles différentes.

C'est extrêmement important pour ton application.

### 6.3 Je créerais donc une table observations

Par exemple :

```
observation
──────────────────────────────────────────────
id
asset_id
metric_id

value
unit

period_start
period_end

published_at
effective_at

frequency

source_id
vintage_id

is_estimate
is_actual
```

Exemple :

```json
{
  "asset": "NVDA",
  "metric": "EPS",
  "value": 0.96,
  "unit": "USD",

  "period_start": "2025-01-27",
  "period_end": "2025-04-27",

  "published_at": "2025-05-21T16:05:00",
  "frequency": "quarterly",

  "is_estimate": false,
  "is_actual": true
}
```

### 6.4 Pourquoi published_at est essentiel

Imagine que ton utilisateur sélectionne :

> 1er janvier → 30 juin 2025

Tu ne dois pas utiliser une donnée publiée en juillet pour expliquer ce qui s'est passé pendant cette période.

Sinon ton application introduirait du look-ahead bias.

Il faut donc pouvoir demander :

> "Quelles informations étaient réellement disponibles au 30 juin 2025 ?"

C'est ce qui permettrait à ton produit d'avoir un véritable historical mode.

### 6.5 Les Assets

Je créerais une table générique :

```
assets
──────────────────────────────
id
ticker
name
asset_type
exchange
country
currency
sector
industry
parent_asset_id
```

Avec `asset_type` :

- STOCK
- ETF
- INDEX
- BOND
- FX
- COMMODITY
- CRYPTO
- RATE
- ECONOMIC_INDICATOR

Exemple :

NVDA — NVIDIA Corporation — STOCK — NASDAQ — USA — USD — Semiconductors

Mais aussi :

SPX — S&P 500 — INDEX — USA — USD

ou :

US10Y — US 10 Year Treasury Yield — RATE — USA — USD

### 6.6 Les Metrics

C'est probablement la table la plus importante du système.

```
metrics
────────────────────────────────────
id
name
code
category
data_type
unit
frequency
direction
aggregation_method
```

Par exemple :

- EPS
- EPS_GROWTH
- REVENUE
- REVENUE_GROWTH
- GROSS_MARGIN
- OPERATING_MARGIN
- EBITDA
- FCF
- ROIC
- ROE
- PE_RATIO
- PRICE
- PRICE_RETURN
- TOTAL_RETURN
- VOLATILITY
- DRAWDOWN
- FED_FUNDS
- US10Y
- CPI
- GDP_GROWTH
- UNEMPLOYMENT
- PMI
- VIX
- USD_INDEX

### 6.7 Le champ aggregation_method est crucial

Toutes les métriques ne s'agrègent pas de la même façon.

Par exemple :

**Prix**

Pour janvier :

Price return = (last_price / first_price) - 1

**Volume**

SUM(volume)

**Fed Funds**

Tu peux vouloir :

- END_OF_PERIOD

ou :

- AVERAGE

**CPI**

Tu peux vouloir :

- END_OF_PERIOD

**Revenue**

Tu ne veux surtout pas additionner arbitrairement des valeurs trimestrielles déjà publiées.

Donc chaque metric possède sa logique.

Exemple :

- Metric: US10Y → aggregation = END_OF_PERIOD
- Metric: Trading Volume → aggregation = SUM
- Metric: Stock Price → aggregation = LAST
- Metric: Return → aggregation = COMPOUND

### 6.8 Je séparerais aussi les métriques "stock" et "flow"

C'est un concept important.

**Stock metrics**

Mesurées à un instant :

- Cash
- Debt
- Market Cap
- P/E
- US10Y
- Fed Funds

**Flow metrics**

Mesurées sur une période :

- Revenue
- EBITDA
- FCF
- EPS
- Capex

Ainsi :

Revenue — Period: 2025-01-01 → 2025-03-31

alors que :

Cash — Effective date: 2025-03-31

### 6.9 Les événements

Je créerais une table séparée :

```
events
────────────────────────────────
id
asset_id
event_type

title
description

event_date
event_time

importance

source_id
```

Types :

- EARNINGS
- GUIDANCE
- DIVIDEND
- SPLIT
- M_AND_A
- PRODUCT
- MANAGEMENT
- FOMC
- ECB
- CPI
- GDP
- JOBS
- PMI
- RATING
- INDEX_REBALANCE

Exemple :

```json
{
  "asset": "NVDA",
  "event_type": "EARNINGS",
  "title": "Q1 FY2026 Earnings",
  "event_date": "2025-05-21",
  "importance": 5
}
```

### 6.10 Les attentes doivent être des données séparées

Pour les earnings, je ne stockerais pas seulement :

> EPS = 0.96

Je stockerais :

- EPS actual : 0.96
- EPS estimate : 0.93
- Revenue actual : 44.06B
- Revenue estimate : 43.00B

Ce qui permet :

- EPS surprise = actual - estimate
- EPS surprise % = (actual / estimate) - 1

Et ton interface peut afficher :

- EPS : $0.96
- Expected : $0.93
- Surprise : +3.2%

### 6.11 Le modèle Macro

Je ne rattacherais pas directement les données macro à NVIDIA.

Je créerais une relation :

```mermaid
graph TD
    A[Country / Region] --> B[Economic Series]
    B --> C[Observations]
```

Par exemple :

```mermaid
graph TD
    USA --> FedFunds[Fed Funds]
    USA --> CPI
    USA --> GDP
    USA --> Unemployment
    USA --> PMI
    USA --> US2Y[US 2Y]
    USA --> US10Y[US 10Y]
    USA --> USD
```

Puis :

NVIDIA — country = USA

permet au système de proposer automatiquement les indicateurs américains pertinents.

Mais l'utilisateur peut évidemment ajouter :

- China PMI
- EUR/USD
- Brent
- Copper
- Semiconductor Index

### 6.12 Je créerais une notion de context group

Très intéressant pour ton interface.

Exemple : NVIDIA

**Company Context**

- Revenue
- EPS
- Gross Margin
- FCF
- ROIC

**Market Context**

- Nasdaq
- S&P500
- Semiconductor Index
- VIX

**Macro Context**

- Fed Funds
- US10Y
- CPI
- USD
- GDP

**Industry Context**

- SOX
- TSM
- AMD
- Semiconductor Revenue

Le frontend peut ensuite générer automatiquement les sections de la timeline.

### 6.13 Les périodes

Je ne stockerais pas une ligne pour chaque "mois", "trimestre", etc. dans la base.

Je créerais un Time Dimension :

```
time_dimension
────────────────────────
date
day
week
month
quarter
year

week_start
week_end

month_start
month_end

quarter_start
quarter_end

fiscal_year
fiscal_quarter
```

Ainsi une date : 2025-05-21

sait automatiquement qu'elle appartient à :

- Day : May 21
- Week : May 19 → May 25
- Month : May
- Quarter : Q2 2025
- Year : 2025

### 6.14 Mais attention aux exercices fiscaux

Microsoft, Apple, NVIDIA, etc. peuvent avoir des exercices différents.

Donc :

Calendar Quarter — Q1 2025

n'est pas nécessairement :

Fiscal Quarter — Q1 FY2025

Il faut donc stocker les deux :

- calendar_period
- fiscal_period

### 6.15 Le moteur de calcul

Je mettrais une couche entre la base et l'interface :

```mermaid
graph TD
    RAW[RAW DATA] --> NORM[NORMALIZATION]
    NORM --> CALC[CALCULATION ENGINE]
    CALC --> RET[Returns]
    CALC --> GRO[Growth]
    CALC --> RAT[Ratios]
    RET --> TIME[TIME ENGINE]
    GRO --> TIME
    RAT --> TIME
    TIME --> TL[TIMELINE]
```

Par exemple l'utilisateur demande :

> NVIDIA / January 2024 → December 2025 / Monthly

Le moteur construit dynamiquement :

```mermaid
graph TD
    NVDA --> Metrics --> Observations --> MonthlyAgg[Monthly aggregation] --> ContextMetrics[Context metrics] --> Events --> TimelineResponse[Timeline response]
```

### 6.16 Et voici à quoi pourrait ressembler la réponse de l'API

C'est là que le modèle devient vraiment intéressant.

Le frontend ne devrait pas avoir à comprendre toute la complexité financière.

Il reçoit quelque chose comme :

```json
{
  "asset": {
    "ticker": "NVDA",
    "name": "NVIDIA",
    "currency": "USD"
  },

  "period": {
    "start": "2024-01-01",
    "end": "2025-12-31",
    "frequency": "monthly"
  },

  "columns": [
    {
      "period": "2024-01",
      "metrics": {
        "price_return": 0.241,
        "revenue_growth": null,
        "eps": null,
        "gross_margin": null,
        "fed_funds": 0.055,
        "us10y": 0.0391,
        "cpi": 0.031
      },
      "events": []
    },

    {
      "period": "2024-02",
      "metrics": {
        "price_return": 0.282,
        "revenue_growth": 0.265,
        "eps": 5.16,
        "gross_margin": 0.764,
        "fed_funds": 0.055,
        "us10y": 0.0425,
        "cpi": 0.032
      },
      "events": [
        {
          "type": "EARNINGS",
          "title": "Q4 Earnings"
        }
      ]
    }
  ]
}
```

Et ton frontend peut transformer ça en n'importe quelle interface.

### 6.17 Le point qui peut rendre le produit vraiment puissant

Je rajouterais une table : `relationships`

Elle permettrait de dire :

```mermaid
graph TD
    NVIDIA --> COUNTRY[COUNTRY → USA]
    NVIDIA --> SECTOR[SECTOR → Semiconductors]
    NVIDIA --> INDEX1[INDEX → Nasdaq]
    NVIDIA --> INDEX2[INDEX → S&amp;P500]
    NVIDIA --> INDUSTRY[INDUSTRY → AI]
    NVIDIA --> MACRO1[MACRO → Fed Funds]
    NVIDIA --> MACRO2[MACRO → US10Y]
    NVIDIA --> MACRO3[MACRO → USD]
    NVIDIA --> COMMODITY[COMMODITY → Copper]
```

Avec un `relationship_type` :

- BELONGS_TO
- TRACKED_BY
- RELATED_TO
- MACRO_EXPOSURE
- COMPETITOR
- SUPPLIER
- CUSTOMER
- BENCHMARK

Cela permettrait ensuite à l'interface de proposer automatiquement des données contextuelles.

### 6.18 La couche Source & Vintage

Pour un vrai produit financier sérieux, je considère ça obligatoire.

```
sources
────────────────────
id
provider
name
url
license
update_frequency
```

Et :

```
data_vintages
────────────────────
id
observation_id
retrieved_at
published_at
revision_number
```

Pourquoi ?

Parce que le CPI de janvier peut être révisé.

Le PIB peut être révisé.

Les estimations EPS peuvent changer.

Les données historiques peuvent être corrigées.

Ton produit doit pouvoir répondre à deux questions différentes :

> **"Quelle est la donnée aujourd'hui ?"**

et

> **"Quelle était l'information disponible à cette date ?"**

C'est une énorme différence.

### 6.19 Architecture finale

Au niveau global, je partirais donc sur :

```mermaid
graph TD
    ASSETS --> METRICS
    ASSETS --> EVENTS
    ASSETS --> RELATIONS
    METRICS --> OBSERVATIONS
    EVENTS --> OBSERVATIONS
    RELATIONS --> OBSERVATIONS
    OBSERVATIONS --> TIMEENGINE[TIME ENGINE]
    OBSERVATIONS --> DATAVINTAGE[DATA VINTAGE]
    TIMEENGINE --> CALCENGINE[CALCULATION ENGINE]
    DATAVINTAGE --> CALCENGINE
    CALCENGINE --> TIMELINE
    CALCENGINE --> CONTEXT
    CALCENGINE --> COMPARE
    TIMELINE --> FRONTEND
    CONTEXT --> FRONTEND
    COMPARE --> FRONTEND
```

### 6.20 Et surtout : je ne commencerais pas avec 700 KPI

C'est probablement le piège principal.

Pour un MVP, je commencerais avec environ 30–40 métriques.

**Performance**

- Price
- Price return
- Total return
- Volatility
- Drawdown

**Fundamentals**

- Revenue
- Revenue growth
- EPS
- EPS growth
- EBITDA
- EBITDA margin
- Gross margin
- Operating margin
- FCF
- FCF margin
- ROIC
- ROE

**Valuation**

- Market cap
- P/E
- EV/EBITDA
- P/S
- FCF yield

**Macro**

- Fed rate / relevant central-bank rate
- 2Y
- 10Y
- CPI
- GDP
- Unemployment
- PMI
- VIX
- FX

**Context**

- Benchmark
- Sector
- Industry index
- Relevant commodity

Et seulement ensuite élargir la bibliothèque.

#### Le point le plus important

Si je devais résumer le modèle en une phrase :

> **Ne construis pas une base de données de graphiques. Construis une base de données d'observations financières temporelles, avec la date de mesure ET la date à laquelle l'information est devenue connue.**

C'est ce qui permet ensuite de faire aussi bien :

"Montre-moi NVIDIA par mois"

que :

"Que savait-on au 30 juin 2024 ?"

que :

"Compare NVIDIA, AMD et TSMC pendant la période où les taux américains sont passés de X à Y."

Et c'est là que ton idée commence à devenir beaucoup plus intéressante qu'un simple dashboard.

### 6.21 Suite logique du projet

La prochaine étape logique est de transformer ce modèle conceptuel en schéma SQL/PostgreSQL concret, avec :

- tables ;
- clés primaires ;
- clés étrangères ;
- contraintes ;
- index ;
- relations ;
- types de données ;
- exemples d'enregistrements ;
- requêtes permettant de générer la timeline ;
- architecture API/frontend.
