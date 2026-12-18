---
paths:
  - ".env*"
  - ".gitignore"
  - "dart-defines*"
  - "assets/secrets/**"
  - "android/**"
  - "lib/core/config_service.dart"
  - "lib/services/**"
  - "pubspec.yaml"
---

<!-- Règle issue de la scission de CLAUDE.md (trace complète : .claude/CLAUDE.md.initial). -->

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
