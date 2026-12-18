# Tasks

## 1. Vérifier que le code applique déjà la règle (toutes plateformes)

- [x] 1.1 Relire `lib/shared/adaptive_layout.dart` et confirmer, sans le modifier : `kDesktopBreakpoint = 600.0`, `isDesktop()` teste une largeur ≥ 600, et le shell choisit la barre par `final useRail = isDesktop(context) && !isAndroid;` (`isAndroid = Platform.isAndroid`) — barre latérale si `useRail`, `_MobileBar` sinon. Vérification : extrait de code cité dans le compte rendu ; tout écart avec le delta `specs/stock-view/spec.md` arrête le change et est signalé à l'utilisateur
- [x] 1.2 Confirmer qu'aucun autre endroit de `lib/` ne choisit la barre de navigation par la largeur seule (`grep -rn "isDesktop(\|kDesktopBreakpoint\|NavigationRail" lib`). Vérification : chaque occurrence trouvée est expliquée (la détection paysage de `stock_screen.dart` utilise déjà `Platform.isAndroid`, hors périmètre de cette exigence)

## 2. Aligner ARCHITECTURE.md (Windows et Linux)

- [x] 2.1 Dans `ARCHITECTURE.md`, section « Responsive layout », remplacer les commentaires `// Windows ≥ 600px` et `// Windows < 600px` par `// Windows, Linux ≥ 600px` et `// Windows, Linux < 600px`. Vérification : `grep -n "Windows, Linux" ARCHITECTURE.md` affiche les deux lignes, et `git diff ARCHITECTURE.md` ne montre que ces deux lignes

## 3. Valider le delta de spec

- [x] 3.1 Lancer `openspec validate align-adaptive-navigation-spec --strict` puis `openspec validate --specs`. Vérification : aucune erreur
- [x] 3.2 Lancer `cmd.exe /c C:\src\flutter\bin\flutter.bat analyze` et `cmd.exe /c C:\src\flutter\bin\flutter.bat test --exclude-tags=golden` (aucun code modifié, contrôle de non-régression avant archivage). Vérification : 0 issue, 0 échec

## Workflow follow-up

- Archivage par le skill `openspec-archive-change`, en 5 temps tracés en fin de ce fichier (validation des specs, alignement PRD/ARCHITECTURE/specs/code, tests réellement exécutés + `method-guard.py --verifier`, test de suffisance des specs par un agent frais sans accès au code, confirmation explicite).
- Le test de suffisance est ici le cœur du change : l'agent frais, ne lisant que `stock-view`, `linux-platform` et `ARCHITECTURE.md`, doit déduire la règle « Android toujours barre du bas ; desktop barre latérale dès 600 px ».
