# Proposal — Passage de la branche principale `master` → `main`

## Why

Le référentiel de méthode fixe `main` comme nom de branche principale (`master` n'est que
toléré pour un dépôt existant) ; l'utilisateur a décidé de faire ce passage en dernier
lot du rattachement de cavea au référentiel (2026-12-18). Le faire maintenant, une fois
la méthode en place, évite de traîner deux conventions selon les projets.

## What Changes

- Renommage de la branche par défaut du dépôt GitHub `alainbenard54-collab/cavea` de
  `master` en `main`, et alignement du clone local.
- `.github/workflows/ci.yml` : déclencheurs `push` / `pull_request` sur `main` au lieu
  de `master` (les filtres `branches:` ne suivent pas un renommage).
- GitHub Pages (site `cavea.abapps.fr`, source actuelle : branche `master`, dossier
  `/docs`) : source basculée sur `main` / `/docs`, avec vérification que le site répond.
  Le site héberge les CSV exemple téléchargés par l'application
  (`SAMPLE_DATA_URL_FR/EN`), la documentation et la politique de confidentialité.
- `.github/RELEASE_TEMPLATE_WINDOWS.md` : liens `blob/master/…` → `blob/main/…`.
- Specs principales `ci-checks` et `windows-ci-release` : mentions de `master` → `main`.
  Au passage, alignement de deux détails déjà périmés de ces specs sur les workflows
  actuels (Flutter `3.44.0` → `3.44.9` ; commande `flutter test` →
  `flutter test --exclude-tags=golden` dans `ci-checks`) — **à confirmer par
  l'utilisateur**, voir design.md.
- `CLAUDE.md` § Conventions essentielles : branche principale `main`.
- Aucune modification du code de l'application.

## Capabilities

### New Capabilities

Aucune.

### Modified Capabilities

- `ci-checks` : la CI se déclenche sur push / pull request vers `main` (au lieu de
  `master`).
- `windows-ci-release` : le scénario « push sans tag » porte sur `main`.

## Non-goals / Hors périmètre

- Les archives `openspec/changes/archive/**` : elles décrivent l'état au moment de leur
  archivage et ne sont pas réécrites.
- Toute autre évolution de la CI (job golden, runner Windows pour les golden) : chantier
  à part.
- Toute modification de l'application elle-même.
- Mise en place de règles de protection de branche (aucune n'existe aujourd'hui).

## Classement

Hors MVP / V1 / V2 : outillage du dépôt (gouvernance), sans fonctionnalité produit.

## Mode de déploiement concerné

Aucun mode applicatif n'est modifié. Indirectement, les trois modes dépendent du site
GitHub Pages pour l'import des données exemple (cave vide) : la continuité du site est
un critère d'acceptation.

## Impact

- GitHub : branche par défaut, source GitHub Pages, redirections automatiques des URL
  `blob/master/…` (assurées par GitHub ; les URL `raw` ne sont pas redirigées).
- Fichiers : `.github/workflows/ci.yml`, `.github/RELEASE_TEMPLATE_WINDOWS.md`,
  `openspec/specs/ci-checks/spec.md`, `openspec/specs/windows-ci-release/spec.md`
  (via les deltas), `CLAUDE.md`.
- Poste local : branche renommée, suivi `origin/main`, `origin/HEAD` mis à jour.
- Chaque opération sur GitHub (renommage, Pages, push) est faite une par une, avec
  l'accord explicite de l'utilisateur.
