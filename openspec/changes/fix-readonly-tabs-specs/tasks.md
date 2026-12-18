# Tasks

## 1. Vérifier que le code applique déjà le comportement décrit (toutes plateformes)

- [x] 1.1 Relire `lib/shared/adaptive_layout.dart` sans le modifier et confirmer : `_writeOnlyIndices = {1}`, ordre des destinations Stock, Ajouter, Emplacements, Historique, Données, Paramètres (index 0 à 5), et blocage en SyncReadOnly limité aux index de `_writeOnlyIndices`. Vérification : extraits de code cités dans le compte rendu ; tout écart avec les deltas arrête le change et est signalé à l'utilisateur

## 2. Définir isDesktop() dans ARCHITECTURE.md (Windows, Linux, Android)

- [x] 2.1 Dans `ARCHITECTURE.md`, section « Responsive layout », ajouter sous le bloc de code une phrase : `isDesktop(context)` teste uniquement la largeur de la fenêtre (≥ 600, constante `kDesktopBreakpoint`), pas la plateforme ; c'est le `!Platform.isAndroid` qui exclut Android. Vérification : `git diff ARCHITECTURE.md` ne montre que cet ajout

## 3. Valider les deltas de spec

- [x] 3.1 Lancer `openspec validate fix-readonly-tabs-specs --strict` puis `openspec validate --specs`. Vérification : aucune erreur
- [x] 3.2 Lancer `cmd.exe /c C:\src\flutter\bin\flutter.bat analyze` et `cmd.exe /c C:\src\flutter\bin\flutter.bat test --exclude-tags=golden` (aucun code modifié, contrôle de non-régression avant archivage). Vérification : 0 issue, 0 échec

## Workflow follow-up

- Archivage par le skill `openspec-archive-change`, en 5 temps tracés en fin de ce fichier.
- Test de suffisance : un agent frais, ne lisant que `openspec/specs/`, `PRD.md` et `ARCHITECTURE.md`, doit répondre sans contradiction « quels onglets sont indisponibles en lecture seule ? » (Ajouter seul) et « que teste `isDesktop()` ? » (la largeur seule).
