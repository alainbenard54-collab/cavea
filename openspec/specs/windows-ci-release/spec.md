## Purpose

Publie automatiquement l'installateur Windows sur GitHub Releases à chaque tag de version, avec un template de release notes bilingue prêt à l'emploi.

## Requirements

### Requirement: Workflow GitHub Actions publiant l'installateur Windows sur chaque tag de version
Le projet SHALL contenir `.github/workflows/release-windows.yml` s'exécutant sur `windows-latest` au push d'un tag correspondant à `v*`. Il SHALL installer Flutter `3.44.9` (`subosito/flutter-action@v2`), exécuter `flutter pub get` puis `flutter build windows --release`, compiler l'installateur via `iscc windows/packaging/cavea.iss` et uploader `Cavea-{tag}-windows-setup.exe` comme asset de la GitHub Release (`softprops/action-gh-release@v2`).

#### Scenario: Push d'un tag v1.0.0
- **WHEN** le mainteneur exécute `git push origin v1.0.0`
- **THEN** le workflow se déclenche, produit `Cavea-v1.0.0-windows-setup.exe` et l'attache à la release GitHub v1.0.0

#### Scenario: Push sur main sans tag
- **WHEN** un commit est poussé sur `main` sans tag
- **THEN** le workflow ne se déclenche pas

#### Scenario: Tag non-release (ex: v1.0.0-beta)
- **WHEN** le mainteneur pousse un tag `v1.0.0-beta`
- **THEN** le workflow se déclenche et publie l'asset sur la pre-release correspondante

#### Scenario: Résolution des dépendances compatible avec la contrainte SDK du projet
- **WHEN** le workflow exécute `flutter pub get`
- **THEN** la version Flutter installée (`3.44.9`, Dart 3.12.2) satisfait la contrainte `sdk: ^3.12.0` de `pubspec.yaml`, et la résolution des dépendances réussit

### Requirement: Template de release notes bilingue
Le projet SHALL contenir `.github/RELEASE_TEMPLATE_WINDOWS.md` avec le texte complet de la release GitHub v1.0.0, bilingue fr/en.

Le template SHALL inclure :
- Description courte de l'application
- Prérequis système (Windows 10/11 64-bit)
- Instructions d'installation (télécharger l'exe, double-clic, SmartScreen warning)
- Description des deux modes (Local et Partagé)
- Lien vers la documentation GitHub Pages
- Note sur les mises à jour futures

#### Scenario: Utilisation du template
- **WHEN** le mainteneur crée la release v1.0.0 sur GitHub
- **THEN** il copie le contenu de `.github/RELEASE_TEMPLATE_WINDOWS.md` dans le champ "Release notes"
