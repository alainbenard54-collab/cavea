# Design — Passage de la branche principale `master` → `main`

## Context

Voir proposal.md (Why). État constaté le 2026-12-18 :

- Dépôt `alainbenard54-collab/cavea` : branche par défaut `master`, aucune règle de
  protection de branche, aucune pull request ouverte ; l'utilisateur est administrateur
  du dépôt.
- GitHub Pages : mode `legacy` (publication depuis une branche), source `master` /
  `/docs`, domaine `cavea.abapps.fr`. L'application télécharge les CSV exemple depuis ce
  site (`SAMPLE_DATA_URL_FR/EN`).
- `.github/workflows/ci.yml` : `push` et `pull_request` filtrés sur `master`.
  `.github/workflows/release-windows.yml` : déclenché uniquement par les tags `v*`, non
  concerné.
- `.github/RELEASE_TEMPLATE_WINDOWS.md` : deux liens `../../blob/master/CHANGELOG.md`,
  alors qu'aucun `CHANGELOG.md` n'existe dans le dépôt (lien déjà mort).
- Specs principales : `ci-checks` et `windows-ci-release` mentionnent `master`, et sont
  déjà en retard sur les workflows (Flutter `3.44.0` au lieu de `3.44.9`, `flutter test`
  au lieu de `flutter test --exclude-tags=golden`).
- Couche de stockage de l'application (dart:io / StorageAdapter) : non concernée, aucun
  fichier de `lib/` (drift, Riverpod) touché.

## Goals / Non-Goals

**Goals :**
- Branche par défaut `main` sur GitHub et en local, sans perte d'historique ni de
  release.
- CI déclenchée sur `main`, vérifiée par un vrai push.
- Site `cavea.abapps.fr` toujours servi depuis `main` / `/docs`, vérifié.

**Non-Goals :**
- Réécrire les archives OpenSpec.
- Ajouter une protection de branche.

## Decisions

### D1 — Renommer avec la fonction « Rename branch » de GitHub, pas push + suppression

Renommage de `master` en `main` côté GitHub par la fonction dédiée (Settings → Branches,
ou `POST /repos/{owner}/{repo}/branches/master/rename` avec `new_name=main`), puis
alignement du clone local.

Selon la documentation GitHub (« Renaming a branch ») : les URL contenant l'ancien nom
sont redirigées (sauf les URL `raw`), les règles de protection, la base des pull
requests ouvertes et les releases brouillon sont mises à jour. Renommer la branche par
défaut exige les droits administrateur (l'utilisateur les a).

Alternative écartée : pousser une branche `main`, changer la branche par défaut, puis
supprimer `master` (séquence initialement envisagée). Même résultat final, mais pas de
redirection des anciennes URL `blob/master/…`, trois opérations GitHub au lieu d'une, et
une fenêtre où les deux branches coexistent.

**Confirmé par l'utilisateur le 2026-12-18** : ce choix remplace la séquence de
l'arbitrage initial (renommer, pousser `main`, changer la branche par défaut, supprimer
`master`). Le domaine `cavea.abapps.fr` (DNS + `docs/CNAME`) et son certificat ne
dépendent pas de la branche : seule la source Pages est à vérifier.

### D2 — Ordre des opérations : modifications locales d'abord, push après renommage

1. Modifier et committer en local, sur `master`, les fichiers concernés (`ci.yml`,
   template de release, `CLAUDE.md`). Rien n'est poussé.
2. Renommer `master` → `main` sur GitHub (D1).
3. Vérifier la source GitHub Pages ; si elle n'a pas suivi, la basculer sur `main` /
   `/docs`.
4. Aligner le clone local (commandes de la documentation GitHub) :
   `git branch -m master main`, `git fetch origin`,
   `git branch -u origin/main main`, `git remote set-head origin -a`,
   `git remote prune origin`.
5. Pousser `main` : ce push porte le nouveau `ci.yml` et sert de vérification réelle
   que la CI se déclenche sur `main`.
6. Vérifier le site (pages et CSV exemple) et le statut de la CI.

Pousser le commit après le renommage (et non avant, sur `master`) évite un push dont la
CI ne se déclencherait plus (le nouveau `ci.yml` ne vise plus `master`) et fait du push
lui-même le test du déclencheur.

Chaque opération GitHub (étapes 2, 3, 5) et le push sont faits un par un, avec l'accord
explicite de l'utilisateur.

### D3 — Specs : remplacer `master` et aligner deux détails périmés

OpenSpec refuse qu'un bloc MODIFIED renomme ou retire un scénario (« Push sur master… »
en sont). Chaque requirement touché est donc retiré (REMOVED, avec Reason / Migration)
et remplacé par un requirement équivalent sous un nouveau nom (ADDED), dont les
scénarios portent sur `main`. On y aligne au passage la version de Flutter (`3.44.9`) et
la commande de test de la CI (`--exclude-tags=golden`), qui décrivent déjà l'état réel
des workflows depuis les changes `flutter-update-3-44-9` et `golden-tests-alchemist`.
Le § Purpose de `ci-checks` (hors delta) est corrigé directement dans la spec principale.

Alternative : ne changer que `master`, et laisser les versions périmées pour un change
séparé. Écartée par défaut car recopier sciemment un texte faux dans un delta le
prolonge. **Confirmé par l'utilisateur le 2026-12-18.**

### D4 — Lien CHANGELOG mort du template de release

Les liens `blob/master/CHANGELOG.md` pointent vers un fichier qui n'existe pas. Proposé :
les remplacer par un lien vers la page des releases du dépôt (`../../releases`), où
figurent les notes de chaque version. **Confirmé par l'utilisateur le 2026-12-18.**

## Risks / Trade-offs

- [Le site Pages cesse d'être mis à jour si sa source reste sur une branche disparue] →
  vérification explicite de la source après renommage (étape 3), puis contrôle HTTP du
  site et d'un CSV exemple (étape 6). En mode legacy, la dernière version publiée reste
  servie entre-temps.
- [Liens externes `raw.githubusercontent.com/…/master/…` non redirigés] → aucun lien de
  ce type n'est utilisé par l'application (les CSV passent par `cavea.abapps.fr`) ;
  vérifié par recherche dans le dépôt à l'implémentation.
- [Autre clone du dépôt (autre poste, VM Ubuntu de build Linux) encore sur `master`] →
  les mêmes commandes d'alignement (D2 étape 4) y sont à lancer avant le prochain build ;
  rappel ajouté à la fin des tâches.
- [`git pull` sur `master` ne suit pas le renommage] → même mitigation.

## Migration Plan

Voir D2. Retour arrière : renommer `main` en `master` par la même fonction GitHub,
restaurer la source Pages, et revenir sur le commit des fichiers (`git revert`).

## Open Questions

Aucune (D1, D3 et D4 tranchés par l'utilisateur le 2026-12-18).
