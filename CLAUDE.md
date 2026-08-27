# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project purpose

Flutter application for personal wine cellar management. Single codebase compiled for Windows desktop (primary), Linux desktop (V1), and Android (mobile). No backend server, no cloud hosting — data lives in a local SQLite file (`cave.db`), optionally shared via a cloud storage API.

Full specifications are in `PRD.md` (features and priorities) and `ARCHITECTURE.md` (technical decisions). Read those files before proposing any significant change.

---

## Workflow de développement

| Étape | Outil | Déclencheur |
|---|---|---|
| Explorer/clarifier | skill `openspec-explore` (`/opsx:explore`) | Avant toute proposition sur un sujet ambigu |
| Proposer un change | skill `openspec-propose` (`/opsx:propose`) | Avant tout développement significatif |
| Implémenter | skill `openspec-apply-change` (`/opsx:apply`) | Après validation de la spec |
| Réviser un change en cours | skill `openspec-update-change` (`/opsx:update`) | Une décision nouvelle doit être intégrée aux artefacts déjà écrits (proposal/design/tasks) d'un change existant, sans toucher au code |
| Revue de code | skill `/code-review` | Avant tout commit qui touche du comportement ou une surface sensible (logique métier, schéma de données, appel externe, auth/sécurité). Dispense possible uniquement pour typo/doc/formatage/renommage sans impact comportemental — dans le doute, faire la revue. **Invocation strictement manuelle** : ce skill refuse tout appel par le modèle (`disable-model-invocation`) — au déclencheur, demander à l'utilisateur de taper `/code-review` lui-même, ne jamais tenter de l'invoquer via l'outil Skill même après accord explicite. **Le déclencheur nomme explicitement le signal réel à ne pas suivre aveuglément** : la fin d'implémentation annoncée par `openspec-apply-change` (message-type « All tasks complete! Ready to archive this change ») est un signal de progression de l'outil, pas une autorisation à committer ou archiver sans avoir vérifié ce critère de risque — ce skill vendor ne mentionne jamais la revue de code et est régénéré par `openspec update`/`init`, donc non fiable comme seul rappel. Un hook de rappel systématique existe en filet indépendant (voir `.claude/settings.json`). |
| Revue sécurité | skill `security-review` | Uniquement quand le changement touche auth/secrets/accès/données sensibles — pas à chaque push. En complément, passe complète avant toute release |
| Synchroniser les specs | skill `openspec-sync-specs` (`/opsx:sync`) | Dès qu'un delta spec existe, sans attendre l'archivage |
| Archiver | skill `openspec-archive-change` (`/opsx:archive`) | Une fois le change conforme aux specs, en 5 temps : (1) `openspec validate --specs` ; (2) alignement PRD/ARCHITECTURE/specs/code ; (3) exécution réelle de la commande de test déclarée, pas seulement une case cochée dans `tasks.md` ; (4) test de suffisance des specs — sur les changes avec une vraie décision de conception, faire vérifier par un agent frais sans accès au code (ne lui donner que specs + PRD/ARCHITECTURE) qu'il pourrait en déduire une implémentation équivalente ; (5) message de confirmation explicite résumant la vérification, jamais un archivage silencieux |

---

## Tech stack

| Layer | Choice | Notes |
|---|---|---|
| Framework | Flutter 3 (Dart) | Single codebase for desktop + mobile |
| Database | drift (SQLite) | Type-safe ORM, declarative migrations, reactive streams |
| State management | Riverpod | Integrates naturally with drift streams |
| Navigation | go_router | Declarative, handles desktop and mobile routes |
| UI | Material 3 | NavigationRail (desktop) / BottomNavigationBar (mobile), threshold 600px. Stock table shown when content area ≥ 640px (measured via LayoutBuilder, excludes NavigationRail width). |

Do not introduce alternative state management (Provider, BLoC, GetX) or navigation solutions without an explicit decision.

---

## Deployment modes — critical for storage decisions

### Mode 1 — Desktop local (Windows + Linux)
- `dart:io` direct access to `cave.db` on the local filesystem
- No StorageAdapter, no sync, no lock — single copy, always open directly
- No cloud dependency, no credentials required
- Linux: requires `flutter create --platforms=linux .` scaffold + `libsecret-1-dev` in `linux/CMakeLists.txt`

### Mode 2 — Shared (any device combination)
- **Any combination** of devices sharing the same `cave.db` via cloud API: Windows+Windows, Android+Android, Windows+Android, Linux+Windows, etc.
- Sync is semi-automatic: download + lock auto au démarrage, upload + unlock auto à la fermeture. Sync manuelle disponible en cours de session via bouton.
- `StorageAdapter` interface abstracts the cloud backend (Google Drive MVP, Dropbox V1)
- Requires OAuth credentials setup on every participating device (GCP project + per-platform credentials)
- The defining characteristic is **sharing across devices**, not the specific device types

### Mode 3 — Android local (same as Mode 1 but on Android) — ✅ implémenté v1.2
- `path_provider` (`getApplicationDocumentsDirectory()`) pour localiser `cave.db` — chemin géré en interne, invisible pour l'utilisateur
- Pas de StorageAdapter, pas de sync, pas de verrou — miroir exact du Mode 1 sur Android
- Aucun compte cloud requis
- Wizard : carte "Mode local (Android)" affichée en premier sur Android, passe directement à la confirmation sans saisie de chemin
- Boutons disquette (sauvegarde) et quitter (flèche rouge) absents : ils sont conditionnés à `syncService.isActive == true`, qui est `false` en mode local

---

## Storage rules — enforce strictly

- Mode 2 **must** access shared storage via cloud API only — never via `dart:io` on a locally synced folder. This would break Android.
- Mode 1 and Mode 3 use direct local storage only — never involve StorageAdapter or SyncService.
- `StorageAdapter` is the contract between `SyncService` and the cloud backend. Do not bypass this abstraction.
- `DriveStorageAdapter` and `DropboxStorageAdapter` are the concrete implementations — they encapsulate OAuth and API calls. `SyncService` must not know which backend is used.

---

## Data model

Single table `bouteilles`. One row = one physical bottle.

Key fields: `id` (UUID), `domaine`, `appellation`, `millesime`, `couleur`, `cru`, `contenance`, `emplacement`, `date_entree`, `date_sortie`, `prix_achat`, `garde_min`, `garde_max`, `commentaire_entree`, `note_degus`, `commentaire_degus`, `fournisseur_nom`, `fournisseur_infos`, `producteur`, `updated_at`.

**Business rules:**
- `date_sortie` empty → bottle in stock
- `date_sortie` set → bottle consumed / removed
- Moving a bottle = update `emplacement` — it is **not** a removal
- `emplacement` is a validated hierarchy: `Niveau1` or `Niveau1 > Niveau2 > Niveau3`. Each level: letters (including accented), digits, internal spaces, underscore `_`, hyphen `-`; must start with alphanumeric. Separator: ` > ` (space-chevron-space). Validated via the shared `EmplacementValidator` (`lib/shared/emplacement_validator.dart`), used by the Déplacer form (single + batch), bottle edit, bulk-add, and CSV import.
- Maturity computed at runtime: `millesime + garde_min/max` vs `DateTime.now().year`
- Maturity levels: `tropJeune` (blue) / `optimal` (green) / `aBoireUrgent` (red) / `sansDonnee` (grey)
- Within each maturity level, urgency sort = `age - gardeMax` descending (higher = more overdue)

**Field protection rules — critical for edit forms:**

These fields must **never** be exposed in a generic edit form. They are only writable via dedicated actions:

| Field | Protected via |
|---|---|
| `id` | Never editable (primary key) |
| `updated_at` | Auto-managed by app |
| `date_sortie` | Only via "Consommer" action |
| `note_degus` | Only via "Consommer" action |
| `commentaire_degus` | Only via "Consommer" action |

All other fields are editable in the full bottle edit form (V1 feature, not MVP).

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

## MVP development order

1. ✅ drift model + `cave_clean.csv` import
2. ✅ Stock view + filters (couleur multi-sélect, appellation, millésime, recherche texte, layout adaptatif, table desktop triable)
3. ✅ Maturity integrated into stock view (colonne GARDE colorée + delta, FilterChips maturité multi-sélect, tri urgence secondaire — **pas d'écran séparé "Quoi boire ?"**)
4. ✅ `bottle-actions`: BottomSheet d'actions rapides sur clic bouteille (Déplacer + Consommer + accès fiche complète)
5. ✅ Bulk add (formulaire → N bouteilles identiques, répartition multi-emplacement)
6. ~~Change location~~ → fusionnée dans `bottle-actions` (étape 4)
7. ✅ Sync mechanism (lock / download / upload) — Mode 2 Google Drive : syncOnStartup, crash recovery, lock tiers lecture seule, releaseIfNeeded à la fermeture, indicateurs AppBar, bascule Mode 1→2 dans Settings
8. ✅ Settings — implémenté et testé (T-7.1→T-7.9 OK) : chemin cave.db (Mode 1, file picker), couleur/contenance par défaut, listes de référence couleurs/contenances/crus éditables, listes fusionnées avec valeurs DB dans bulk-add

Do not implement V1 or V2 features before the MVP is complete.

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

Sur Android, l'app utilise **toujours** `_MobileBar` (barre en bas), quel que soit l'orientation. `_DesktopRail` (NavigationRail) est strictement réservé à Windows. Règle dans `adaptive_layout.dart` : `final useRail = isDesktop(context) && !Platform.isAndroid;`. **Ne pas revenir à la détection par largeur seule** : en paysage un téléphone Android dépasse 600 dp, ce qui déclencherait `_DesktopRail` par erreur.

`_MobileBar` est organisée en 3 zones : gauche (icônes sync contextuelles Mode 2), centre (Stock + Ajouter), droite (Import + Paramètres). Les icônes Ajouter et Import affichent un badge cadenas orange 11px quand `SyncReadOnly` ; le tap déclenche toujours la snackbar "Indisponible".

## Android — layout landscape

En orientation paysage sur mobile, les filtres (couleur, maturité, appellation, millésime) sont collapsibles via un toggle "Filtres / Filtres actifs" affiché sous la SearchBar. La SearchBar reste toujours visible.

Détection dans `stock_screen.dart` : `Platform.isAndroid && MediaQuery.of(context).orientation == Orientation.landscape`. **Ne pas utiliser `!isDesktop(context)`** : en paysage un téléphone Android a une largeur ≥ 600 dp, ce qui fait retourner `true` à `isDesktop()` et empêche la détection.

## Stock screen — layout filtres/liste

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

## V1 features (post-MVP — do not implement before MVP complete)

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

## Out of scope (do not implement)

- Multi-user or concurrent access management
- Backend server or remote database
- Relational normalisation of domains / appellations
- Visual cave map, drag & drop
- Advanced oenology fields (robe, nose, palate)
- Complex ML / AI features
- iOS (Apple Developer cost)
