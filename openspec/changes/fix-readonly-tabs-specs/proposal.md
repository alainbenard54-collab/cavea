# Proposal

## Why

Le test de suffisance mené à l'archivage de `align-adaptive-navigation-spec` a relevé des
specs qui décrivent un comportement faux ou daté :
- `consumption-history` et `location-tree-view` donnent la liste des onglets bloqués en
  lecture seule (`_writeOnlyIndices`) avec des valeurs périmées (`{1, 4}` et `{1, 3}`,
  « Import CSV »). Le comportement réel, décrit par `ARCHITECTURE.md` et la spec
  `csv-export`, est : seul l'onglet « Ajouter » (index 1) est indisponible en lecture
  seule. Un agent qui suivrait ces specs bloquerait à tort l'onglet Données ou Historique.
- Ces deux specs associent « barre latérale = Windows, barre du bas = Android », en
  oubliant Linux et les fenêtres desktop étroites.
- `ARCHITECTURE.md` utilise `isDesktop(context)` sans le définir ; son nom laisse croire
  à un test de plateforme alors qu'il teste la largeur.

## What Changes

- `consumption-history`, exigence « Onglet Historique dans la navigation principale » :
  liste correcte des onglets bloqués en lecture seule (Ajouter seul) ; mention de la
  navigation renvoyant à la règle « Layout adaptatif » de `stock-view` ; suppression de
  la phrase historique « Import CSV passe à l'index 4 » au profit de l'ordre actuel des
  onglets ; ajout d'un scénario Linux.
- `location-tree-view`, exigences « Onglet Emplacements dans la navigation principale »
  et « Widget unique avec navigation interne » : mêmes corrections (Linux inclus, onglets
  bloqués = Ajouter seul).
- `ARCHITECTURE.md`, section « Responsive layout » : définition de `isDesktop(context)`
  (largeur de fenêtre ≥ 600, aucun test de plateforme).
- Aucun changement de code : `lib/shared/adaptive_layout.dart:88` contient déjà
  `_writeOnlyIndices = {1}`.

Classement : **V1** (alignement documentaire de fonctionnalités V1 livrées : Historique,
Navigation par emplacement) — aucune fonctionnalité nouvelle.

Modes de déploiement concernés : Mode 2 pour la lecture seule (seul mode à verrou) ;
tous les modes pour la mention de la barre de navigation.

## Non-goals / Hors périmètre

- Modifier le comportement de la lecture seule ou l'ordre des onglets.
- Réécrire les autres specs qui citent la lecture seule (`csv-export`, `bulk-actions`,
  `bottle-actions`…) : elles sont cohérentes avec le comportement réel.
- Créer une spec dédiée à la navigation principale : la règle de la barre reste dans
  `stock-view` (« Layout adaptatif »).

## Capabilities

### New Capabilities

Aucune.

### Modified Capabilities

- `consumption-history` : l'exigence de l'onglet Historique décrit correctement les
  onglets bloqués en lecture seule et la barre de navigation (Windows, Linux, Android).
- `location-tree-view` : mêmes corrections pour l'onglet Emplacements et le maintien de
  la barre de navigation visible dans l'arbre.

## Impact

- `openspec/specs/consumption-history/spec.md`, `openspec/specs/location-tree-view/spec.md`
  (via les deltas à l'archivage).
- `ARCHITECTURE.md` (une phrase de définition).
- Code, dépendances, CI : aucun impact.
