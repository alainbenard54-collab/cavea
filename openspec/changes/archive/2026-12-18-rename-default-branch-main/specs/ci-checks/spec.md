## REMOVED Requirements

### Requirement: Workflow GitHub Actions exécutant analyze et test sur push/PR vers master
**Reason**: La branche principale du dépôt est renommée `master` → `main` ; ses scénarios nomment `master` et ne peuvent pas être renommés dans un bloc MODIFIED. Le comportement est repris, sur `main` et aligné sur le workflow réel (Flutter 3.44.9, golden exclus), par le requirement « Workflow GitHub Actions exécutant analyze et test sur push/PR vers main ».
**Migration**: Aucune action utilisateur ; `.github/workflows/ci.yml` filtre désormais `push` et `pull_request` sur `main`.

## ADDED Requirements

### Requirement: Workflow GitHub Actions exécutant analyze et test sur push/PR vers main
Le projet SHALL contenir `.github/workflows/ci.yml` s'exécutant sur `ubuntu-latest`, déclenché par `push` sur la branche `main` et par `pull_request` ciblant `main`. Il SHALL installer Flutter `3.44.9` (stable, `subosito/flutter-action@v2`, `cache: true`), exécuter `flutter pub get`, `flutter analyze`, puis `flutter test --exclude-tags=golden`, et échouer (statut rouge) si l'analyse remonte une erreur ou les tests un échec.

#### Scenario: Push sur main avec code valide
- **WHEN** un commit est poussé sur `main` et que `flutter analyze` / `flutter test` ne remontent aucune erreur ni échec
- **THEN** le workflow `ci.yml` se déclenche et se termine avec un statut vert

#### Scenario: Push sur main avec une erreur d'analyse
- **WHEN** un commit poussé sur `main` introduit une erreur détectée par `flutter analyze`
- **THEN** le workflow `ci.yml` se déclenche et se termine avec un statut rouge, sans empêcher le push lui-même (aucune règle de protection de branche associée)

#### Scenario: Pull request vers main
- **WHEN** une pull request est ouverte ou mise à jour avec `main` comme branche cible
- **THEN** le workflow `ci.yml` se déclenche sur le commit de la pull request et son statut est visible dans la pull request

#### Scenario: Push sur une branche autre que main
- **WHEN** un commit est poussé sur une branche qui n'est ni `main` ni la source d'une pull request vers `main` (y compris une branche nommée `master`)
- **THEN** le workflow `ci.yml` ne se déclenche pas

#### Scenario: Échec de test
- **WHEN** `flutter test` remonte au moins un échec, même si `flutter analyze` ne remonte aucune erreur
- **THEN** le workflow `ci.yml` se termine avec un statut rouge

#### Scenario: Golden tests exclus de la CI
- **WHEN** le workflow exécute les tests
- **THEN** les tests marqués du tag `golden` (références Windows) ne sont pas exécutés
