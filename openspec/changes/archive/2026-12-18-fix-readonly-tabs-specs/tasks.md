# Tasks

## 1. Vérifier que le code applique déjà le comportement décrit (toutes plateformes)

- [x] 1.1 Relire `lib/shared/adaptive_layout.dart` sans le modifier et confirmer : `_writeOnlyIndices = {1}`, ordre des destinations Stock, Ajouter, Emplacements, Historique, Données, Paramètres (index 0 à 5), et blocage en SyncReadOnly limité aux index de `_writeOnlyIndices`. Vérification : extraits de code cités dans le compte rendu ; tout écart avec les deltas arrête le change et est signalé à l'utilisateur

## 2. Définir isDesktop() dans ARCHITECTURE.md (Windows, Linux, Android)

- [x] 2.1 Dans `ARCHITECTURE.md`, section « Responsive layout », ajouter sous le bloc de code une phrase : `isDesktop(context)` teste uniquement la largeur de la fenêtre (≥ 600, constante `kDesktopBreakpoint`), pas la plateforme ; c'est le `!Platform.isAndroid` qui exclut Android. Vérification : `git diff ARCHITECTURE.md` ne montre que cet ajout

## 3. Compléter l'interdiction d'import en lecture seule (toutes plateformes)

- [x] 3.1 Vérifier sans le modifier que le code masque tous les chemins d'import en SyncReadOnly : `import_csv_screen.dart:114` (message de verrou à la place du formulaire), `import_export_screen.dart:40` (zone de réinitialisation masquée), `stock_screen.dart:598` (aucun bouton d'import sur la cave vide). Vérification : extraits cités dans le compte rendu
- [x] 3.2 Ajouter les deltas `stock-view` (scénario « Base vide en lecture seule ») et `import-csv` (exigence « Import interdit en lecture seule »), corriger « désactivée » en « masquée » pour la réinitialisation dans les deltas Historique et Emplacements. Vérification : `openspec validate fix-readonly-tabs-specs --strict` valide
- [x] 3.3 Dans `ARCHITECTURE.md`, ajouter la condition de lecture seule à « Données exemple » et nommer l'onglet Données dans « Réinitialisation de la base ». Vérification : `git diff ARCHITECTURE.md` ne montre que ces deux lignes en plus de la définition de `isDesktop()`

## 4. Valider les deltas de spec

- [x] 4.1 Lancer `openspec validate fix-readonly-tabs-specs --strict` puis `openspec validate --specs`. Vérification : aucune erreur
- [x] 4.2 Lancer `cmd.exe /c C:\src\flutter\bin\flutter.bat analyze` et `cmd.exe /c C:\src\flutter\bin\flutter.bat test --exclude-tags=golden` (aucun code modifié, contrôle de non-régression avant archivage). Vérification : 0 issue, 0 échec

## Workflow follow-up

- Archivage par le skill `openspec-archive-change`, en 5 temps tracés en fin de ce fichier.
- Test de suffisance : un agent frais, ne lisant que `openspec/specs/`, `PRD.md` et `ARCHITECTURE.md`, doit répondre sans contradiction « quels onglets sont indisponibles en lecture seule ? » (Ajouter seul) et « que teste `isDesktop()` ? » (la largeur seule).

## Vérification avant archivage (2026-12-18)

1. `openspec validate --specs` après synchronisation des 4 deltas (`consumption-history`, `location-tree-view`, `stock-view` modifiés ; `import-csv` +1 exigence) : 38 specs valides, 0 échec ; blocs identiques aux deltas, aucun en-tête de delta restant.
2. Alignement PRD / ARCHITECTURE / specs / code : code conforme sans modification (`adaptive_layout.dart:88` `{1}` ; `import_csv_screen.dart:114`, `import_export_screen.dart:40`, `stock_screen.dart:598`) ; `ARCHITECTURE.md` définit `isDesktop()`, conditionne les données exemple à l'écriture, nomme l'onglet Données. Écart PRD non traité : « import non inclus au MVP mobile », antérieur aux specs.
3. Tests réellement exécutés : `flutter analyze` 0 issue ; `flutter test --exclude-tags=golden` 149/149 ; `method-guard.py --verifier` : aucun point protégé manquant.
4. Test de suffisance par agent frais, en deux passes. Passe 1 : chemin d'import par l'écran de cave vide non décrit, réinitialisation dite « désactivée » au lieu de « masquée » → change complété (groupe 3 des tâches). Passe 2 (agent neuf) : onglets, onglet bloqué (Ajouter seul), import interdit par tous les chemins, export autorisé, réinitialisation masquée, `isDesktop()` = largeur seule — tout retrouvé sans contradiction. Constats hors périmètre laissés ouverts : pas d'exigence propre à la réinitialisation ; aspect de l'onglet Ajouter bloqué non précisé ; accès direct aux routes d'écriture et Paramètres en lecture seule non spécifiés ; scénario 12 de `user-documentation` incomplet ; contradiction possible `bulk-actions` / ARCHITECTURE sur la sélection multiple en lecture seule.
5. Confirmation explicite donnée à l'utilisateur à l'archivage.
