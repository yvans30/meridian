# Date de première cotation (design court)

## Intention

Un symbole boursier peut être réattribué après la disparition d'un titre. Massive renvoie l'historique d'un **symbole**,
pas d'une société : SPCX (SpaceX, cotée depuis le 2026-06-12) contient aussi 325 séances d'un autre titre
(2024-12-16 à 2026-04-06, cours de 22 à 26 $, volumes de quelques milliers). Elles faussent la matrice, les variations
et les résumés.

## Objectifs

- Ne jamais charger de prix antérieur à la première cotation de l'actif.
- Corriger les actifs déjà en base, SPCX compris.

## Hors périmètre

- Suivre un changement de symbole d'une même société, ou distinguer deux sociétés ayant eu le même symbole
  (identité d'un actif indépendante du ticker). À reprendre si le besoin apparaît.

## Approches

| | Approche | Compromis |
|---|---|---|
| 1 | **Colonne `assets.listed_on`** (retenue) | une migration ; un seul appel de référence par actif |
| 2 | Relire la date à chaque synchronisation | pas de migration, mais deux fois plus d'appels sous un débit limité |
| 3 | Deviner depuis les données | fragile, écartée |

Choix de l'utilisateur : approche 1.

## Design

- **Schéma** : `assets.listed_on date` (nullable). Migration dbmate `20261217000001_add_assets_listed_on.sql`, avec
  son `down`. Le diagramme `docs/diagrams/data-model.md` est mis à jour.
- **Domaine** : `AssetInfo.listed_on` et `Asset.listed_on` (`date | None`). Les requêtes SQL d'actifs renvoient la
  colonne.
- **`MassiveProvider.lookup`** lit `list_date` des détails du ticker. Absent : `None`.
- **Synchronisation** (`PriceService._sync`) :
  1. à l'ajout, `listed_on` est enregistrée avec l'actif ;
  2. un actif existant sans `listed_on` déclenche un `lookup`, puis la date est enregistrée (rattrapage au premier
     `refresh`, pas de script à part) ;
  3. début de fenêtre = `max(aujourd'hui − HISTORY, listed_on)`. Si le début dépasse la fin, rien n'est demandé et un
     avertissement est ajouté ;
  4. les prix et splits antérieurs à `listed_on` sont supprimés. La suppression est archivée par le trigger
     `prices_audit` (table `price_revisions`), donc récupérable. C'est ce qui nettoie SPCX au prochain `refresh`.
- **Sans date** (Massive ne la fournit pas) : aucune coupure, avertissement `no listing date`.
- **Échec du `lookup`** : la synchronisation échoue et est tracée, sans deviner la date.

Mes choix, à corriger : les splits antérieurs à `listed_on` sont aussi ignorés ; le nettoyage est une règle de la
synchronisation, pas une opération ponctuelle.

## Tests (d'abord)

Lecture de `list_date` ; fenêtre bornée ; rattrapage une seule fois ; nettoyage avec archive ; actif sans date ;
cotation du jour sans prix à charger ; échec du `lookup`.

## À la fin

`docs/DECISIONS.md` (nouvelle décision), `docs/diagrams/data-model.md`, `docs/STATUS.md`.
