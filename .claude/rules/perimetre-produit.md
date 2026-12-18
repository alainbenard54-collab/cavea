---
paths:
  - "openspec/**"
  - "PRD.md"
  - "ARCHITECTURE.md"
---

<!-- Règle issue de la scission de CLAUDE.md (trace complète : .claude/CLAUDE.md.initial).
     Le « Hors périmètre » reste dans CLAUDE.md (chargé en permanence). -->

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
