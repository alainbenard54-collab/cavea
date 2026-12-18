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
- Version à laquelle ce projet est conforme : `2026-12-18` (évolutions postérieures :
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
| `.claude/rules/` | Règles chargées seulement quand Claude lit ou modifie un fichier correspondant (filtre `paths:`) : `architecture-stockage.md` (Pile technique, Modes de déploiement, Règles de stockage — `lib/**`, `pubspec.yaml`, `android/**`, `linux/**`, `windows/**`) ; `modele-donnees.md` (Modèle de données, Données exemple, Réinitialisation — `lib/**`, `test/**`, `docs/sample/**`) ; `ecrans-et-comportements.md` (specs d'écrans, lecture seule, Android — `lib/**`, `android/**`) ; `tests.md` (Stratégie de tests — `lib/**`, `test/**`, `dart_test.yaml`, `.github/workflows/**`, `openspec/changes/**`) ; `securite.md` (Sécurité — `.env*`, `.gitignore`, secrets, `android/**`, `config_service.dart`, `lib/services/**`, `pubspec.yaml`) ; `version-et-release.md` (Bump de version — fichiers de version, `scripts/**`, `.github/**`, `INSTALLATION.md`) ; `perimetre-produit.md` (Ordre du MVP, Fonctionnalités V1 — `openspec/**`, `PRD.md`, `ARCHITECTURE.md`) |
| `.claude/CLAUDE.md.initial` | Trace du CLAUDE.md complet avant sa scission (non chargé par Claude Code) |

## Conventions essentielles

- **Langue** : français pour tout ce qui s'adresse à un humain (documentation, commits,
  UI), anglais pour les identifiants de code (variables, fonctions, noms de fichiers).
- **Commits** : l'utilisateur est toujours l'auteur principal. Claude n'apparaît qu'en
  co-auteur, par une seule ligne `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
  où `Opus 5.5` est remplacé par le nom du modèle en cours : celle que propose Claude
  Code, ou à défaut la même forme avec le nom du modèle qu'il est. Ne jamais modifier
  `user.name` / `user.email` git, ne jamais utiliser `--author`. Claude peut committer
  en autonomie quand c'est nécessaire ou explicitement demandé. Message au format
  Conventional Commits, `type(portée): description` : portée facultative ; type parmi
  `feat`/`fix`/`refactor`/`test`/`chore`/`docs`/`ci`/`perf`/`build` (dépendances,
  outils de construction)/`revert` ; description en français, verbe à l'infinitif
  (ex. `docs(installation): corriger le lien de téléchargement`) ; première ligne de 72
  caractères au plus, sans point final ; corps facultatif, après une ligne vide, qui
  explique pourquoi. Le format CSV d'import/export, publié sur `cavea.abapps.fr`, est
  utilisé par d'autres (les fichiers des utilisateurs) : un commit qui casse cet usage
  le signale par `!` après le type ou la portée (ex. `feat(csv)!: renommer la colonne
  emplacement`) ou par une ligne `BREAKING CHANGE: <ce qui casse>` en fin de message.
  Les anciens commits ne sont pas réécrits. Commits atomiques : un changement logique
  complet par commit, tests inclus dans le même commit que le code qu'ils couvrent.
  Identité git : adresse masquée fournie par GitHub (forge publique), réglée par
  l'utilisateur.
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

## Hors périmètre (ne pas implémenter)

- Gestion multi-utilisateur ou des accès concurrents
- Serveur backend ou base de données distante
- Normalisation relationnelle des domaines / appellations
- Plan visuel de la cave, drag & drop
- Champs d'œnologie avancés (robe, nez, bouche)
- Fonctionnalités complexes de ML / IA
- iOS (coût du compte Apple Developer)
