# INSTALLATION.md — Cavea

## Ce document couvre-t-il ce projet ?

Cavea n'a **ni serveur, ni API, ni application web** : rien n'est déployé en dehors des
appareils des utilisateurs. Ce document couvre uniquement la **construction et la
publication des paquets distribués** (installateur Windows, APK Android, paquet .deb
Linux) et les vérifications avant release. C'est la référence unique des commandes de
build, de test et de release ; `CLAUDE.md` y renvoie.

Hors de ce document :
- installation par l'utilisateur final : `README.md` (Windows, Android) et
  `DEPLOY_LINUX.md` (Linux) ;
- lancement en développement (`flutter pub get`, `flutter run`) : `README.md` § Build ;
- règle de bump de version (6 fichiers) : `CLAUDE.md` § Bump de version.

Flutter tourne côté Windows (PowerShell) pour les builds Windows et Android, et sur une
machine Ubuntu pour le build Linux.

## Prérequis

- Flutter **3.44.9** (Dart 3.12.2) : exactement la version de la CI
  (`.github/workflows/`). Installation sous Windows par
  `git clone -b 3.44.9 https://github.com/flutter/flutter.git C:\src\flutter`, puis
  `C:\src\flutter\bin` dans le PATH. **Ne jamais lancer `flutter channel` ni
  `flutter upgrade`** : ils changeraient la version, qui doit rester alignée sur la CI et
  `pubspec.lock`. Un changement de version passe par un change OpenSpec qui met aussi la
  CI à jour.
- Windows : **mode développeur** activé (Paramètres → Système → Espace développeurs ;
  nécessaire aux liens symboliques des plugins Flutter).
- Windows : Visual Studio avec la charge de travail « Développement Desktop en C++ »
  (requise par `flutter build windows`).
- Windows : Inno Setup 6 (`iscc`).
- Linux : `libsecret-1-dev` (dépendance de build déclarée dans `linux/CMakeLists.txt`).

Fichiers locaux, jamais versionnés, à placer à la racine avant tout build de release :

| Fichier | Rôle | Modèle |
|---|---|---|
| `dart-defines.json` | URL des données exemple, client OAuth Android | `dart-defines.json.template` |
| `google_desktop_secrets.json` | OAuth Google Drive (Windows / Linux) | `assets/google_desktop_secrets.json.template` |
| `dropbox_desktop_secrets.json` | OAuth Dropbox (Windows / Linux) | — |
| `assets/secrets/dropbox_desktop_secrets.json` | OAuth Dropbox (Android) : copie du fichier racine, à refaire avant chaque build Android | — |
| `android/key.properties` + keystore | Signature de l'APK | — |

Sans `dart-defines.json`, le bouton « Importer les données exemple » est absent du build.

## Variables d'environnement

Aucune n'est nécessaire au build. `.env.example` documente le fichier `.env` facultatif
qu'un utilisateur Windows peut placer à côté de l'exécutable (mode et chemin de
`cave.db`).

## Vérifications avant toute release

```powershell
flutter clean                        # obligatoire : sinon les dart-defines peuvent venir d'un ancien cache
flutter analyze                      # 0 issue
flutter test --exclude-tags=golden   # 0 échec (même commande que la CI)
flutter test --tags golden           # golden tests, sur Windows uniquement (références Windows)
```

- Passe complète `/code-review` + `security-review` sur l'ensemble des changements
  depuis la dernière release (pas seulement les revues ciblées par commit).

## Build

### Windows — installateur

```powershell
flutter build windows --release --dart-define-from-file=dart-defines.json
iscc windows\packaging\cavea.iss
```

Si `iscc` n'est pas dans le PATH : `& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" windows\packaging\cavea.iss`.
Sortie : `windows\packaging\output\Cavea-{version}-windows-setup.exe`.

L'installateur propose, à la désinstallation, de supprimer la configuration
(`%APPDATA%\Cavea\Cavea`) ; `cave.db` n'est jamais touché.

### Android — APK

```powershell
flutter build apk --split-per-abi --release --dart-define-from-file=dart-defines.json
```

Sortie dans `build\app\outputs\flutter-apk\` : `app-arm64-v8a-release.apk` (téléphones
récents, prioritaire), `app-armeabi-v7a-release.apk` (anciens appareils),
`app-x86_64-release.apk` (émulateurs).

L'AAB Play Store (`flutter build appbundle`) n'est plus construit : publication Play Store
suspendue depuis le 2026-08-12 (contrainte de 12 testeurs pendant 14 jours trop lourde
pour une application de niche).

### Linux — paquet .deb

```bash
flutter build linux --release --dart-define-from-file=dart-defines.json
./scripts/build_linux.sh deb      # ou appimage, ou all
```

Sortie : `build/linux/cavea_{version}_amd64.deb`.

## Checklist de release

- [ ] Bump de version dans les 6 fichiers (`CLAUDE.md` § Bump de version)
- [ ] Vérifications avant release (ci-dessus) toutes au vert
- [ ] Build Android APK et build Linux .deb (ci-dessus)
- [ ] Notes de release bilingues : `scripts/release_notes_X.Y.Z.md`
- [ ] `git tag vX.Y.Z` puis `git push origin vX.Y.Z` : la CI
      (`.github/workflows/release-windows.yml`) construit l'installateur Windows et crée
      la GitHub Release
- [ ] Ajouter l'APK et le .deb à la GitHub Release

## Résolution de problèmes courants

| Symptôme | Cause probable | Correction |
|---|---|---|
| Bouton « Importer les données exemple » absent du build | `dart-defines.json` absent, ou cache antérieur à son ajout | Vérifier le fichier, puis `flutter clean` avant de rebuilder |

## Historique

- 2026-12-18 : création, reprise des notes locales de build (`.local/build-commands.md`).
