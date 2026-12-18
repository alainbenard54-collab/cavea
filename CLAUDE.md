# CLAUDE.md — Cavea

## Contexte

Application Flutter de gestion de cave à vin personnelle, un seul code pour Windows
(cible principale), Linux et Android. Ni serveur ni hébergement : les données vivent dans
un fichier SQLite local (`cave.db`), partageable entre appareils via une API cloud (Google
Drive ou Dropbox). Pile : Flutter 3.44.9, drift, Riverpod, go_router, Material 3.

Les décisions de fond vivent dans `PRD.md` (fonctionnel) et `ARCHITECTURE.md`
(technique) — ce fichier n'en est qu'un résumé opérationnel. **En cas de divergence
détectée entre ce fichier, PRD.md, ARCHITECTURE.md ou le code, signaler explicitement et
proposer une mise à jour du document concerné avant de continuer.**

## Rattachement au référentiel

Ce projet applique le référentiel de méthode commun aux projets Claude Code (section à
conserver : une session qui a perdu sa mémoire la lit pour savoir quelle méthode
s'applique) :
- Référentiel : `/mnt/d/ia/claude/claude-project-standards` — dépôt
  `https://github.com/alainbenard54-collab/claude-project-standards`
- Version à laquelle ce projet est conforme : `2026-12-17-3` (évolutions postérieures :
  `livrables/journal-des-evolutions.md` du référentiel)
- Dernière vérification complète (`/checkup`) : `2026-12-18` (version `2026-12-17-3`)

Ne changer la version déclarée qu'après avoir appliqué, ou écarté par écrit, chaque
évolution postérieure du journal. La ligne de la dernière vérification complète ne change
qu'à la fin d'un `/checkup` complet, avec l'accord de l'utilisateur, sous la forme
`AAAA-MM-JJ` (version `<version>`) ; appliquer des évolutions ne la change pas. Au-delà
de 3 mois, un rappel de lancer `/checkup` s'affiche au début de chaque session.

Le tableau ci-dessous fait foi pour les écarts assumés de ce projet
(`livrables/delta-par-projet.md` du référentiel n'en est qu'un relevé, et tient en plus
les écarts encore ouverts). Une ligne par écart accepté par l'utilisateur : le point
entre accents graves, sa justification (obligatoire) et la date d'accord.

### Écarts assumés

| Point | Justification | Accepté le |
|---|---|---|
| `settings-droits-projet` | `.claude/settings.json` garde les droits propres au projet en plus de ceux du gabarit (le gabarit est un point de départ, pas un plafond pour un projet mature), avec la syntaxe `Bash(xxx:*)` déjà utilisée dans le fichier | 2026-12-18 |
| `golden-windows-local` | Références golden générées et vérifiées sur Windows, en local, hors CI : le rendu des polices dépend de l'OS, la CI Linux ne peut pas les comparer | 2026-12-18 |
| `tests-widget` | Pas de tests de widget pour cette petite application personnelle : les règles d'interface restent vérifiées à la main, en plus des golden tests et des tests de logique | 2026-12-18 |

## Fichiers de référence

| Fichier | Rôle |
|---|---|
| `PRD.md` | Cadrage fonctionnel — MVP/V1/V2, hors périmètre |
| `ARCHITECTURE.md` | Choix techniques et justifications |
| `INSTALLATION.md` | Commandes de build/test/release — référence unique, ne pas dupliquer ailleurs |
| `README.md` / `README.fr.md` | Point d'entrée public sur GitHub (installation utilisateur, build de développement) |
| `DEPLOY_LINUX.md` | Guide d'installation et de configuration pour l'utilisateur Linux |
| `docs/` | Site publié sur `cavea.abapps.fr` (GitHub Pages) : documentation, CSV exemple, politique de confidentialité |
| `scripts/release_notes_*.md` | Notes de release bilingues, une par version |
| `.local/` | Notes et scripts de travail non versionnés |
| `openspec/` | Specs et changes — voir workflow ci-dessous |

## Conventions essentielles

- **Langue** : français pour tout ce qui s'adresse à un humain (documentation, commits,
  UI), anglais pour les identifiants de code (variables, fonctions, noms de fichiers).
- **Commits** : l'utilisateur est toujours l'auteur principal. Claude n'apparaît qu'en
  `Co-Authored-By: Claude <noreply@anthropic.com>`. Ne jamais modifier `user.name` /
  `user.email` git, ne jamais utiliser `--author`. Claude peut committer en autonomie
  quand c'est nécessaire ou explicitement demandé. Message de commit au format
  Conventional Commits (`feat:`/`fix:`/`refactor:`/`test:`/`chore:`/`docs:`/`ci:`).
  Commits atomiques : un changement logique complet par commit, tests inclus dans le
  même commit que le code qu'ils couvrent. Identité git : adresse masquée fournie par
  GitHub (forge publique), réglée par l'utilisateur.
- **Push** : toujours demander une validation explicite avant tout push, sans exception
  — jamais d'autonomie sur le push, même après des tests validés.
- **Stratégie de branche** : travail direct sur la branche principale (usage solo, pas de
  branches) : `main`.
  Dès que `git log` révèle plusieurs auteurs de commits distincts, **le signaler
  explicitement** et proposer de définir des règles de collaboration (branches de
  feature, PR, revue avant merge) — ne pas attendre qu'on le demande.
- **Ne jamais décider seul** sur un sujet à fort impact (choix de conception,
  d'architecture, de périmètre, de terminologie, de structure de données) : proposer les
  options avec avantages/inconvénients et attendre la validation explicite. Ne jamais
  "combler les blancs" de façon autonome, y compris sur une "Open Question" explicitement
  posée dans une spec.
- **Signaler, ne pas corriger silencieusement** : si une incohérence est détectée entre
  deux artefacts (PRD, ARCHITECTURE, specs, code, CLAUDE.md), la formuler explicitement
  avant d'agir.
- **Ne jamais affirmer un statut "validé"/"tests ✅" sans avoir réellement ré-exécuté la
  vérification** au moment de l'écrire (un statut qui se périme silencieusement est pire
  qu'une absence de statut).
- **Message qui semble coupé** (phrase interrompue, numérotation qui s'arrête, point
  attendu sans réponse) : ne rien exécuter, dire que le message semble coupé et demander
  la suite.
- **Comptes rendus compréhensibles sans contexte** : pour chaque constat d'une revue
  (`/code-review` ou autre), dire le problème, ce qu'il entraîne avec un exemple, et la
  correction proposée, sans jargon. Toute étape ou décision citée l'est avec son titre et
  ce qu'elle fait, jamais un simple numéro. Séparer « pour information » de « à
  décider », et ne présenter comme choix que ce qui en est un.
- **Panne visible avec piste** : tout mécanisme automatique conçu pour le projet
  (consigne, script, sauvegarde) qui ne peut pas agir le signale à l'utilisateur, là où
  il le voit (au démarrage suivant si l'échec survient en fin de session), avec une
  piste pour y remédier ; il ne reste muet que hors de son périmètre.
- **Prévenir avant une observation** : avant une action dont l'utilisateur devra
  rapporter le résultat (nombre de demandes d'accord, message affiché), lui dire dans le
  message qui précède quoi regarder, puis lancer l'action.
- **Fichiers de méthode** (`.claude/settings.json`, scripts de `.claude/hooks/`,
  `CLAUDE.md`, `.claude/rules/*.md`, `.gitignore` et ceux de `.claude/` et `.local/`,
  `openspec/config.yaml`) : avant toute modification, expliquer dans le message ce
  qu'elle change et pourquoi — la demande d'accord de la protection de la méthode montre
  à l'utilisateur ce qui change, pas la raison ; sans raison, il refuse. Ne jamais les
  modifier par une commande shell (`sed`, `cp`, redirection, script) : uniquement avec
  les outils de modification de fichier, seuls à déclencher cette demande d'accord.
  Seule exception : recopier tel quel un original du référentiel (ex. un script de
  `.claude/hooks/`) par `cp`, puis confirmer par `cmp` que la copie est identique.

---

## Workflow de développement

| Étape | Outil | Déclencheur |
|---|---|---|
| Explorer/clarifier | skill `openspec-explore` | Avant toute proposition sur un sujet ambigu |
| Proposer un change | skill `openspec-propose` | Avant tout développement significatif |
| Revue d'architecture | agent `architecture-reviewer` (`.claude/agents/`) | Avant l'implémentation, sur un choix de conception structurant : stockage/sync/verrou, schéma drift, nouvelle plateforme, dépendance structurante, règles métier de stock (critères détaillés dans la description de l'agent) |
| Implémenter | skill `openspec-apply-change` | Après validation de la spec |
| Réviser un change en cours | skill `openspec-update-change` | Une décision nouvelle doit être intégrée aux artefacts déjà écrits (proposal/design/tasks) d'un change existant, sans toucher au code — préférer ce skill à une édition manuelle des fichiers, pour rester cohérent avec le workflow openspec |
| Revue de code | skill `/code-review` | Avant tout commit qui touche du comportement ou une surface sensible (logique métier, schéma de données, appel externe, auth/sécurité). Dispense possible uniquement pour typo/doc/formatage/renommage sans impact comportemental — dans le doute, faire la revue. **Invocation strictement manuelle** : ce skill refuse tout appel par le modèle (`disable-model-invocation`) — au déclencheur, demander à l'utilisateur de taper `/code-review` lui-même, ne jamais tenter de l'invoquer via l'outil Skill même après accord explicite. **Le déclencheur nomme explicitement le signal réel à ne pas suivre aveuglément** : la fin d'implémentation annoncée par `openspec-apply-change` (message-type « All tasks complete! Ready to archive this change ») est un signal de progression de l'outil, pas une autorisation à committer ou archiver sans avoir vérifié ce critère de risque — ce skill vendor ne mentionne jamais la revue de code et est régénéré par `openspec update`/`init`, donc non fiable comme seul rappel. Un hook de rappel systématique existe en filet indépendant (voir `.claude/settings.json`). |
| Revue sécurité | skill `security-review` | Uniquement quand le changement touche auth/secrets/accès/données sensibles — pas à chaque push. En complément, passe complète avant toute release (voir `INSTALLATION.md`) |
| Synchroniser les specs | skill `openspec-sync-specs` | Dès qu'un delta spec existe, sans attendre l'archivage — valeur surtout utile si plusieurs changes restent ouverts en parallèle (`openspec archive` met de toute façon à jour les specs principales à la clôture) |
| Archiver | skill `openspec-archive-change` | Une fois le change conforme aux specs, en 5 temps : (1) `openspec validate --specs` ; (2) alignement PRD/ARCHITECTURE/specs/code ; (3) exécution réelle de la commande de test déclarée, pas seulement une case cochée dans `tasks.md`, et de la vérification complète des points protégés (`python3 -B .claude/hooks/method-guard.py --verifier`), qui ne doit signaler aucun point manquant ; (4) test de suffisance des specs — sur les changes avec une vraie décision de conception, faire vérifier par un agent frais sans accès au code (ne lui donner que specs + PRD/ARCHITECTURE) qu'il pourrait en déduire une implémentation équivalente ; (5) message de confirmation explicite résumant la vérification, jamais un archivage silencieux. Avant le commit d'archivage, une section finale du `tasks.md` du change garde la trace écrite de ces 5 étapes et de leur résultat |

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

## Sécurité

- Secrets : `.env`, `.env.*` toujours gitignorés (exception `.env.example` versionné).
- **`.env.example` à jour en continu** : toute nouvelle variable lue dans le `.env`
  (`lib/core/config_service.dart`) est ajoutée à `.env.example` dans le **même commit**
  que le code qui l'introduit.
- Fichiers secrets locaux, jamais committés (listés dans `.gitignore` et
  `INSTALLATION.md`) : `dart-defines.json`, identifiants OAuth
  (`google_desktop_secrets.json`, `dropbox_desktop_secrets.json`,
  `android/app/google-services.json`, `assets/secrets/`), keystore et
  `android/key.properties`.
- Les identifiants OAuth embarqués dans l'application (dart-defines, `assets/secrets/`)
  sont de type « application installée » : considérés comme lisibles dans le binaire
  distribué. Jamais de vrai secret serveur ni de jeton utilisateur à ces endroits. Les
  jetons utilisateur sont stockés uniquement via `flutter_secure_storage`.

## Couplages inter-projets

Aucun couplage avec un autre projet. Le site `docs/` (cavea.abapps.fr) et les CSV exemple
qu'il publie vivent dans ce dépôt.

## Ce qu'il ne faut pas faire

- Ne pas bypasser les hooks pre-commit (`--no-verify`).
- Ne jamais faire `git push --force` sans confirmation explicite très appuyée (opération
  destructive : peut remplacer de force l'historique distant et effacer silencieusement
  des commits déjà poussés par quelqu'un d'autre).
- Ne pas committer ce projet depuis Git pour Windows, ni y lancer Claude Code côté
  Windows : les liens OpenSpec 2.x de `.claude/skills/`, créés sous WSL, y sont
  illisibles — travailler depuis WSL uniquement `[TRANSITOIRE — à retirer quand tous les
  projets seront en 2.x]` (voir `referentiel-standardise.md` §4, période de transition).
- Flutter n'est installé que côté Windows (`C:\src\flutter`). Depuis WSL, le lancer
  uniquement par `cmd.exe /c C:\src\flutter\bin\flutter.bat <commande>` — jamais un
  Flutter / Dart Linux sous WSL. Ne jamais lancer `flutter channel`, `flutter upgrade`,
  ni `flutter test --update-goldens` sans accord de l'utilisateur. Les builds de release
  sont faits par l'utilisateur (`INSTALLATION.md`).

## Références

- Mémoire Claude Code de ce projet : gérée automatiquement, ne pas la dupliquer ici.
  Sauvegardée dans `.local/memoire-claude/` (non versionné) à la fin de chaque session et
  restaurée au démarrage si elle est vide, par les consignes `SessionEnd`/`SessionStart`
  de `.claude/settings.json` et le script `.claude/hooks/memoire-claude.sh`. Pour
  effacer vraiment toute la mémoire, vider aussi `.local/memoire-claude/`.
- Hook de rappel `/code-review` avant tout commit : voir `.claude/settings.json` et le
  script `.claude/hooks/code-review-gate.py` qu'il invoque ; quand la protection de la
  méthode est active, c'est `method-guard.py` qui fait ce rappel, dans l'unique demande
  du commit.
- Protection de la méthode : `.claude/hooks/method-guard.py`, lancé par
  `.claude/settings.json` avant toute modification de fichier et avant tout commit
  (règle « protéger la méthode », `referentiel-standardise.md`).
- Les trois scripts de `.claude/hooks/` sont des copies des gabarits du référentiel
  (`livrables/gabarits/hooks/`) : ne pas les modifier ici, modifier l'original puis le
  recopier tel quel.
- Agent `architecture-reviewer` : `.claude/agents/architecture-reviewer.md`, propre à
  ce projet (instancié depuis le gabarit du référentiel).
- MCP configurés : voir `.mcp.json` (Context7, documentation à jour des bibliothèques).

---

## Pile technique

| Couche | Choix | Notes |
|---|---|---|
| Framework | Flutter 3 (Dart) | Un seul code pour desktop + mobile |
| Base de données | drift (SQLite) | ORM typé, migrations déclaratives, streams réactifs |
| Gestion d'état | Riverpod | S'intègre naturellement aux streams drift |
| Navigation | go_router | Déclaratif, gère les routes desktop et mobile |
| UI | Material 3 | NavigationRail sur desktop (Windows et Linux, fenêtre ≥ 600px) / barre du bas sur Android, toujours (voir « Android — barre de navigation »). Tableau du stock affiché quand la zone de contenu ≥ 640px (mesurée via LayoutBuilder, hors largeur de la NavigationRail). |

Ne pas introduire d'autre solution de gestion d'état (Provider, BLoC, GetX) ou de navigation sans décision explicite.

---

## Modes de déploiement — déterminants pour les décisions de stockage

### Mode 1 — Desktop local (Windows + Linux)
- Accès direct `dart:io` à `cave.db` sur le système de fichiers local
- Pas de StorageAdapter, pas de sync, pas de verrou — copie unique, toujours ouverte directement
- Aucune dépendance cloud, aucun identifiant requis
- Linux : nécessite le scaffold `flutter create --platforms=linux .` + `libsecret-1-dev` dans `linux/CMakeLists.txt`

### Mode 2 — Partagé (toute combinaison d'appareils)
- **Toute combinaison** d'appareils partageant le même `cave.db` via une API cloud : Windows+Windows, Android+Android, Windows+Android, Linux+Windows, etc.
- Sync semi-automatique : download + lock auto au démarrage, upload + unlock auto à la fermeture. Sync manuelle disponible en cours de session via un bouton.
- L'interface `StorageAdapter` abstrait le backend cloud (Google Drive MVP, Dropbox V1)
- Nécessite la configuration des identifiants OAuth sur chaque appareil participant (projet GCP + identifiants par plateforme)
- Ce qui définit ce mode est **le partage entre appareils**, pas le type d'appareil

### Mode 3 — Android local (identique au Mode 1, sur Android) — ✅ implémenté v1.2
- `path_provider` (`getApplicationDocumentsDirectory()`) pour localiser `cave.db` — chemin géré en interne, invisible pour l'utilisateur
- Pas de StorageAdapter, pas de sync, pas de verrou — miroir exact du Mode 1 sur Android
- Aucun compte cloud requis
- Wizard : carte "Mode local (Android)" affichée en premier sur Android, passe directement à la confirmation sans saisie de chemin
- Boutons disquette (sauvegarde) et quitter (flèche rouge) absents : ils sont conditionnés à `syncService.isActive == true`, qui est `false` en mode local

---

## Règles de stockage — à appliquer strictement

- Le Mode 2 **doit** accéder au stockage partagé uniquement via l'API cloud — jamais via `dart:io` sur un dossier synchronisé localement. Cela casserait Android.
- Les Modes 1 et 3 utilisent uniquement le stockage local direct — jamais de StorageAdapter ni de SyncService.
- `StorageAdapter` est le contrat entre `SyncService` et le backend cloud. Ne pas contourner cette abstraction.
- `DriveStorageAdapter` et `DropboxStorageAdapter` sont les implémentations concrètes — elles encapsulent OAuth et les appels d'API. `SyncService` ne doit pas savoir quel backend est utilisé.

---

## Modèle de données

Table unique `bouteilles`. Une ligne = une bouteille physique.

Champs principaux : `id` (UUID), `domaine`, `appellation`, `millesime`, `couleur`, `cru`, `contenance`, `emplacement`, `date_entree`, `date_sortie`, `prix_achat`, `garde_min`, `garde_max`, `commentaire_entree`, `note_degus`, `commentaire_degus`, `fournisseur_nom`, `fournisseur_infos`, `producteur`, `updated_at`.

**Règles métier :**
- `date_sortie` vide → bouteille en stock
- `date_sortie` renseignée → bouteille consommée / sortie
- Déplacer une bouteille = mettre à jour `emplacement` — ce n'est **pas** une sortie
- `emplacement` est une hiérarchie validée : `Niveau1` ou `Niveau1 > Niveau2 > Niveau3`. Chaque niveau : lettres (accentuées comprises), chiffres, espaces internes, underscore `_`, tiret `-` ; doit commencer par un caractère alphanumérique. Séparateur : ` > ` (espace-chevron-espace). Validé par le `EmplacementValidator` partagé (`lib/shared/emplacement_validator.dart`), utilisé par le formulaire Déplacer (unitaire + lot), l'édition de bouteille, l'ajout en lot et l'import CSV.
- Maturité calculée à l'exécution : `millesime + garde_min/max` comparé à `DateTime.now().year`
- Niveaux de maturité : `tropJeune` (bleu) / `optimal` (vert) / `aBoireUrgent` (rouge) / `sansDonnee` (gris)
- Au sein de chaque niveau de maturité, tri d'urgence = `age - gardeMax` décroissant (plus élevé = plus en retard)

**Règles de protection des champs — déterminantes pour les formulaires d'édition :**

Ces champs ne doivent **jamais** apparaître dans un formulaire d'édition générique. Ils ne sont modifiables que par des actions dédiées :

| Champ | Protégé par |
|---|---|
| `id` | Jamais modifiable (clé primaire) |
| `updated_at` | Géré automatiquement par l'application |
| `date_sortie` | Uniquement via l'action « Consommer » |
| `note_degus` | Uniquement via l'action « Consommer » |
| `commentaire_degus` | Uniquement via l'action « Consommer » |

Tous les autres champs sont modifiables dans le formulaire d'édition complète d'une bouteille (fonctionnalité V1, pas MVP).

---

## Données exemple (cave vide)

Quand la cave est vide (sans filtre actif), l'état vide affiche deux boutons :
1. **"Importer les données exemple"** (FilledButton, principal) — télécharge et importe un CSV exemple depuis une URL publique (GitHub Pages). URL configurée via `dart-defines.json` : `SAMPLE_DATA_URL_FR` et `SAMPLE_DATA_URL_EN`. Si l'URL n'est pas configurée (`String.fromEnvironment` vide), seul le bouton CSV personnel est affiché.
2. **"Importer mes données"** (OutlinedButton) — navigue vers l'onglet `…` (Import/Export)

Fichier sample : `docs/sample/cavea_sample_fr.csv` et `docs/sample/cavea_sample_en.csv` — publiés sur `https://cavea.abapps.fr/sample/`. La langue de l'URL est choisie d'après `Localizations.localeOf(context).languageCode`.

Service : `lib/features/import_csv/sample_data_service.dart` — `SampleDataService.isConfigured` (bool statique) pilote l'affichage du bouton.

## Réinitialisation de la base

Accessible depuis le menu `…` → Import/Export, section **"Zone de danger"** en bas de l'écran (invisible en mode lecture seule). Dialogue de confirmation avant suppression. Appelle `BouteilleDao.deleteAll()`.

Choix de placement : l'onglet `…` (Données) gère les *opérations sur les données* (import, export, reset) ; les Paramètres gèrent la *configuration* (chemin, mode, langue). La réinitialisation est sémantiquement une opération sur les données, pas un paramètre.

## Ordre de développement du MVP

1. ✅ Modèle drift + import de `cave_clean.csv`
2. ✅ Vue stock + filtres (couleur multi-sélect, appellation, millésime, recherche texte, layout adaptatif, table desktop triable)
3. ✅ Maturité intégrée à la vue stock (colonne GARDE colorée + delta, FilterChips maturité multi-sélect, tri urgence secondaire — **pas d'écran séparé "Quoi boire ?"**)
4. ✅ `bottle-actions` : BottomSheet d'actions rapides sur clic bouteille (Déplacer + Consommer + accès fiche complète)
5. ✅ Ajout en lot (formulaire → N bouteilles identiques, répartition multi-emplacement)
6. ~~Changement d'emplacement~~ → fusionné dans `bottle-actions` (étape 4)
7. ✅ Mécanisme de sync (lock / download / upload) — Mode 2 Google Drive : syncOnStartup, crash recovery, lock tiers lecture seule, releaseIfNeeded à la fermeture, indicateurs AppBar, bascule Mode 1→2 dans Settings
8. ✅ Settings — implémenté et testé (T-7.1→T-7.9 OK) : chemin cave.db (Mode 1, file picker), couleur/contenance par défaut, listes de référence couleurs/contenances/crus éditables, listes fusionnées avec valeurs DB dans bulk-add

Ne pas implémenter de fonctionnalités V1 ou V2 avant que le MVP soit terminé.

---

## bottle-actions — spec décidée (étape 4 MVP)

Clic sur une ligne du stock → `BottomSheet` modal avec :

1. **Consommer** : date de consommation (défaut = aujourd'hui, modifiable via DatePicker pour déclaration tardive), note /10 optionnelle, commentaire de dégustation optionnel → `UPDATE date_sortie + note_degus + commentaire_degus`
2. **Consulter la fiche** : navigue vers `BottleDetailScreen` (lecture seule) via la route `/bottle/:id` — accessible en mode normal ET en mode lecture seule. Champs `note_degus` / `commentaire_degus` masqués si la bouteille est encore en stock (`date_sortie` vide).
3. **Déplacer** : saisie libre de l'emplacement avec autocomplétion sur les emplacements existants en base → `UPDATE emplacement` uniquement, pas de `date_sortie`
4. **Modifier la fiche** : navigue vers `BottleEditScreen` via la route `/bottle-edit/:id` — implémenté en V1. Champs protégés exclus (voir ci-dessus).
5. **Annuler** : ferme le BottomSheet

**Mode lecture seule** : quand `SyncReadOnly` est actif (lock détenu par un autre appareil), le BottomSheet affiche un message "Mode lecture seule — modifications indisponibles", l'action **Consulter la fiche** (accessible) et un bouton **Fermer**. Les actions Consommer, Déplacer, Modifier la fiche sont cachées.

---

## bulk-add — spec finale (étape 5 MVP ✅)

Formulaire d'ajout en lot : champs communs + quantité totale + section "Répartition" avec groupes dynamiques.

**Champs communs (tous non-protégés)** : `domaine`, `appellation`, `millesime`, `couleur`, `cru`, `contenance` (défaut "75 cl"), `prix_achat`, `garde_min`, `garde_max`, `commentaire_entree`, `fournisseur_nom`, `fournisseur_infos`, `producteur`, `date_entree` (défaut = aujourd'hui).

**Répartition** : liste de groupes `(quantité, emplacement)` avec autocomplétion emplacement. Contrainte : somme des quantités == quantité totale déclarée. Si un seul emplacement = une seule ligne. L'app crée N lignes indépendantes en base (1 ligne = 1 bouteille physique, UUID distinct par ligne).

**Autocomplétion champs texte** : domaine, appellation, cru, contenance, fournisseur_nom proposent les valeurs existantes en base (toutes bouteilles — stock ET consommées) via recherche plein texte contient. Les emplacements de répartition suivent le même principe.

**Validation garde** :
- Si `garde_min` et `garde_max` sont tous les deux renseignés : `garde_min ≤ garde_max` obligatoire (snackbar d'erreur sinon, insertion bloquée).
- Si l'un ou l'autre est vide : dialogue de confirmation avertit que la maturité ne pourra pas être calculée. L'utilisateur choisit "Confirmer sans garde" ou "Retour".

**Champs protégés exclus** : `id`, `updated_at`, `date_sortie`, `note_degus`, `commentaire_degus`.

---

## multi-sélection — spec implémentée (V1 ✅)

Appui long sur une ligne de la vue stock → **mode sélection**.

- Appui long désactivé quand `SyncReadOnly` (les deux actions disponibles — Déplacer, Consommer — sont bloquées en lecture seule, inutile d'entrer dans le mode)
- En mode sélection : tap bascule la coche, leading devient `Checkbox`, fond coloré sur les lignes sélectionnées
- `StockTable` (desktop ≥ 640px) : colonne checkbox en première position
- `BulkActionBar` (barre fixée en bas du Column) : compteur "N bouteille(s) sélectionnée(s)", boutons **Déplacer** / **Consommer** / ✕ Annuler
- **Déplacer** → `DeplacerBatchSheet` (emplacement + autocomplétion → `deplacerBouteilles` en transaction)
- **Consommer** → `ConsommerBatchSheet` (date + note + commentaire → `consommerBouteilles` en transaction)
- Annuler ou après action → `selectionProvider.reset()`, retour au mode normal
- `selectionProvider` est `.autoDispose` → sélection vidée automatiquement à la navigation

Fichiers : `lib/features/stock/selection_controller.dart`, `lib/features/stock/widgets/bulk_action_bar.dart`, `lib/features/stock/widgets/deplacer_batch_sheet.dart`, `lib/features/stock/widgets/consommer_batch_sheet.dart`.

---

## navigation-emplacement — spec implémentée (V1 ✅)

Onglet "Emplacements" (`Icons.shelves`, index 2) ajouté à `_DesktopRail` (Windows) et `_MobileBar` (Android). `_writeOnlyIndices = {1}` (Ajouter=1 uniquement — Emplacements=2, Historique=3, Données=4 toujours accessibles même en SyncReadOnly).

**Architecture** : `LocationTreeScreen` est un seul `ConsumerStatefulWidget` qui gère toute la navigation en interne (pas de `Navigator.push`). La NavigationRail/BottomBar reste donc toujours visible à tous les niveaux de l'arbre.

**État interne** : `List<String> _path` (labels du chemin depuis la racine), `bool _showingBottleList`, `bool _directOnly`. `_findCurrentNode(tree, _path)` reconstruit le nœud courant à chaque rebuild depuis le stream drift → données toujours fraîches après Déplacer/Consommer.

**Fil d'ariane cliquable** : AppBar title = `_buildBreadcrumb()` — "Emplacements" toujours présent en racine, segments intermédiaires cliquables (sautent directement à ce niveau), dernier segment non-cliquable (niveau courant).

**Statistiques** : agrégation Dart récursive depuis `buildTree(List<LocationLeaf>)` — toujours inclut les sous-emplacements. Format : `"N bouteille(s) (NN €)"` ou `"N bouteille(s) (NN €) dont K sans prix"` quand la somme est partielle.

**Mix nœuds + bouteilles directes** : si un nœud parent contient à la fois des sous-emplacements ET des bouteilles rattachées directement, les deux sont affichés — sous-nœuds d'abord, puis tuile "Directement dans cet emplacement".

**Liste de bouteilles** (`_BottleListBody`) : trailing = badge maturité compact ("Optimal" vert / "Trop jeune" bleu / "À boire !" rouge) — l'emplacement n'est pas affiché (redondant avec le fil d'ariane). Multi-sélection (Déplacer/Consommer en lot) et BottomSheet d'actions, désactivés en SyncReadOnly.

**Back Android** : `PopScope(canPop: !_canGoBack)` intercepte le bouton back système pour naviguer dans l'arbre avant de remonter à la navigation principale.

Fichiers : `lib/features/locations/location_tree_screen.dart`, `location_node.dart`, `location_node_tile.dart`, `location_provider.dart`. DAO : `watchLocationStats()` + `watchBouteillesParEmplacement()` dans `bouteille_dao.dart`.

---

## Mode lecture seule — règles UI (Mode 2)

Quand `SyncService` est en état `SyncReadOnly` (lock détenu par un autre appareil) :

| Élément | Comportement |
|---|---|
| Navigation "Ajouter" | Grisée — tap bloqué avec snackbar "Indisponible en mode lecture seule" |
| Navigation "Données" | Accessible — seul le bouton "Importer" interne est grisé |
| BottomSheet bouteille | Affiche uniquement "Mode lecture seule" + bouton Fermer |
| Bouton "Synchroniser" | Caché (déjà absent quand `!isWriteMode`) |
| Multi-sélection (appui long) | Désactivé — `onLongPress: null` passé aux widgets |
| Onglet Stock | Entièrement accessible en lecture |
| Onglet Paramètres | Accessible (peut changer de mode) |

---

## Android — barre de navigation

Sur Android, l'app utilise **toujours** `_MobileBar` (barre en bas), quel que soit l'orientation : on y présume un écran de petite taille. `_DesktopRail` (NavigationRail) est réservé au desktop — Windows et Linux, usage présumé sur un écran de taille confortable — dès que la fenêtre fait au moins 600 px de large (en dessous, `_MobileBar` aussi). Règle dans `lib/shared/adaptive_layout.dart` : `final useRail = isDesktop(context) && !isAndroid;` (`isAndroid = Platform.isAndroid`). **Ne pas revenir à la détection par largeur seule** : en paysage un téléphone Android dépasse 600 dp, ce qui déclencherait `_DesktopRail` par erreur.

`_MobileBar` est organisée en 3 zones : gauche (icônes sync contextuelles Mode 2), centre (Stock + Ajouter), droite (Import + Paramètres). Les icônes Ajouter et Import affichent un badge cadenas orange 11px quand `SyncReadOnly` ; le tap déclenche toujours la snackbar "Indisponible".

## Android — layout landscape

En orientation paysage sur mobile, les filtres (couleur, maturité, appellation, millésime) sont collapsibles via un toggle "Filtres / Filtres actifs" affiché sous la SearchBar. La SearchBar reste toujours visible.

Détection dans `stock_screen.dart` : `Platform.isAndroid && MediaQuery.of(context).orientation == Orientation.landscape`. **Ne pas utiliser `!isDesktop(context)`** : en paysage un téléphone Android a une largeur ≥ 600 dp, ce qui fait retourner `true` à `isDesktop()` et empêche la détection.

## Écran Stock — layout filtres/liste

Le `Column` de `stock_screen.dart` utilise **`LayoutBuilder` + `ConstrainedBox(maxHeight: constraints.maxHeight / 2)`** pour la zone filtres, et `Expanded` pour la liste. **Ne jamais revenir à `Flexible(flex:1)` + `Expanded(flex:1)`** : ce pattern partage l'espace 50/50 fixe — quand les filtres prennent moins que la moitié, l'excédent devient une zone blanche en bas de liste plutôt que d'agrandir la liste.

`BouteilleListTile` utilise `dense: true` (52 dp/ligne au lieu de 72 dp par défaut). `ListView.builder` (portrait) et `ListView.separated` (table desktop) ont `padding: EdgeInsets.zero` pour éviter les insets automatiques de `MediaQuery`.

## Android — libération du lock à la fermeture

Le verrou n'est **jamais libéré sur les événements de cycle de vie Android** (`paused`, `resumed`, `detached`). Raisons :

1. L'OS tue le process quelques ms après `paused` — les requêtes HTTP (upload + delete lock) n'ont pas le temps de terminer.
2. Des sous-activités système (FilePicker, feuille de partage, basculement d'app) envoient aussi `paused` puis `resumed` : libérer/reprendre le lock à ces moments créait un yoyo inutile et des faux positifs "Cave utilisée par un autre appareil".

**Comportement retenu :**
- Le lock reste dans le partage après toute fermeture Android (bouton Home, task switcher, kill OS).
- **Bouton "Quitter"** dans `_MobileBar` (mode écriture) = seul chemin de sortie propre sur Android : upload + unlock + `finishAndRemoveTask()` via MethodChannel (`com.cavea.cavea/app_control` dans `MainActivity.kt`). Cette API est la seule qui ferme l'Activity **et** retire l'app de la liste des apps récentes. `exit(0)` reste en filet de sécurité si le channel échoue.
- Au prochain démarrage, si le lock appartient à notre appareil, résolution silencieuse (upload local → lock conservé) sans dialog "Session interrompue". Le dialog crash recovery reste affiché uniquement sur PC (Windows), où `didRequestAppExit()` intercepte la fermeture et les requêtes ont le temps de terminer.

---

## settings — implémenté (étape 8 MVP)

Écran de configuration accessible depuis la navigation principale. Sections dans l'ordre d'affichage :

**1. Emplacement de la cave (Mode 1 uniquement)**
- Affiche le dossier courant contenant `cave.db`
- Bouton "Modifier" → `FilePicker.platform.getDirectoryPath()` → sauvegarde dans ConfigService → snackbar "redémarrez l'application"

**2. Ajout en lot — valeurs par défaut**
- `couleur_defaut` : dropdown depuis `ConfigService.refCouleurs` — pré-sélectionné dans le formulaire si la valeur est présente dans la liste
- `contenance_defaut` : champ texte — pré-rempli dans le formulaire
- Persistés dans SharedPreferences via `ConfigService.saveBulkAddDefaults()`

**3. Listes de référence**
- Trois listes éditables (chips supprimables + champ "Ajouter") : **Couleurs**, **Contenances**, **Crus**
- Valeurs builtin par défaut (si jamais modifiées par l'utilisateur) :
  - Couleurs : Blanc, Blanc effervescent, Blanc liquoreux, Blanc moelleux, Rosé, Rosé effervescent, Rouge
  - Contenances : 37,5 cl, 50 cl, 75 cl, 1,5 L (magnum)
  - Crus : 1ER CRU, CRU BOURGEOIS, CRU CLASSE, GRAND CRU, GRAND CRU CLASSE, SECOND VIN
- Dans le formulaire bulk-add : liste affichée = union(liste de référence, valeurs existantes en base). Les valeurs de référence apparaissent en tête de liste.

**4. Mode de synchronisation**
- Affichage du fournisseur actif : "Google Drive" ou "Dropbox" (Mode 2)
- Bouton **"Revenir en local"** (`_deactivate`) — désactivé sur Android : signOut, `storageMode = 'local'`, conserve `dbPath`, snackbar "Mode local activé" — pas de wizard
- Bouton **"Changer de fournisseur"** (`_changeProvider`) — disponible sur toutes les plateformes : signOut, `configService.reset()`, relance le wizard (`context.go('/setup')`) pour reconfigurer le mode et le fournisseur

**5. À propos**
- Version, licence, lien vers les licences des dépendances
- Bouton "Documentation" → ouvre `https://cavea.abapps.fr/{fr|en}/` dans le navigateur selon la langue courante de l'app (`url_launcher`, `LaunchMode.externalApplication`)

---

## Fonctionnalités V1 (post-MVP — ne pas implémenter avant la fin du MVP)

- ✅ **Édition complète d'une bouteille** : formulaire avec tous les champs non protégés modifiables. Accessible depuis le BottomSheet "Modifier la fiche" via `/bottle-edit/:id`. DropdownMenu filtrable pour couleur/cru/contenance, DatePicker pour date_entree, autocomplétion RawAutocomplete, bouton restore ↩.
- ✅ **Fiche lecture seule** d'une bouteille : `BottleDetailScreen` via route `/bottle/:id`, même présentation que `BottleEditScreen` (OutlineInputBorder, IgnorePointer), badge maturité coloré, section Consommation masquée si bouteille en stock. Accessible depuis le BottomSheet ("Consulter la fiche") en mode normal ET SyncReadOnly. Fix associé : `garde_min=0` désormais valeur légitime (buvable dès le millésime).
- ✅ **Multi-sélection de bouteilles** : appui long → mode sélection → barre d'actions contextuelle → **Déplacer** (même emplacement pour toutes) ou **Consommer** (même date/note/commentaire pour toutes). Désactivé en SyncReadOnly (appui long ignoré). Voir section ci-dessous et ARCHITECTURE.md "Multi-sélection".
- ✅ **Bouton quitter Android (Mode 2, mode écriture)** : quand `_MobileBar` est en mode écriture, bouton "Quitter" qui déclenche `tryRelease()` (upload + unlock, peut lever une exception) puis `_closeApp()` → `finishAndRemoveTask()` via MethodChannel (retire l'app des apps récentes). Dialogue de confirmation + dialogue d'erreur si upload échoue. Voir ARCHITECTURE.md section "Quitter Android en mode écriture".
- ✅ **Navigation par emplacement** : onglet "Emplacements" (`Icons.shelves`, index 2) dans `_DesktopRail` et `_MobileBar`. Voir ARCHITECTURE.md section "Navigation par emplacement".
- ✅ **Internationalisation (i18n)** : `flutter_localizations` + fichiers ARB (`lib/l10n/app_fr.arb`, `lib/l10n/app_en.arb`). Détection automatique langue système + sélection manuelle dans paramètres. Voir ARCHITECTURE.md section "Internationalisation".
- ✅ **Historique des consommations** : liste bouteilles consommées, tri par date, recherche texte, BottomSheet détail + Réhabiliter, badge maturité masqué sur bouteilles consommées
- ✅ **Export CSV** : onglet "Données" (index 4, accessible en SyncReadOnly) — export CSV UTF-8 BOM, tous les champs dont `updated_at`, séparateur configurable (`;` / `,` / tabulation), scope stock seul ou tout. Windows : FilePicker `saveFile()`. Android : FilePicker save + `share_plus` partage. Import mis à jour : séparateur configurable, `updated_at` préservé si présent. Fix Android : le verrou n'est plus libéré sur `AppLifecycleState.paused` (évitait le yoyo lock/unlock lors de FilePicker ou basculement d'app).
- ✅ **Support Dropbox** : `DropboxStorageAdapter` (PKCE OAuth, Windows + Android), sélecteur fournisseur dans wizard et Settings, `storageMode = 'dropbox'`
- ✅ **Support Linux** : Mode 1 (dart:io direct) + Mode 2 (OAuth loopback Drive + Dropbox, libsecret). Scaffold `linux/` généré via `flutter create --platforms=linux .` + `libsecret-1-dev` dans CMakeLists. Packaging : `./scripts/build_linux.sh [appimage|deb|all]`.
- ✅ **Tests unitaires et d'intégration** : couverture complète des couches logiques non-UI. 8 fichiers de test, 121+ cas. Périmètre : `bouteille_dao` (méthodes batch, streams, distinct), `csv_parser`, `import_service`, `csv_export_service`, `bulk_add_controller`, `location_node`, `stock_controller` (inclut locale_formatting), `maturity_service`. Helpers : `test/helpers/fake_app_localizations.dart`. Icône app générée via `flutter_launcher_icons` + Pillow : `assets/icons/cave_simple_fullbg.png` (bordeaux sans coins blancs), multi-size ICO Windows (16/32/48/64/128/256 px).
- ✅ **Golden tests (non-régression visuelle)** : package [Alchemist](https://pub.dev/packages/alchemist), référence unique Windows (tolérance 0%), premier jeu sur Stock (table + liste), Emplacements (vue racine), Fiche bouteille + BottomSheet actions, Formulaire bulk-add. Structure `test/golden/<écran>/` (harnais partagé `golden_harness.dart`), régénération via `flutter test --update-goldens`. Câblage CI (`ci.yml`) volontairement hors périmètre — voir ARCHITECTURE.md.
- ✅ **Mise à jour Flutter** vers la version stable courante — Flutter 3.44.9, Dart 3.12.2

---

## Bump de version — règle obligatoire

À chaque changement de version, **6 fichiers doivent être mis à jour simultanément** :

| Fichier | Champ |
|---|---|
| `pubspec.yaml` | `version: X.Y.Z+N` |
| `windows/packaging/cavea.iss` | `#define MyAppVersion "X.Y.Z"` |
| `scripts/build_linux.sh` | `VERSION="X.Y.Z"` |
| `lib/l10n/app_fr.arb` | `"aboutVersion": "Version X.Y.Z"` |
| `lib/l10n/app_en.arb` | `"aboutVersion": "Version X.Y.Z"` |
| `lib/features/settings/settings_screen.dart` | `applicationVersion: 'X.Y.Z'` (passé à `showLicensePage`) |

Le `versionCode` (`+N`) est incrémenté à chaque build uploadé sur le Play Store. Les autres fichiers n'utilisent que `X.Y.Z`. Les fichiers `lib/l10n/app_localizations_fr.dart`/`_en.dart` sont générés automatiquement depuis les `.arb` (`generate: true` dans `pubspec.yaml`) — ne jamais les éditer à la main, ils se régénèrent au prochain `flutter pub get`/build.

Le dossier `installer/` (script Inno Setup legacy, distinct de `windows/packaging/cavea.iss`) a été supprimé — c'était un doublon non maintenu, non utilisé par la CI ni par la procédure de build de référence.

---

## Hors périmètre (ne pas implémenter)

- Gestion multi-utilisateur ou des accès concurrents
- Serveur backend ou base de données distante
- Normalisation relationnelle des domaines / appellations
- Plan visuel de la cave, drag & drop
- Champs d'œnologie avancés (robe, nez, bouche)
- Fonctionnalités complexes de ML / IA
- iOS (coût du compte Apple Developer)
