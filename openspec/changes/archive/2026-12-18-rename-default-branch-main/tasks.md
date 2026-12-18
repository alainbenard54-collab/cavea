# Tasks — Passage de la branche principale `master` → `main`

Plateformes de l'application : aucune n'est concernée (dépôt GitHub, CI et site Pages
uniquement). Chaque opération sur GitHub et chaque push se fait une par une, avec
l'accord explicite de l'utilisateur.

## 1. Fichiers du dépôt (local, sans push)

- [x] 1.1 `.github/workflows/ci.yml` : `branches: [master]` → `main` pour `push` et
      `pull_request`, et commentaire d'en-tête (« vers main »)
- [x] 1.2 `.github/RELEASE_TEMPLATE_WINDOWS.md` : remplacer les deux liens
      `../../blob/master/CHANGELOG.md` (fichier inexistant) par un lien vers la page des
      releases (`../../releases`), en français et en anglais
- [x] 1.3 `CLAUDE.md` § Conventions essentielles, Stratégie de branche : branche
      principale `main` (retirer « `master` pour l'instant, passage à `main` prévu »)
- [x] 1.4 `openspec/specs/ci-checks/spec.md` § Purpose : `master` → `main` (le Purpose
      n'est pas porté par le delta)
- [x] 1.5 Vérifier qu'il ne reste aucune mention de la branche `master` dans les
      fichiers vivants : `git grep -n -w master -- . ':!openspec/changes'` ne renvoie
      plus que les blocs des specs principales que les deltas de ce change remplacent
      (appliqués à la synchronisation / à l'archivage) ; aucun lien
      `raw.githubusercontent.com`
- [x] 1.6 `openspec validate rename-default-branch-main` sans erreur
- [x] 1.7 Commit local sur `master` (Conventional Commits, en français), sans push

## 2. Renommage sur GitHub

- [x] 2.1 Avec accord : renommer `master` → `main` par la fonction « Rename branch » de
      GitHub (`gh api -X POST repos/alainbenard54-collab/cavea/branches/master/rename
      -f new_name=main`, ou Settings → Branches)
- [x] 2.2 Vérifier : `gh api repos/alainbenard54-collab/cavea --jq .default_branch`
      renvoie `main`, et la branche `master` n'existe plus sur le dépôt

## 3. GitHub Pages

- [x] 3.1 Lire la source Pages (`gh api repos/alainbenard54-collab/cavea/pages --jq
      .source`) ; attendu : `main` / `/docs`
- [x] 3.2 Si la source n'a pas suivi le renommage, avec accord : la régler sur `main` /
      `/docs` (`gh api -X PUT repos/alainbenard54-collab/cavea/pages` avec
      `source[branch]=main`, `source[path]=/docs`), puis relire la source et vérifier que
      `cname` vaut toujours `cavea.abapps.fr` — sans objet : la source a suivi le
      renommage (`main` / `/docs`, `cname` inchangé, constaté le 2026-12-18)

## 4. Clone local

- [x] 4.1 `git branch -m master main`, `git fetch origin`,
      `git branch -u origin/main main`, `git remote set-head origin -a`,
      `git remote prune origin`
- [x] 4.2 Vérifier : `git branch -vv` montre `main` suivant `origin/main`, et
      `git branch -a` ne montre plus `master` ni `origin/master`

## 5. Push et vérifications

- [x] 5.1 Avec accord : `git push origin main` (porte le commit du groupe 1)
- [x] 5.2 Vérifier que la CI se déclenche sur `main` et termine au vert
      (`gh run list --branch main --limit 1`)
- [x] 5.3 Vérifier le site : `https://cavea.abapps.fr/fr/`, `https://cavea.abapps.fr/en/`
      et `https://cavea.abapps.fr/sample/cavea_sample_fr.csv` répondent HTTP 200 ; un
      build Pages postérieur au renommage a réussi
      (`gh api repos/alainbenard54-collab/cavea/pages/builds/latest --jq .status` =
      `built`)
- [x] 5.4 Vérifier qu'une ancienne URL `https://github.com/alainbenard54-collab/cavea/blob/master/README.md`
      redirige vers `main`

## 6. Vérification avant archivage (trace des 5 étapes)

- [x] 6.1 `openspec validate --specs` sans erreur
- [x] 6.2 Alignement PRD / ARCHITECTURE / specs / CLAUDE.md / workflows (plus aucune
      mention de `master` hors archives)
- [x] 6.3 Commande de test déclarée réellement exécutée : statut vert de la CI sur `main`
      (5.2), et `python3 -B .claude/hooks/method-guard.py --verifier` sans point manquant
- [x] 6.4 Test de suffisance des specs : sans objet (pas de décision de conception
      applicative ; le change ne modifie que des déclencheurs et des versions)
- [x] 6.5 Message de confirmation explicite à l'utilisateur résumant ces vérifications

## Workflow follow-up

- Archivage du change (`openspec-archive-change`) après la section 6.
- Autre clone du dépôt (VM Ubuntu de build Linux) : lancer les commandes de 4.1 avant le
  prochain build Linux.
- Mettre à jour la note de rattachement : lot 7 terminé.

## Résultat des vérifications (2026-12-18)

- Renommage GitHub : branche par défaut `main`, `master` absente du dépôt.
- GitHub Pages : source suivie automatiquement (`main` / `/docs`, `cname` inchangé) ;
  build du commit `a888cf8` réussi (`built`) ; `/fr/`, `/en/`,
  `/sample/cavea_sample_fr.csv` → HTTP 200.
- Redirection : `blob/master/README.md` → 302 vers `blob/main/README.md`.
- CI : run « CI » sur `main` (push `a888cf8`) terminé `success`.
- `openspec validate --specs` : 38 réussis, 0 échec.
- Alignement : plus aucune mention de la branche `master` dans PRD.md, ARCHITECTURE.md,
  CLAUDE.md, INSTALLATION.md, README, `.github/`, `docs/` ; reste seulement dans les
  blocs des specs principales que les deltas remplacent à l'archivage.
- `method-guard.py --verifier` : aucun point protégé manquant.
- Suffisance des specs : sans objet (pas de décision de conception applicative).
