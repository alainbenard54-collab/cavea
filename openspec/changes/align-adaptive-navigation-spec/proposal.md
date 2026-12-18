# Proposal

## Why

L'exigence « Layout adaptatif » de la spec `stock-view` fait décider la navigation par la
largeur seule (barre latérale dès 600 px, barre du bas en dessous). Ce n'est plus la règle
appliquée par le code ni décrite par `ARCHITECTURE.md` : Android utilise toujours la barre
du bas, car un téléphone en paysage dépasse 600 dp et afficherait la barre latérale à tort.
Un lecteur qui ne dispose que des specs (agent frais du test de suffisance à l'archivage)
en déduirait la règle écartée. `ARCHITECTURE.md` ne cite par ailleurs que Windows pour la
barre latérale, alors que Linux l'utilise aussi (spec `linux-platform`).

## What Changes

- Réécriture de l'exigence « Layout adaptatif » de `stock-view` : barre latérale
  (`_DesktopRail`) sur desktop — Windows et Linux, usage présumé sur un écran de taille
  confortable — quand la fenêtre fait au moins 600 px de large ; barre du bas
  (`_MobileBar`) en dessous ; Android toujours en barre du bas, quelles que soient la
  largeur et l'orientation (écran présumé de petite taille).
- Ajout d'un scénario « Android en paysage » qui fixe explicitement le cas écarté.
- Correction de terme : la barre du bas est le widget `_MobileBar`, pas le widget Flutter
  `BottomNavigationBar` cité aujourd'hui par la spec.
- Le scénario « Seuil tableau vs liste » (≥ 640 px de contenu) est conservé tel quel.
- `ARCHITECTURE.md`, section du shell de navigation : le commentaire de code cite Linux à
  côté de Windows.
- Aucun changement de code : `lib/shared/adaptive_layout.dart` applique déjà
  `final useRail = isDesktop(context) && !isAndroid;`.

Classement : **MVP** (alignement documentaire d'un comportement livré à l'étape 2 du MVP,
« layout adaptatif », et de son correctif Android) — aucune fonctionnalité nouvelle.

Modes de déploiement concernés : tous (Mode 1 Windows/Linux, Mode 2 toute combinaison,
Mode 3 Android) — la règle dépend de la plateforme et de la largeur, pas du mode.

## Non-goals / Hors périmètre

- Modifier le comportement de navigation ou le seuil de 600 px.
- Toucher aux autres specs qui citent la barre latérale « (Windows) » en passant
  (`location-tree-view`, `consumption-history`) : elles décrivent l'onglet, pas la règle
  de choix de la barre ; la règle a désormais une source unique dans `stock-view`.
- Ajouter un test de widget (écart assumé `tests-widget`) ou un golden dédié.
- iOS, hors périmètre du produit.

## Capabilities

### New Capabilities

Aucune.

### Modified Capabilities

- `stock-view` : l'exigence « Layout adaptatif » décide de la barre de navigation par
  plateforme puis par largeur, au lieu de la largeur seule.

## Impact

- `openspec/specs/stock-view/spec.md` (via le delta à l'archivage).
- `ARCHITECTURE.md` (commentaire de la section shell de navigation).
- Code, dépendances, CI : aucun impact.
