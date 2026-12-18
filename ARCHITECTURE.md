# ARCHITECTURE.md

Décisions techniques retenues pour l'application de gestion de cave à vin.

---

## Plateformes cibles

| Plateforme | Statut |
|---|---|
| Windows | Cible principale (desktop) — MVP ✅ |
| Android | Cible mobile — MVP ✅ |
| Linux | V1 ✅ — Mode 1 (dart:io direct), Mode 2 (OAuth loopback Drive + Dropbox), packaging AppImage/.deb |
| macOS | Non prioritaire |
| iOS | Hors périmètre (coût Apple Developer) |

---

## Stack technique

| Couche | Choix | Justification |
|---|---|---|
| Framework | **Flutter 3** (Dart) | Un seul codebase pour desktop et mobile |
| Base de données | **drift** (ex-moor) | ORM SQLite type-safe, migrations déclaratives, streams réactifs |
| State management | **Riverpod** | S'intègre naturellement avec les streams drift, testé, moderne |
| Navigation | **go_router** | Navigation déclarative, gère les routes desktop et mobile dans le même codebase |
| UI | **Material 3** | Composants adaptatifs (NavigationRail desktop, BottomNavigationBar mobile) |
| Stockage fichiers | **dart:io** (PC) + **path_provider** | Accès au système de fichiers local (voir section Stockage) |

---

## Modèle de données

Une seule table `bouteilles`. Une ligne = une bouteille physique.

| Champ | Type | Notes |
|---|---|---|
| `id` | TEXT (UUID) | Clé primaire |
| `domaine` | TEXT | |
| `appellation` | TEXT | |
| `millesime` | INTEGER | |
| `couleur` | TEXT | |
| `cru` | TEXT | nullable |
| `contenance` | TEXT | ex: "Bouteille 75 cL" |
| `emplacement` | TEXT | Hiérarchie texte : `Niveau1 > Niveau2 > Niveau3` |
| `date_entree` | TEXT | Format YYYY-MM-DD |
| `date_sortie` | TEXT | YYYY-MM-DD ou vide → vide = en stock |
| `prix_achat` | REAL | nullable |
| `garde_min` | INTEGER | années |
| `garde_max` | INTEGER | années |
| `commentaire_entree` | TEXT | nullable |
| `note_degus` | REAL | nullable |
| `commentaire_degus` | TEXT | nullable |
| `fournisseur_nom` | TEXT | nullable |
| `fournisseur_infos` | TEXT | nullable |
| `producteur` | TEXT | nullable |
| `updated_at` | TEXT | YYYY-MM-DD HH:MM:SS — pour sync future |

**Règles métier :**
- `date_sortie` vide → bouteille en stock
- `date_sortie` renseignée → bouteille consommée / sortie
- Déplacer une bouteille = modifier `emplacement`, pas une sortie
- Maturité calculée à la volée : `millesime + garde_min/max` vs année courante

---

## Modes de déploiement

### Mode 1 — PC seul (full local)

```
App Flutter Desktop
        ↓
   cave.db (local ou dossier Drive/Dropbox visible localement)
```

Pas d'application mobile. `cave.db` peut se trouver sur n'importe quel chemin local, y compris un dossier synchronisé par le client desktop de Drive/Dropbox/OneDrive — `dart:io` y accède de façon transparente.

---

### Mode 2 — Hybride PC + Mobile (cible principale)

```
App Flutter Desktop  ←→  cave.db (espace partagé)  ←→  App Flutter Android
```

Les deux apps sont issues du **même codebase Flutter**, compilées pour leur plateforme respective.

La synchronisation est manuelle et symétrique (voir section Synchronisation).

---

### Mode 3 — Android local (même logique que Mode 1, sur Android) — ✅ v1.2

```
App Flutter Android
        ↓
   cave.db (stockage interne : getApplicationDocumentsDirectory())
```

Même mécanique que Mode 1 : `dart:io` direct, pas de StorageAdapter, pas de verrou. Le chemin est résolu par `path_provider` au premier lancement et stocké en SharedPreferences (`db_path`). L'utilisateur ne voit pas le chemin physique.

**Wizard** : sur Android, la carte "Mode local (Android)" est affichée en premier (avant "Mode partagé"). La sélection déclenche `_selectLocalAndroid()` qui configure le chemin automatiquement et saute l'étape de saisie. L'étape confirmation n'affiche pas le chemin (non significatif pour l'utilisateur).

**Boutons sync** (`_MobileBar`) : absents — conditionnés à `syncService.isActive`, qui est `false` en mode local (pas d'adapter injecté).

---

## Mécanisme de synchronisation

Applicable aux modes 2 et 3. Le chemin vers le dossier partagé est **configurable dans les paramètres de l'app**.

### Séquence pour prendre la main

```
1. Vérifier cave.lock dans le dossier partagé
   → présent : ouvrir en lecture seule uniquement
   → absent  : continuer

2. Créer cave.lock (contenu : horodatage + identifiant appareil)

3. Copier cave.db du dossier partagé vers le stockage local de l'app

4. Travailler sur la copie locale
```

### Séquence pour libérer

```
5. Copier cave.db local vers le dossier partagé (écrasement complet)

6. Supprimer cave.lock

7. (Optionnel V1+) Comparer updated_at pour détecter les conflits
```

### Le mécanisme est identique sur toutes les plateformes

Que l'app tourne sur PC ou Android, la séquence lock/copie/travail/remplacement/unlock est la même. Ce qui diffère, c'est uniquement la **couche d'accès au stockage partagé** — pas le mécanisme lui-même.

---

## Stockage — couche d'accès selon le mode

### Mode 1 — PC seul (full local)

Pas de synchronisation. L'app travaille directement sur `cave.db` via `dart:io`. Aucun espace partagé, aucun outil tiers requis.

```dart
// Mode 1 : accès direct dart:io, pas de StorageAdapter
final db = drift.LazyDatabase(() async {
  final file = File('D:/cave/cave.db'); // chemin configurable
  return NativeDatabase(file);
});
```

Le fichier peut résider n'importe où sur le système de fichiers local. Il n'y a pas de lock, pas de copie — une seule copie de `cave.db`, toujours ouverte directement.

---

### Modes 2 et 3 — espace partagé via API cloud

Dès qu'un second appareil est impliqué, **l'accès au stockage partagé passe obligatoirement par l'API du service cloud** (Google Drive ou Dropbox). Il n'est pas requis d'installer un client de synchronisation local — l'app appelle l'API directement, que ce soit depuis PC ou Android.

Ce choix garantit une implémentation uniforme entre les deux plateformes : le `StorageAdapter` a la même interface et la même logique sur PC et sur Android, seules les clés OAuth diffèrent.

| Option | API | Complexité | Statut |
|---|---|---|---|
| **A** | Google Drive API (`googleapis` Dart) | Moyenne | Retenu |
| **B** | Dropbox API | Moyenne | Retenu |

> **Point ouvert #1** — choisir entre A et B (ou supporter les deux) avant de développer le mode synchronisé. Les deux suivent le même pattern `StorageAdapter`.

L'interface `StorageAdapter` est identique quel que soit le service :

```dart
abstract class StorageAdapter {
  Future<bool> isLocked();
  Future<void> writeLock(String deviceId);
  Future<void> deleteLock();
  Future<void> download(String localPath);   // cloud → local
  Future<void> upload(String localPath);     // local → cloud
}
```

Les implémentations concrètes (`DriveStorageAdapter`, `DropboxStorageAdapter`) encapsulent OAuth et les appels API — le `SyncService` n'en sait rien.

---

## Structure du projet

```
lib/
├── main.dart                    # AppWrapper (WidgetsBindingObserver, cycle de vie sync)
├── app/
│   ├── router.dart              # go_router — toutes les routes
│   └── theme.dart               # Material 3 theme
├── core/
│   ├── config_service.dart      # configuration persistante (SharedPreferences + .env)
│   ├── locale_formatting.dart   # formatage dates / nombres selon la locale active
│   ├── locale_provider.dart     # provider langue + sélection manuelle (Settings)
│   └── maturity/
│       └── maturity_service.dart  # calcul maturité (tropJeune/optimal/aBoireUrgent)
├── data/
│   ├── database.dart            # drift DB, définition des tables
│   ├── database.g.dart          # code généré drift
│   ├── providers.dart           # Riverpod providers (DB, DAO)
│   ├── daos/
│   │   └── bouteille_dao.dart   # requêtes CRUD + filtres + listes distinctes
│   └── tables/
│       └── bouteilles.dart      # définition table drift
├── features/
│   ├── bottle_actions/          # BottomSheet actions bouteille (Déplacer, Consommer, Modifier)
│   │   ├── bottle_actions_sheet.dart
│   │   └── widgets/
│   │       ├── deplacer_form.dart
│   │       └── consommer_form.dart
│   ├── bottle_detail/           # Fiche lecture seule d'une bouteille (V1)
│   │   └── bottle_detail_screen.dart
│   ├── bottle_edit/             # Écran d'édition complète d'une bouteille (V1)
│   │   └── bottle_edit_screen.dart
│   ├── bulk_add/                # formulaire ajout en lot
│   │   ├── bulk_add_screen.dart
│   │   ├── bulk_add_controller.dart
│   │   └── widgets/
│   │       └── repartition_row.dart
│   ├── export_csv/              # export CSV + onglet "Données" (import + export)
│   │   ├── csv_export_service.dart
│   │   ├── export_csv_screen.dart
│   │   └── import_export_screen.dart
│   ├── history/                 # historique des consommations (V1)
│   │   ├── history_screen.dart
│   │   ├── history_provider.dart
│   │   └── history_actions_sheet.dart
│   ├── locations/               # Navigation par emplacement — arbre hiérarchique (V1)
│   │   ├── location_tree_screen.dart  # écran unique avec nav interne (pas de Navigator.push)
│   │   ├── location_node.dart         # LocationNode, buildTree(), nodeStats()
│   │   ├── location_node_tile.dart    # LocationNodeTile + locationStatsLabel()
│   │   └── location_provider.dart     # locationLeavesProvider, locationBottleListProvider
│   ├── import_csv/              # parsing et import CSV
│   │   ├── import_csv_screen.dart
│   │   ├── import_service.dart
│   │   └── csv_parser.dart
│   ├── settings/                # paramètres : mode sync, à propos + lien documentation en ligne
│   │   └── settings_screen.dart
│   ├── setup/                   # wizard premier lancement
│   │   ├── setup_screen.dart
│   │   └── setup_controller.dart
│   └── stock/                   # liste stock + filtres + maturité + multi-sélection
│       ├── stock_screen.dart
│       ├── stock_controller.dart
│       ├── stock_table.dart         # table triable desktop (≥ 640px)
│       ├── bouteille_list_tile.dart
│       ├── selection_controller.dart  # SelectionState + SelectionController (autoDispose)
│       └── widgets/
│           ├── bulk_action_bar.dart      # barre contextuelle mode sélection
│           ├── deplacer_batch_sheet.dart # BottomSheet Déplacer en lot
│           └── consommer_batch_sheet.dart # BottomSheet Consommer en lot
├── services/                    # couche cloud / sync (Mode 2)
│   ├── storage_adapter.dart         # interface abstraite StorageAdapter
│   ├── drive_storage_adapter.dart   # impl. Google Drive (drive.file scope, dossier Cavea)
│   ├── dropbox_storage_adapter.dart # impl. Dropbox (PKCE OAuth, dossier Cavea)
│   └── sync_service.dart            # états SyncState, syncOnStartup(), releaseIfNeeded()
├── shared/
│   └── adaptive_layout.dart     # bascule desktop/mobile (600px), AppBar indicateurs
└── widgets/
    └── sync_status_indicator.dart  # icônes mode + verrou dans AppBar (Mode 2 uniquement)
```

---

## Responsive layout

Un seul widget shell qui adapte la navigation selon la plateforme et la largeur :

```dart
// Android (toujours)   → _MobileBar (barre en bas, 3 zones)
// Windows, Linux ≥ 600px → _DesktopRail (NavigationRail côté gauche)
// Windows, Linux < 600px → _MobileBar
final useRail = isDesktop(context) && !Platform.isAndroid;
```

`isDesktop(context)` teste uniquement la largeur de la fenêtre (≥ 600, constante `kDesktopBreakpoint`), jamais la plateforme : c'est `!Platform.isAndroid` qui exclut Android.

**Android utilise toujours `_MobileBar`**, quel que soit l'orientation. En paysage Android la largeur dépasse 600 dp, mais `NavigationRail` ne tient pas en hauteur avec le clavier ouvert. La détection par `Platform.isAndroid` est donc préférable à la détection par largeur seule.

Les vues elles-mêmes sont les mêmes — seule la navigation change.

**Layout filtres/liste dans `stock_screen.dart`** : `LayoutBuilder` + `ConstrainedBox(maxHeight: constraints.maxHeight / 2)` pour les filtres, `Expanded` pour la liste. Le pattern `Flexible(flex:1)` + `Expanded(flex:1)` a été abandonné : il distribue l'espace 50/50 fixe et génère une zone blanche quand les filtres sont plus courts que la moitié de l'écran. Avec `LayoutBuilder`, `Expanded` prend `H − taille_réelle_filtres`.

**Destinations** (index 0→5) : Stock, Ajouter, Emplacements, Historique, Données, Paramètres. `_writeOnlyIndices = {1}` (Ajouter uniquement). Emplacements (2), Historique (3) et Données (4) sont toujours accessibles même en SyncReadOnly.

---

## Vue "Que boire ?" — logique de calcul

```
année_actuelle = DateTime.now().year

trop_jeune  : millesime + garde_min > année_actuelle  → bleu
optimal     : millesime + garde_min ≤ année_actuelle
              ET millesime + garde_max ≥ année_actuelle  → vert
à_boire     : millesime + garde_max < année_actuelle  → rouge
```

---

## Configuration et premier lancement

### Stratégie à deux niveaux

L'app détecte à chaque démarrage si une configuration valide existe. Deux sources sont consultées, dans l'ordre :

1. **Fichier `.env`** (Windows uniquement) — cherché à côté de l'exécutable. Réservé aux utilisateurs avancés qui veulent pré-configurer avant le premier lancement.
2. **SharedPreferences** — stockage persistant géré par l'app, invisible pour l'utilisateur (AppData sur Windows, données privées sur Android).

Si aucune configuration valide n'est trouvée → **wizard de premier lancement**.

### Wizard de premier lancement

```
Étape 1 : choix du mode
  Sur Android :
    Mode local (Android)       → disponible — configure path_provider, passe à confirmation
    Mode partagé               → disponible (Google Drive ou Dropbox)
  Sur PC (Windows / Linux) :
    PC seul (local)            → disponible
    Mode partagé               → disponible (Google Drive ou Dropbox)

Étape 2a (Mode 1 PC) : chemin vers le répertoire contenant cave.db
  → champ texte + bouton "Parcourir" (file picker dossier)

Étape 2a (Mode 3 Android) : aucune — path_provider automatique, va directement à confirmation

Étape 2b (Mode 2) : choix du fournisseur cloud
  → "Google Drive" ou "Dropbox"

Étape 3a (Mode 2 — Google Drive) : connexion Google
  → bouton "Se connecter avec Google" → OAuth Drive
  → persister storageMode = 'drive', appeler syncOnStartup()

Étape 3b (Mode 2 — Dropbox) : connexion Dropbox
  → bouton "Se connecter avec Dropbox" → PKCE OAuth Dropbox
  → persister storageMode = 'dropbox', appeler syncOnStartup()

Étape finale (Mode 1) : confirmation
  → créer cave.db si inexistant
  → persister la config dans SharedPreferences
  → proposer l'import CSV (ou "Commencer avec une base vide")
```

Android ne lit pas `.env`. Le wizard est le seul chemin de configuration sur mobile.

### Format du fichier `.env` (Windows avancé)

Voir `.env.example` à la racine du projet. Variables utilisées en Mode 1 : `STORAGE_MODE=local`, `LOCAL_DB_PATH`.

---

## Données exemple

URL des CSV exemple configurées via `dart-defines.json` (constantes compile-time) :

```json
{
  "SAMPLE_DATA_URL_FR": "https://cavea.abapps.fr/sample/cavea_sample_fr.csv",
  "SAMPLE_DATA_URL_EN": "https://cavea.abapps.fr/sample/cavea_sample_en.csv"
}
```

Fichiers sources dans le repo : `docs/sample/cavea_sample_fr.csv` et `docs/sample/cavea_sample_en.csv` — publiés automatiquement via GitHub Pages.

**Logique d'affichage** : `SampleDataService.isConfigured` (bool statique) est `true` si au moins une URL est non-vide. Si `false`, le bouton "Données exemple" est absent (remplacé par le seul bouton "Importer mes données"). En lecture seule (SyncReadOnly), aucun des deux boutons n'est affiché : l'écran de cave vide ne montre que son message (import interdit, voir spec `import-csv`).

**Import** : `SampleDataService.importSampleData(languageCode)` — HTTP GET → `parseCsv()` (sans `columnMap`, les en-têtes sont les noms internes) → `ImportService.run()` sans overwrite.

**Fichier** : `lib/features/import_csv/sample_data_service.dart`.

## Réinitialisation de la base

Accessible depuis l'onglet Données (index 4), section "Zone de danger" en bas. Masquée en mode lecture seule. Dialogue de confirmation avant exécution.

**Implémentation** : `BouteilleDao.deleteAll()` → `_db.delete(_db.bouteilles).go()`. Après suppression, les streams drift (stock, historique, emplacements) se mettent à jour automatiquement → `_EmptyState` réapparaît sans navigation supplémentaire.

## Import / Export CSV

Onglet "Données" (index 4, route `/data`), accessible en SyncReadOnly. Deux sections dans `ImportExportScreen` : Import (désactivée en SyncReadOnly) et Export (toujours active).

### Import CSV

L'utilisateur choisit son fichier via un **file picker**. Format attendu : CSV UTF-8, séparateur configurable (`;` par défaut, `,`, tabulation). Le BOM UTF-8 éventuel est retiré automatiquement.

Les en-têtes du fichier sont reconnus dans la locale active de l'app (FR ou EN) et remappés automatiquement vers les noms de champs internes — un fichier exporté avec l'app en FR peut être réimporté avec l'app en EN, et vice versa.

**Comportement par ligne :**

| Cas | Action |
|---|---|
| Colonne `id` vide | Générer un UUID v4, insérer |
| `id` présent, absent de la base | Insérer avec cet UUID |
| `id` présent, déjà en base, case "écraser" cochée | UPDATE |
| `id` présent, déjà en base, case "écraser" non cochée | SKIP |

Colonne `updated_at` : conservée si valeur ISO8601 valide, sinon `DateTime.now()`.

Rapport d'import : X insérées · Y mises à jour · Z ignorées · W erreurs.

### Export CSV

Génère un CSV UTF-8 avec BOM (compatible Excel/LibreOffice). Tous les champs de la table `bouteilles` sont exportés, y compris `updated_at` — ce qui permet un round-trip fidèle (export → import = restauration exacte).

**Options :**
- **Scope** : Stock uniquement (`date_sortie` null) ou Tout (stock + consommées)
- **Séparateur** : `;` (défaut), `,`, tabulation

**Destinations :**
- Windows : `FilePicker.platform.saveFile()` → `dart:io File.writeAsBytes()`
- Android "Enregistrer" : `FilePicker.platform.saveFile(bytes: ...)` — le picker écrit lui-même le fichier (Android Storage Access Framework)
- Android "Partager…" : fichier temporaire dans `getTemporaryDirectory()` → `SharePlus.instance.share(ShareParams(files: [...]))`

**Fichiers :** `lib/features/export_csv/csv_export_service.dart`, `export_csv_screen.dart`, `import_export_screen.dart`.

---

## Ordre de développement (MVP)

1. ✅ Configuration initiale + wizard + drift model + import CSV
2. ✅ Vue stock + filtres (couleur multi-sélect, appellation, millésime, recherche texte, table desktop triable)
3. ✅ Maturité intégrée dans la vue stock — colonne GARDE colorée, FilterChips maturité, tri urgence (pas d'écran séparé "à boire")
4. ✅ Actions bouteille — BottomSheet avec Déplacer (autocomplétion emplacement), Consommer (date + note + commentaire), stub Modifier
5. ✅ Ajout en lot — formulaire multi-champs, répartition dynamique, autocomplétion domaine/appellation/cru/contenance/fournisseur, validation garde
6. ~~Changement d'emplacement~~ → fusionné dans étape 4 (BottomSheet)
7. ✅ Mécanisme sync (lock / download / upload)
8. ✅ Settings (chemin dossier partagé, mode)

---

## Configuration — ConfigService

`lib/core/config_service.dart` — singleton global initialisé dans `main()` avant `runApp()`.

Données persistées dans SharedPreferences :

| Clé | Type | Usage |
|---|---|---|
| `storage_mode` | String | `'local'`, `'drive'` ou `'dropbox'` |
| `db_path` | String | Chemin absolu vers cave.db |
| `couleur_defaut` | String | Valeur pré-sélectionnée dans bulk-add |
| `contenance_defaut` | String | Valeur pré-remplie dans bulk-add |
| `ref_couleurs` | List\<String\> | Liste de référence couleurs (builtin si absent) |
| `ref_contenances` | List\<String\> | Liste de référence contenances (builtin si absent) |
| `ref_crus` | List\<String\> | Liste de référence crus (builtin si absent) |

Les listes de référence ont des valeurs builtin par défaut (`ConfigService.builtinCouleurs` etc.) qui s'appliquent si l'utilisateur n'a pas personnalisé la liste. Dans les formulaires d'ajout, la liste affichée = union(liste de référence, valeurs existantes en base).

---

## Internationalisation (V1)

Approche retenue : **`flutter_localizations` + `intl` + fichiers ARB** (standard Flutter officiel).

```
lib/l10n/
├── app_fr.arb   # français (langue par défaut)
└── app_en.arb   # anglais
```

- Génération automatique via `flutter gen-l10n` → `AppLocalizations` accessible dans tous les widgets
- Ajout d'une langue par un contributeur externe = créer `app_XX.arb` + PR
- Sélection de langue : détection automatique du système + sélection manuelle dans les paramètres (persistée dans SharedPreferences)

---

## Multi-sélection de bouteilles (V1 ✅)

Sélection multiple depuis la vue stock via appui long → cases à cocher apparaissent. Barre d'actions contextuelle (`BulkActionBar`) fixée en bas d'écran.

**État** : `SelectionController extends StateNotifier<SelectionState>` (`.autoDispose`) dans `lib/features/stock/selection_controller.dart`. `SelectionState` = `{bool isSelectMode, Set<String> selectedIds}`.

**Entrée/sortie :**
- Appui long sur une ligne → `enterSelectMode(id)` : isSelectMode=true, ligne cochée
- Tap en mode sélection → `toggleId(id)` : bascule coche
- Annuler ou après action → `reset()` : isSelectMode=false, Set vidé
- Navigation hors stock → autoDispose réinitialise automatiquement

**SyncReadOnly** : appui long désactivé (`onLongPress: null`) — Déplacer et Consommer étant bloqués en lecture seule, autoriser le mode sélection créerait une impasse UX.

**Actions batch** — transactions drift atomiques (`BouteilleDao`) :
- **Déplacer** : `DeplacerBatchSheet` → `deplacerBouteilles(List<String> ids, String emplacement)`
- **Consommer** : `ConsommerBatchSheet` → `consommerBouteilles(List<String> ids, {dateSortie, noteDegus, commentaireDegus})`

Les BottomSheets batch utilisent `UncontrolledProviderScope(container: ProviderScope.containerOf(context))` pour accéder aux providers Riverpod depuis le contexte modal.

Fichiers : `selection_controller.dart`, `widgets/bulk_action_bar.dart`, `widgets/deplacer_batch_sheet.dart`, `widgets/consommer_batch_sheet.dart`.

---

## Navigation par emplacement (V1 ✅)

Onglet dédié (`Icons.shelves`, index 2) donnant accès à l'arbre hiérarchique des emplacements.

**Architecture — widget unique** : `LocationTreeScreen` (ConsumerStatefulWidget) gère toute la navigation en interne via `List<String> _path` + deux booléens (`_showingBottleList`, `_directOnly`). Aucun `Navigator.push` — la NavigationRail/BottomBar reste donc toujours visible.

**Données** : `watchLocationStats()` dans `BouteilleDao` — `SELECT emplacement, COUNT(*), SUM(prix_achat), SUM(CASE WHEN prix_achat IS NULL…)` groupé par emplacement. Retourne `Stream<List<LocationLeaf>>`. `buildTree(List<LocationLeaf>)` divise sur ` > ` et construit récursivement l'arbre trié alphabétiquement.

**`LocationNode`** : `{label, fullPath, children, directCount, directSumPrix, directNullPrixCount}`. `nodeStats(node, true)` agrège récursivement count + sumPrix + nullPrixCount des enfants.

**Fraîcheur des données** : `_findCurrentNode(tree, _path)` parcourt l'arbre reconstruit depuis le stream drift à chaque rebuild. Après un Déplacer ou Consommer, les stats se mettent à jour instantanément.

**Fil d'ariane** : "Emplacements" toujours visible en racine, segments intermédiaires cliquables (`_navigateToLevel(i)` ou `_navigateToRoot()`), dernier segment non-cliquable.

**Liste bouteilles** : `locationBottleListProvider(emplacement)` — match exact sur `emplacement`. Badge maturité compact en trailing (pas l'emplacement, redondant avec le fil d'ariane). Multi-sélection et actions BottomSheet identiques à la vue Stock.

Fichiers : `lib/features/locations/` (4 fichiers). DAO : `watchLocationStats()`, `watchBouteillesParEmplacement()`.

---

## Quitter Android en mode écriture (V1)

Sur Android en Mode 2, le verrou n'est **jamais libéré automatiquement** sur les événements de cycle de vie (`paused`, `resumed`). Deux raisons : l'OS tue le process avant la fin des requêtes HTTP, et des sous-activités (FilePicker, share sheet) déclenchent aussi `paused`/`resumed` — libérer le lock dans ces cas causait des faux positifs "Cave utilisée par un autre appareil". Voir section dédiée dans CLAUDE.md.

**Feature V1** : quand `_MobileBar` affiche le bouton "Sauvegarder et libérer" (`!isReadOnly && isAndroid && syncService.isActive`), afficher également un bouton **Quitter** (icône `exit_to_app`) qui :
1. Dialogue de confirmation
2. Déclenche `syncService.tryRelease()` (upload + suppression lock — peut lever une exception)
3. En cas d'échec : dialogue "Forcer quitter ?" avec option d'abandon
4. En cas de succès ou abandon : appelle `_closeApp()` → `finishAndRemoveTask()` via MethodChannel `com.cavea.cavea/app_control` (dans `MainActivity.kt`)

`finishAndRemoveTask()` est la seule API Android qui ferme l'Activity **et** retire la task de la liste des apps récentes. `exit(0)` reste en filet de sécurité si le MethodChannel échoue.

Ce bouton remplace le pattern "ferme l'app → session interrompue → récupération au prochain démarrage" par une sortie propre explicite. Il ne s'affiche qu'en mode écriture actif (pas en lecture seule, pas en Mode 1).

Emplacement dans `_MobileBar` : dans la zone sync (gauche), icône `_QuitIconBtn`.

---

## Support Linux (V1 ✅)

Linux desktop utilise le même codebase que Windows — seules quelques gardes `Platform` étaient Windows-spécifiques et ont été étendues.

**Changements apportés :**

| Fichier | Changement |
|---|---|
| `lib/services/drive_storage_adapter.dart` | `desktopSecretsPath` : `!Platform.isWindows` → `(!Platform.isWindows && !Platform.isLinux)` ; `FlutterSecureStorage` : ajout `lOptions: LinuxOptions()` |
| `lib/services/dropbox_storage_adapter.dart` | Idem |
| `lib/core/config_service.dart` | Chargement `.env` : `Platform.isWindows` → `Platform.isWindows \|\| Platform.isLinux` |
| `linux/CMakeLists.txt` | Ajouter `pkg_check_modules(LIBSECRET REQUIRED libsecret-1)` + `target_link_libraries` pour `flutter_secure_storage` |

**Dépendances système (VM Ubuntu 22.04+ / 24.04+) :**
```
sudo apt install clang cmake ninja-build libgtk-3-dev pkg-config libsecret-1-dev
```

**Génération du scaffold Linux :**
```
flutter config --enable-linux-desktop
flutter create --platforms=linux .
```

**OAuth Mode 2 sur Linux :**
- Drive : `googleapis_auth clientViaUserConsent` — loopback HTTP, ouvre le navigateur via `xdg-open` (url_launcher)
- Dropbox : PKCE via `HttpServer.bind(InternetAddress.loopbackIPv4, 0)` — déjà cross-platform, aucun changement

**Emplacement des secrets JSON (Mode 2) :**
- À côté de l'exécutable : `google_desktop_secrets.json` / `dropbox_desktop_secrets.json`
- Fallback : répertoire de travail courant (racine projet en dev)

**Packaging :**
```bash
flutter build linux --release
./scripts/build_linux.sh appimage   # → build/linux/Cavea-x86_64.AppImage
./scripts/build_linux.sh deb        # → build/linux/cavea_<version>_amd64.deb
```

**Guide de déploiement utilisateur :** `DEPLOY_LINUX.md` — installation .deb / AppImage, configuration Mode 1 et Mode 2, secrets OAuth, dépannage Wayland / trousseau.

---

## Golden tests — non-régression visuelle (V1 ✅)

Détecte les régressions visuelles majeures (couleur, disparition d'élément, désalignement) sur un sous-ensemble d'écrans, via le package [Alchemist](https://pub.dev/packages/alchemist). Complète la suite de tests unitaires/DAO, qui ne couvre que les couches non-UI.

**Périmètre couvert** : Stock (table desktop + liste mobile), Emplacements (vue racine de l'arbre), Fiche bouteille (en stock + consommée) + BottomSheet d'actions (mode normal), Formulaire bulk-add (état initial).

**Structure** :
```
test/golden/
  flutter_test_config.dart   # AlchemistConfig partagé (voir ci-dessous)
  golden_harness.dart        # wrapForGolden() : MaterialApp + ProviderScope + thème/locale réels
  <écran>/
    <écran>_golden_test.dart
    <écran>_golden_fixtures.dart   # données statiques déterministes
    <nom>.png                       # référence versionnée
```

**Référence unique Windows** : les golden tests ne sont générés et comparés que sous Windows natif (poste de développement), avec une tolérance de diff de 0% (exact). Le rendu des polices diffère entre OS (DirectWrite vs FreeType) — une seule référence par OS évite ce bruit. **Ce câblage n'est pas encore branché en CI** (`ci.yml` tourne sur `ubuntu-latest`) : un futur change devra soit régénérer les références sous Linux, soit assouplir la tolérance côté CI, soit restreindre le golden check à une exécution locale.

**Commandes** :
```powershell
flutter test test/golden/                    # vérifier (comparaison stricte)
flutter test test/golden/ --update-goldens   # régénérer volontairement après un changement visuel intentionnel
```

**Limitations structurelles rencontrées** (à connaître avant d'ajouter un écran) :
- `IntrinsicColumnWidth` (comportement par défaut de `GoldenTestGroup`) ne sait pas calculer une largeur intrinsèque pour un widget scrollable (`ListView`/`RenderViewport`) — toujours fournir `columnWidthBuilder: (_) => const FixedColumnWidth(<largeur>)` dès qu'un écran se termine par une liste.
- Alchemist ne borne pas la hauteur par défaut (`GoldenTestScenario.constraints` doit fixer `maxWidth` **et** `maxHeight`), sous peine de casser tout `Scaffold`/`MaterialApp` imbriqué.
- Un widget privé (`_MaClasse`) ne peut pas être construit directement depuis un fichier de test externe (barrière de bibliothèque Dart) — pour un `BottomSheet` ou une vue interne accessible uniquement via une fonction publique (ex. `showBottleActionsSheet`), utiliser le paramètre `whilePerforming` de `goldenTest` pour simuler l'interaction qui l'ouvre.
- Un écran dont `initState()` interroge le DAO réel (ex. `BulkAddScreen`) nécessite un override `appDatabaseProvider` avec `AppDatabase.memory()` (même pattern que la suite de tests DAO) plutôt qu'un override de provider de données statique.

---

## Prérequis Android — Mode 2 (OAuth)

### Google Drive sur Android — google_sign_in v7 + client Web application

L'app utilise `google_sign_in_android` v7 (Google Identity Services SDK / Credential Manager). Cette version impose une architecture OAuth différente de v6 :

**Clients OAuth2 GCP requis :**

| Client GCP | Type | Usage |
|---|---|---|
| "Ordinateur de bureau" | Desktop app | Windows + Linux (`google_desktop_secrets.json` + `clientViaUserConsent`) |
| "Cavea Android dev" | Android | Reconnaît le SHA-1 debug → Credential Manager autorisé |
| "Cavea Android apk et store" | Android | Reconnaît le SHA-1 release/Play Store |
| Client Web application | **Web application** | `serverClientId` requis par GIS v7 — **type obligatoire, pas Desktop** |

Le `serverClientId` (client Web application) est injecté à la compilation via `--dart-define-from-file=dart-defines.json` :

```json
{
  "GOOGLE_ANDROID_SERVER_CLIENT_ID": "<client_id_web_application>.apps.googleusercontent.com"
}
```

`dart-defines.json` est gitignored. Le template `dart-defines.json.template` est versionné. Le script `scripts/check_android_config.sh` vérifie la configuration avant build.

**Build Android :**
```bash
flutter run -d <device> --dart-define-from-file=dart-defines.json
flutter build apk --release --split-per-abi --dart-define-from-file=dart-defines.json
flutter build appbundle --release --dart-define-from-file=dart-defines.json
```

**SHA-1 obligatoire :**
1. Debug keystore :
   ```bash
   keytool -list -v -keystore ~/.android/debug.keystore -alias androiddebugkey -storepass android -keypass android
   ```
2. GCP Console → Credentials → client Android → ajouter SHA-1
3. Pour release : répéter avec le keystore de production

**Cache account** : `DriveStorageAdapter._cachedAccount` (static) évite de rappeler `authenticate()` à chaque recréation du `SyncService` (rebuild ProviderScope après download). Vidé au `signOut()`.

**Persistance de configuration** : `main.dart` ne vérifie plus `hasStoredTokens()` pour Drive sur Android — GIS v7 gère sa propre session via le compte Google système (persiste même après réinstallation). Seul Dropbox déclenche cette vérification (ses tokens sont dans le KeyStore de l'app).

### Dropbox sur Android — App Key bundlée

L'App Key Dropbox est lue depuis l'asset `assets/secrets/dropbox_desktop_secrets.json` (même format JSON que le fichier desktop). Ce fichier est **gitignored** — le copier à partir de `dropbox_desktop_secrets.json` avant chaque build :
```bash
cp dropbox_desktop_secrets.json assets/secrets/dropbox_desktop_secrets.json
```

---

## Points ouverts

| # | Sujet | Impact |
|---|---|---|
| 1 | ~~Accès Google Drive depuis Android~~ | ✅ Résolu — Mode 2 Android opérationnel (android-lock-ux) |
| 2 | ~~Support Dropbox~~ | ✅ Résolu — `DropboxStorageAdapter` (PKCE OAuth, Windows + Android), sélecteur fournisseur dans wizard + Settings (dropbox) |
| 3 | ~~Format d'export CSV (même format que l'import, ou autre ?)~~ | ✅ Résolu — Export CSV UTF-8+BOM, même structure que l'import, round-trip fidèle ; en-têtes localisés FR/EN (export-csv + fix import) |
| 4 | Stratégie de conflit si `cave.db` modifié sur deux appareils sans lock (erreur humaine) | V1 — pour l'instant : dernier upload écrase tout |
| 5 | ~~Mise à jour Flutter vers version stable courante~~ | ✅ Résolu — Flutter 3.44.9, Dart 3.12.2 (flutter-update-3-44-9 2026-08-11) |
| 6 | ~~Support Linux~~ | ✅ Résolu — Mode 1 + Mode 2, packaging AppImage/.deb (`scripts/build_linux.sh`) |
