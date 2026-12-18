---
paths:
  - "lib/**"
  - "android/**"
---

<!-- Règle issue de la scission de CLAUDE.md (trace complète : .claude/CLAUDE.md.initial).
     Les « champs protégés » cités ci-dessous sont définis dans
     .claude/rules/modele-donnees.md (§ Modèle de données). -->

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
