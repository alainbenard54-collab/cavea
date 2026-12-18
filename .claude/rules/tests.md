---
paths:
  - "lib/**"
  - "test/**"
  - "dart_test.yaml"
  - ".github/workflows/**"
  - "openspec/changes/**"
---

<!-- Règle issue de la scission de CLAUDE.md (trace complète : .claude/CLAUDE.md.initial). -->

## Stratégie de tests

Commandes exactes : `INSTALLATION.md` § Vérifications avant toute release.

### Tests de logique

- Framework : `flutter_test`. Couverture des couches non-UI : DAO drift sur une vraie
  base SQLite en mémoire (`AppDatabase.memory()`, jamais mockée), parseur et import CSV,
  export CSV, contrôleurs (stock, bulk-add), arbre des emplacements, maturité,
  validateur d'emplacement. Helpers partagés : `test/helpers/`.
- Pas de tests de widget (écart assumé `tests-widget`) ni de tests `integration_test`.

### Interface graphique — non-régression visuelle

- Outil : Alchemist (golden tests, tag `golden`, `test/golden/<écran>/`, harnais
  `golden_harness.dart`).
- Déterminisme obligatoire (pas de `DateTime.now()`, pas d'aléatoire, images réseau
  mockées, animations désactivées).
- Références générées et vérifiées sur Windows uniquement, hors CI (écart assumé
  `golden-windows-local`).
- Un golden n'est créé qu'une fois le visuel validé par l'utilisateur, jamais au premier
  jet. Régénérer un golden (`flutter test --update-goldens`) est toujours une décision
  explicite validée par l'utilisateur, jamais une action automatique de Claude.
- Limite assumée : détecte une dérive non voulue, ne juge jamais si un nouveau visuel
  est bon — ce jugement reste humain.

### Transverse

- Règle de couverture par changement : tout nouveau service/contrôleur/DAO s'accompagne
  d'au moins un test dans le même change openspec (le golden visuel suit la validation
  du visuel, pas la création du widget).
- Vérification avant tout build de release : `flutter analyze` (0 issue) et
  `flutter test` (0 échec), **enrichie d'une passe golden complète** sur Windows — voir
  `INSTALLATION.md`.
- CI (`.github/workflows/ci.yml`) : `flutter analyze` + `flutter test
  --exclude-tags=golden` sur chaque push et pull request. Pas de CI avec émulateur.
- Avant tout archivage openspec, la commande de test déclarée doit être réellement
  exécutée (pas seulement une case cochée dans `tasks.md`) — voir skill
  `openspec-archive-change`.
- Lieu des essais : tout script d'essai crée lui-même un dossier neuf (dossier temporaire
  du système), n'efface que ce qu'il y a créé, refuse un dossier indiqué à la main et
  refuse de travailler dans un dépôt git.
