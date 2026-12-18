---
paths:
  - "lib/**"
  - "pubspec.yaml"
  - "android/**"
  - "linux/**"
  - "windows/**"
---

<!-- Règle issue de la scission de CLAUDE.md (trace complète : .claude/CLAUDE.md.initial). -->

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
