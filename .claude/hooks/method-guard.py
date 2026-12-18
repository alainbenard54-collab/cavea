#!/usr/bin/env python3
"""GABARIT — original unique. Copié tel quel vers `.claude/hooks/method-guard.py` de chaque
projet (Phase 0 du guide de mise en place, avec les deux autres scripts). Toute modification
se fait ici, puis est recopiée partout.

Garde de la méthode — protège les fichiers de méthode d'un projet contre les régressions
que personne n'aurait vues (règle « protéger la méthode », referentiel-standardise.md).

Lancé par deux consignes `PreToolUse` de `.claude/settings.json`, gardées par `[ -f ]` comme
les autres (un script absent ne bloque jamais Claude Code) :
  - sur `Edit|Write` (niveau 1) : si le fichier modifié est un fichier de méthode, demande
    l'accord de l'utilisateur (`ask`) en lui disant ce que la modification change — points
    protégés retirés, modifiés ou rétablis, écarts assumés ajoutés ou retirés, ou « aucun
    point protégé touché ». Le POURQUOI est dû par Claude dans son message (gabarit
    CLAUDE.md) : sans lui, l'utilisateur refuse. Tout autre fichier : rien.
  - sur `Bash` (niveau 2) : seulement pour un vrai `git commit` (détection reprise de
    `code-review-gate.py`, chargé depuis le même dossier), contrôle les points protégés dans
    ce qui va être commité — le contenu indexé, sauf pour les fichiers que la même commande
    ajoute avant de commiter (`git add …`, `git commit -a`, chemins donnés à `git commit`) :
    pour eux, le contenu du disque ; un fichier retiré par `git rm` est jugé absent ; avec
    `git commit <chemins>` sans `-i`, seuls ces chemins sont commités, les autres fichiers
    sont jugés dans HEAD. Une commande qui ne peut pas être découpée mais dont le texte
    contient `git` puis `commit` donne quand même la demande (« commande non analysée »,
    contrôle sur l'index) : jamais de silence sur ce qui ressemble à un commit. Tout
    point manquant et non inscrit en écart assumé donne une demande d'accord qui le nomme,
    avec son rôle, la conséquence de sa perte et une piste. Dans tous les cas, UNE seule
    demande par commit, qui reprend le rappel `/code-review` (REASON de
    `code-review-gate.py`, qui se tait quand ce script est actif) : tout présent → rappel
    + « aucun point protégé manquant » ; commit dans un autre dépôt → rappel seul.
Ne répond jamais `deny` : l'utilisateur tranche toujours.
Deux autres modes :
  - `--verifier` (étape 3 de chaque archivage, et /checkup) : contrôle complet de tous les
    points sur les fichiers du disque, à la racine du dépôt git courant ; bilan lisible,
    sans rien demander ni modifier ; code 0 si aucun point ne manque, 1 sinon.
  - `--rappel-checkup` (consigne `SessionStart`) : si la ligne « Dernière vérification
    complète (`/checkup`) : `AAAA-MM-JJ` … » de la section « Rattachement au référentiel »
    date de plus de 3 mois du calendrier (ou manque, ou est illisible), affiche un rappel
    de lancer /checkup (`systemMessage`) et le transmet à Claude (`additionalContext`).
    Toujours code 0.

Fichiers de méthode : `.claude/settings.json`, `.claude/hooks/*`, `CLAUDE.md`,
`.claude/rules/*.md`, `.gitignore` (et `.claude/.gitignore`, `.local/.gitignore`),
`openspec/config.yaml` ; dans le dépôt du référentiel (reconnu à la présence de
`livrables/gabarits/hooks/method-guard.py`), aussi tout `livrables/gabarits/*`.
Sections obligatoires du CLAUDE.md : titre cherché dans `CLAUDE.md` et dans `.claude/rules/*.md`
(la scission du CLAUDE.md, Phase 9 du guide, y déplace des sections) ; la section
« Rattachement au référentiel » est cherchée dans `CLAUDE.md` seul.
Écarts assumés : lus dans le tableau « Écarts assumés » de la section « Rattachement au
référentiel » du CLAUDE.md (première colonne : identifiant entre accents graves).

Autonome : la liste des points et les empreintes des scripts copiés (EMPREINTES) sont celles
de SA version du référentiel ; aucun accès au référentiel n'est nécessaire. Ne contrôle pas
sa propre intégrité : /checkup compare ce script à l'original de la version déclarée.
Règle de publication (dépôt du référentiel) : un original de `livrables/gabarits/hooks/`
modifié impose de mettre à jour EMPREINTES dans le même commit ; vérification :
    python3 livrables/gabarits/hooks/method-guard.py --empreintes
(à lancer à la racine du référentiel ; code de sortie 1 si une empreinte diffère).

Un fichier ou un tableau illisible n'est jamais tenu pour conforme : signalé avec une piste.
Hypothèses : `python3` et `git` disponibles. Ne voit que les modifications faites par Claude
avec `Edit`/`Write` et les commits lancés par Claude ; le reste est rattrapé par /checkup.
"""
import fnmatch
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True  # le chargement de code-review-gate.py ne laisse rien

# Empreintes SHA-256 des scripts copiés, pour cette version du référentiel.
EMPREINTES = {
    "code-review-gate.py": "d20d8f176ab5837deca0c83f0160effb15c5bb3c655c3eedb4abadc5059bccae",
    "memoire-claude.sh": "ecb6e411e4bd8838b84ee1459585035fa8fec79ba4bb63a6ac5c165bf0b020a2",
}

# Sections obligatoires du gabarit CLAUDE.md, dans l'ordre.
SECTIONS = [
    "Contexte",
    "Rattachement au référentiel",
    "Fichiers de référence",
    "Conventions essentielles",
    "Workflow de développement",
    "Stratégie de tests",
    "Sécurité",
    "Couplages inter-projets",
    "Ce qu'il ne faut pas faire",
    "Références",
]

FICHIERS_METHODE = {".claude/settings.json", "CLAUDE.md", ".gitignore", ".claude/.gitignore",
                    ".local/.gitignore", "openspec/config.yaml"}
REGLES = ".claude/rules/"
GABARITS = "livrables/gabarits/"
MARQUE_REFERENTIEL = "livrables/gabarits/hooks/method-guard.py"

# Témoins de .gitignore : c'est l'effet (git ignore-t-il ce chemin ?) qui est contrôlé.
TEMOINS_SECRETS = [".env", ".env.production"]
TEMOINS_LOCAL = [".local/x", ".claude/settings.local.json"]
GITIGNORES = [".gitignore", ".local/.gitignore", ".claude/.gitignore"]

GABARIT_SETTINGS = "gabarit `livrables/gabarits/settings.json` du référentiel"

# identifiant -> (fichier, rôle, conséquence de sa perte, piste de correction)
POINTS = {
    "rappel-code-review": (
        ".claude/settings.json",
        "rappeler, avant chaque commit, de faire lancer /code-review",
        "des commits partent sans relecture, sans que personne le remarque",
        "rétablir la consigne PreToolUse sur Bash qui lance code-review-gate.py ("
        + GABARIT_SETTINGS + ")",
    ),
    "sauvegarde-memoire": (
        ".claude/settings.json",
        "sauvegarder la mémoire de Claude dans .local/memoire-claude/ et la restaurer "
        "après une réinstallation",
        "une réinstallation du poste efface la mémoire du projet",
        "rétablir les consignes SessionStart (restauration) et SessionEnd (sauvegarde) qui "
        "lancent memoire-claude.sh (" + GABARIT_SETTINGS + ")",
    ),
    "garde-methode": (
        ".claude/settings.json",
        "faire passer par ce contrôle toute modification d'un fichier de méthode et tout commit",
        "les fichiers de méthode peuvent régresser sans que personne le voie",
        "rétablir les consignes PreToolUse sur Edit|Write et sur Bash qui lancent "
        "method-guard.py (" + GABARIT_SETTINGS + ")",
    ),
    "rappel-checkup": (
        ".claude/settings.json",
        "rappeler au début de la session de lancer /checkup quand la dernière vérification "
        "complète date de plus de 3 mois",
        "le projet peut dériver pendant des mois sans bilan, sans que personne y pense",
        "rétablir la consigne SessionStart qui lance method-guard.py --rappel-checkup ("
        + GABARIT_SETTINGS + ")",
    ),
    "accord-openspec": (
        ".claude/settings.json",
        "demander l'accord avant `openspec init` et `openspec update`, qui régénèrent des "
        "fichiers",
        "ces commandes peuvent écraser des fichiers du projet sans prévenir",
        "rétablir dans permissions.ask : Bash(openspec init), Bash(openspec init *), "
        "Bash(openspec update), Bash(openspec update *)",
    ),
    "scripts-intacts": (
        ".claude/hooks/",
        "garder les scripts copiés du référentiel identiques à ceux de la version déclarée",
        "un script modifié peut ne plus rappeler, ne plus sauvegarder, ou le faire autrement "
        "que prévu",
        "recopier le script tel quel depuis livrables/gabarits/hooks/ du référentiel, à la "
        "version déclarée par le projet (une modification se fait dans l'original, jamais "
        "dans la copie)",
    ),
    "gitignore-secrets": (
        ".gitignore",
        "empêcher que les fichiers de secrets (.env, .env.*) soient versionnés",
        "un mot de passe ou une clé peut partir dans l'historique git, et y rester",
        "rétablir les lignes .env, .env.* et !.env.example (gabarit "
        "`livrables/gabarits/gitignore` du référentiel)",
    ),
    "gitignore-local": (
        ".gitignore",
        "garder hors de git les notes de travail (.local/, dont la sauvegarde de la mémoire) "
        "et les réglages personnels (.claude/settings.local.json)",
        "des notes privées, la mémoire de Claude ou des autorisations personnelles peuvent "
        "être versionnées",
        "rétablir les lignes .local/ et .claude/settings.local.json (gabarit "
        "`livrables/gabarits/gitignore` du référentiel)",
    ),
    "config-openspec": (
        "openspec/config.yaml",
        "donner à OpenSpec le contexte et les règles du projet",
        "specs et changes sont rédigés sans les conventions du projet",
        "recréer le fichier depuis `livrables/gabarits/openspec-config.yaml` du référentiel",
    ),
    "rattachement": (
        "CLAUDE.md",
        "dire quelle version du référentiel s'applique et quels écarts sont assumés",
        "une session sans mémoire ne sait plus quelle méthode suivre, et les écarts assumés "
        "ne sont plus reconnus",
        "section « ## Rattachement au référentiel » avec la version entre accents graves "
        "(ex. `2026-12-16`) ou la mention « Ce dépôt est le référentiel », et l'intitulé "
        "« Écarts assumés » suivi de « Aucun. » ou du tableau "
        "| Point | Justification | Accepté le | (une ligne par écart, point entre accents "
        "graves, justification non vide)",
    ),
}

ECART = ("ou l'inscrire dans le tableau « Écarts assumés » du CLAUDE.md, avec sa "
         "justification, s'il est volontairement abandonné")


def norm(texte):
    """Comparaison de titres : sans casse, espaces réduits, apostrophes unifiées."""
    texte = texte.replace("’", "'").replace("ʼ", "'")
    return " ".join(texte.split()).casefold()


def slug(titre):
    sans_accent = unicodedata.normalize("NFKD", titre).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sans_accent.lower()).strip("-")


for _titre in SECTIONS:
    POINTS["section-" + slug(_titre)] = (
        "CLAUDE.md",
        "section obligatoire « " + _titre + " » du CLAUDE.md (gabarit du référentiel)",
        "les règles qu'elle porte ne sont plus lues par Claude",
        "rétablir le titre « ## " + _titre + " » et son contenu depuis le gabarit "
        "`livrables/gabarits/CLAUDE.md` du référentiel",
    )


# --------------------------------------------------------------------------- sources
# Une source donne le contenu (octets) d'un fichier du projet, ou None s'il est absent.

def est_regle(rel):
    return rel.startswith(REGLES) and rel.endswith(".md")


class Disque:
    def __init__(self, racine):
        self.racine = racine

    def lire(self, rel):
        try:
            return (self.racine / rel).read_bytes()
        except OSError:
            return None

    def regles(self):
        dossier = self.racine / REGLES
        if not dossier.is_dir():
            return []
        return sorted(f.relative_to(self.racine).as_posix() for f in dossier.rglob("*.md")
                      if f.is_file())


class Surcharge:
    """Le disque, avec un fichier remplacé par son contenu après modification."""
    def __init__(self, base, rel, contenu):
        self.base, self.rel, self.contenu = base, rel, contenu

    def lire(self, rel):
        return self.contenu if rel == self.rel else self.base.lire(rel)

    def regles(self):
        liste = set(self.base.regles())
        if est_regle(self.rel):
            (liste.add if self.contenu is not None else liste.discard)(self.rel)
        return sorted(liste)


class ACommiter:
    """Ce qui va être commité : index, sauf fichiers ajoutés (disque) ou retirés (absents)
    par la même commande. `suivis` : la commande ajoute tous les fichiers déjà suivis par
    git (`commit -a`, `add -u`), mais pas les nouveaux."""
    def __init__(self, racine, ajouts, retraits, suivis=False, seuls=None):
        self.racine, self.ajouts, self.retraits = racine, ajouts, retraits
        self.suivis = suivis
        # `git commit <chemins>` (sans `-i`) : seuls ces chemins sont commités, sur le
        # disque ; les autres fichiers restent ceux du dernier commit (HEAD).
        self.seuls = seuls
        self._liste_suivis = None
        self.disque = Disque(racine)

    def est_suivi(self, rel):
        if self._liste_suivis is None:
            r = subprocess.run(["git", "-C", str(self.racine), "ls-files", "-z"],
                               capture_output=True)
            self._liste_suivis = set(r.stdout.decode("utf-8", "replace").split("\0"))
        return rel in self._liste_suivis

    def lire(self, rel):
        if rel in GITIGNORES[1:] and not self.est_suivi(rel) \
                and not correspond(rel, self.retraits):
            # `.gitignore` secondaire jamais suivi (ex. `.local/.gitignore` = `*`) : git
            # l'applique pourtant depuis le disque.
            return self.disque.lire(rel)
        if self.seuls is not None:
            if correspond(rel, self.seuls):
                return self.disque.lire(rel)
            r = subprocess.run(["git", "-C", str(self.racine), "show", "HEAD:" + rel],
                               capture_output=True)
            return r.stdout if r.returncode == 0 else None
        if correspond(rel, self.retraits):
            return None
        if correspond(rel, self.ajouts) or (self.suivis and self.est_suivi(rel)):
            return self.disque.lire(rel)
        r = subprocess.run(["git", "-C", str(self.racine), "show", ":" + rel],
                           capture_output=True)
        return r.stdout if r.returncode == 0 else None

    def regles(self):
        r = subprocess.run(["git", "-C", str(self.racine), "ls-files", "-z", "--", REGLES],
                           capture_output=True)
        liste = {f for f in r.stdout.decode("utf-8", "replace").split("\0") if est_regle(f)}
        if self.seuls is not None:
            r = subprocess.run(["git", "-C", str(self.racine), "ls-tree", "-r", "-z",
                                "--name-only", "HEAD", "--", REGLES], capture_output=True)
            liste |= {f for f in r.stdout.decode("utf-8", "replace").split("\0")
                      if est_regle(f)}
            liste |= {f for f in self.disque.regles() if correspond(f, self.seuls)}
        liste |= {f for f in self.disque.regles() if correspond(f, self.ajouts)}
        return sorted(f for f in liste if self.lire(f) is not None)


def correspond(rel, chemins):
    if chemins is True:
        return True
    for c in chemins:
        c = c.rstrip("/")
        if c in ("", ".", "*", ":/") or rel == c or rel.startswith(c + "/") \
                or fnmatch.fnmatchcase(rel, c):
            return True
    return False


def texte(contenu):
    return None if contenu is None else contenu.decode("utf-8", errors="replace")


# --------------------------------------------------------------------------- contrôles

def resultat(statut, preuve="", detail=""):
    # statut : "ok", "manque", "illisible" (et "exception" une fois les écarts appliqués)
    return {"statut": statut, "preuve": preuve, "detail": detail}


def matcher_couvre(matcher, outil):
    if matcher in (None, "", "*"):
        return True
    if re.fullmatch(r"[\w|, ]+", matcher):
        return outil in [m.strip() for m in re.split(r"[|,]", matcher)]
    try:
        return re.search(matcher, outil) is not None
    except re.error:
        return False


def commandes(reglages, evenement, outil=None):
    trouvees = []
    entrees = (reglages.get("hooks") or {}).get(evenement) or []
    for entree in entrees if isinstance(entrees, list) else []:
        if not isinstance(entree, dict):
            continue
        if outil is not None and not matcher_couvre(entree.get("matcher"), outil):
            continue
        for h in entree.get("hooks") or []:
            if isinstance(h, dict) and isinstance(h.get("command"), str):
                trouvees.append(h["command"])
    return trouvees


def regle_couvre(regle, commande):
    if regle == "Bash":
        return True
    m = re.fullmatch(r"Bash\((.*)\)", regle or "")
    if not m:
        return False
    motif = m.group(1)
    if motif.endswith(":*"):
        motif = motif[:-2] + " *"
    if motif.endswith(" *") and fnmatch.fnmatchcase(commande, motif[:-2]):
        return True
    return fnmatch.fnmatchcase(commande, motif)


def controler_reglages(src, res):
    ids = ["rappel-code-review", "sauvegarde-memoire", "garde-methode", "rappel-checkup",
           "accord-openspec"]
    brut = src.lire(".claude/settings.json")
    if brut is None:
        for i in ids:
            res[i] = resultat("manque", "", ".claude/settings.json est absent")
        return
    try:
        reglages = json.loads(brut.decode("utf-8"))
        if not isinstance(reglages, dict):
            raise ValueError("pas un objet JSON")
    except Exception as e:
        for i in ids:
            res[i] = resultat("illisible", "", ".claude/settings.json est illisible (JSON "
                              "invalide : " + str(e)[:120] + ") ; ce point n'a pas pu être "
                              "contrôlé — corriger le fichier (`python3 -m json.tool "
                              ".claude/settings.json` montre l'erreur)")
        return

    def avec(script, cmds, mot=None):
        return [c for c in cmds if script in c and (mot is None or mot in c)]

    rappel = avec("code-review-gate.py", commandes(reglages, "PreToolUse", "Bash"))
    res["rappel-code-review"] = resultat(
        "ok" if rappel else "manque", json.dumps(rappel),
        "" if rappel else "aucune consigne avant commande Bash ne lance code-review-gate.py")

    debut = avec("memoire-claude.sh", commandes(reglages, "SessionStart"), "restauration")
    fin = avec("memoire-claude.sh", commandes(reglages, "SessionEnd"), "sauvegarde")
    manques = ([] if debut else ["début de session (restauration)"]) + \
              ([] if fin else ["fin de session (sauvegarde)"])
    res["sauvegarde-memoire"] = resultat(
        "manque" if manques else "ok", json.dumps([debut, fin]),
        "aucune consigne de " + " ni de ".join(manques) + " ne lance memoire-claude.sh"
        if manques else "")

    garde = {o: avec("method-guard.py", commandes(reglages, "PreToolUse", o))
             for o in ("Edit", "Write", "Bash")}
    manques = [o for o, c in garde.items() if not c]
    res["garde-methode"] = resultat(
        "manque" if manques else "ok", json.dumps(garde, sort_keys=True),
        "aucune consigne avant " + ", ".join(manques) + " ne lance method-guard.py"
        if manques else "")

    checkup = avec("method-guard.py", commandes(reglages, "SessionStart"), "--rappel-checkup")
    res["rappel-checkup"] = resultat(
        "ok" if checkup else "manque", json.dumps(checkup),
        "" if checkup else "aucune consigne de début de session ne lance method-guard.py "
        "--rappel-checkup")

    perms = reglages.get("permissions") or {}
    demander = perms.get("ask") if isinstance(perms, dict) else None
    demander = [r for r in demander if isinstance(r, str)] if isinstance(demander, list) else []
    cibles = ["openspec init", "openspec init --x", "openspec update", "openspec update --x"]
    non_couvertes = [c for c in cibles if not any(regle_couvre(r, c) for r in demander)]
    noms = sorted({" ".join(c.split()[:2]) for c in non_couvertes})
    res["accord-openspec"] = resultat(
        "manque" if noms else "ok",
        json.dumps(sorted(r for r in demander if "openspec" in r or r == "Bash")),
        ", ".join(noms) + " n'est pas (ou pas entièrement) en « demander » dans "
        "permissions.ask" if noms else "")


def controler_scripts(src, res):
    ecarts, preuve = [], {}
    for nom, attendu in EMPREINTES.items():
        contenu = src.lire(".claude/hooks/" + nom)
        if contenu is None:
            ecarts.append(".claude/hooks/" + nom + " est absent")
            preuve[nom] = None
            continue
        h = hashlib.sha256(contenu).hexdigest()
        preuve[nom] = h
        if h != attendu:
            ecarts.append(".claude/hooks/" + nom + " diffère de la copie attendue pour "
                          "cette version")
    res["scripts-intacts"] = resultat("manque" if ecarts else "ok",
                                      json.dumps(preuve, sort_keys=True), " ; ".join(ecarts))


def controler_gitignore(src, res):
    temoins = TEMOINS_SECRETS + TEMOINS_LOCAL
    try:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True, capture_output=True)
            for rel in GITIGNORES:
                contenu = src.lire(rel)
                if contenu is not None:
                    cible = Path(d) / rel
                    cible.parent.mkdir(parents=True, exist_ok=True)
                    cible.write_bytes(contenu)
            r = subprocess.run(
                ["git", "-C", d, "-c", "core.excludesFile=" + os.devnull,
                 "check-ignore", "--no-index", "--"] + temoins,
                capture_output=True, text=True)
            if r.returncode not in (0, 1):
                raise RuntimeError(r.stderr.strip()[:120])
            ignores = set(r.stdout.split())
    except Exception as e:
        for i in ("gitignore-secrets", "gitignore-local"):
            res[i] = resultat("illisible", "", "contrôle de .gitignore impossible (" +
                              str(e)[:120] + ") — vérifier que git est installé")
        return
    for i, liste in (("gitignore-secrets", TEMOINS_SECRETS), ("gitignore-local", TEMOINS_LOCAL)):
        non = [t for t in liste if t not in ignores]
        res[i] = resultat("manque" if non else "ok", json.dumps(sorted(ignores & set(liste))),
                          "git n'ignore pas : " + ", ".join(non) if non else "")


def titres(md):
    trouves, bloc = [], False
    for ligne in md.splitlines():
        if ligne.lstrip().startswith(("```", "~~~")):
            bloc = not bloc
        elif not bloc:
            m = re.match(r"^##\s+(.+?)\s*#*\s*$", ligne)
            if m and not ligne.startswith("###"):
                trouves.append(m.group(1))
    return trouves


def section(md, titre):
    lignes, dedans, bloc, contenu = md.splitlines(), False, False, []
    for ligne in lignes:
        if ligne.lstrip().startswith(("```", "~~~")):
            bloc = not bloc
        titre_ligne = None if bloc else re.match(r"^##\s+(.+?)\s*#*\s*$", ligne)
        if titre_ligne and not ligne.startswith("###"):
            if dedans:
                break
            dedans = norm(titre_ligne.group(1)) == norm(titre)
            continue
        if dedans:
            contenu.append(ligne)
    return "\n".join(contenu) if dedans or contenu else None


INTITULE = re.compile(
    r"^\s*(?:#{3,6}\s+|[-*]\s+)?(?:\*\*)?\s*[ÉéEe]carts assumés\s*(?:\*\*)?\s*:?\s*"
    r"(?:\*\*)?\s*(.*?)\s*$", re.IGNORECASE)


def est_aucun(t):
    return norm(t).strip("*_ ").rstrip(".") == "aucun"


def lire_ecarts(sec):
    """-> (écarts {id: justification}, None) ou (None, raison si illisible)."""
    lignes = sec.splitlines()
    for i, ligne in enumerate(lignes):
        m = INTITULE.match(ligne)
        if m:
            break
    else:
        return None, "intitulé « Écarts assumés » absent de la section"
    reste = m.group(1)
    if reste:
        return ({}, None) if est_aucun(reste) else \
            (None, "texte inattendu après l'intitulé « Écarts assumés » : « " + reste[:60] + " »")
    j = i + 1
    while j < len(lignes) and not lignes[j].strip():
        j += 1
    if j >= len(lignes) or not lignes[j].lstrip().startswith("|"):
        if j < len(lignes) and est_aucun(lignes[j]):
            return {}, None
        return None, "ni « Aucun. » ni tableau après l'intitulé « Écarts assumés »"
    rangs = []
    while j < len(lignes) and lignes[j].lstrip().startswith("|"):
        rangs.append([c.strip() for c in lignes[j].strip().strip("|").split("|")])
        j += 1
    if len(rangs) < 2 or norm(rangs[0][0]) != "point" or len(rangs[0]) < 3 \
            or not all(re.fullmatch(r":?-{3,}:?", c) for c in rangs[1]):
        return None, "en-tête du tableau des écarts assumés inattendu"
    ecarts = {}
    for r in rangs[2:]:
        m = re.fullmatch(r"`([a-z0-9][a-z0-9-]*)`", r[0])
        if not m or len(r) < 3 or not r[1]:
            return None, "ligne du tableau des écarts assumés illisible : « " + \
                "|".join(r)[:60] + " » (point entre accents graves et justification attendus)"
        ecarts[m.group(1)] = r[1]
    return ecarts, None


def controler_claude_md(src, res):
    """Retourne les écarts assumés lus (dict, vide si aucun ou illisible)."""
    md = texte(src.lire("CLAUDE.md"))
    ids_sections = ["section-" + slug(t) for t in SECTIONS]
    if md is None:
        for i in ids_sections + ["rattachement"]:
            res[i] = resultat("manque", "", "CLAUDE.md est absent")
        return {}
    presents = {norm(t) for t in titres(md)}
    for rel in src.regles():
        presents |= {norm(t) for t in titres(texte(src.lire(rel)) or "")}
    for t, i in zip(SECTIONS, ids_sections):
        ok = norm(t) in presents
        res[i] = resultat("ok" if ok else "manque", t if ok else "",
                          "" if ok else "le titre « ## " + t + " » est absent du CLAUDE.md "
                          "et de .claude/rules/")
    sec = section(md, "Rattachement au référentiel")
    if sec is None:
        res["rattachement"] = resultat("manque", "", "section « Rattachement au référentiel » "
                                       "absente du CLAUDE.md")
        return {}
    problemes = []
    # La date de la ligne « Dernière vérification complète » n'est pas une version.
    version = re.search(r"`(\d{4}-\d{2}-\d{2}(?:-\d+)?)`", LIGNE_CHECKUP.sub("", sec))
    referentiel = "ce dépôt est le référentiel" in norm(sec.replace("*", ""))
    if not version and not referentiel:
        problemes.append("aucune version déclarée (attendue entre accents graves, ex. "
                         "`2026-12-16`)")
    ecarts, raison = lire_ecarts(sec)
    if raison:
        problemes.append(raison + " — aucun écart assumé n'est appliqué")
    res["rattachement"] = resultat("manque" if problemes else "ok", norm(sec),
                                   " ; ".join(problemes))
    return ecarts or {}


def evaluer(src):
    res = {}
    controler_reglages(src, res)
    controler_scripts(src, res)
    controler_gitignore(src, res)
    res["config-openspec"] = resultat(
        "ok" if src.lire("openspec/config.yaml") is not None else "manque", "",
        "" if src.lire("openspec/config.yaml") is not None else "openspec/config.yaml est absent")
    ecarts = controler_claude_md(src, res)
    for i, r in res.items():
        if r["statut"] != "ok" and i in ecarts:
            r["statut"] = "exception"
    return res, ecarts


# --------------------------------------------------------------------------- messages

def decrire(i, r):
    fichier, role, perte, _ = POINTS[i]
    return ("- " + i + " (" + fichier + ")" + (" : " + r["detail"] if r["detail"] else "") +
            "\n  Rôle : " + role + ". Si perdu : " + perte + ".")


def demander(raison):
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": raison,
    }}, ensure_ascii=False))


# --------------------------------------------------------------------------- niveau 1

def est_fichier_methode(rel, racine):
    if rel in FICHIERS_METHODE or rel.startswith(".claude/hooks/") or est_regle(rel):
        return True
    return rel.startswith(GABARITS) and (racine / MARQUE_REFERENTIEL).is_file()


def niveau1(charge, racine):
    entree = charge.get("tool_input") or {}
    chemin = entree.get("file_path")
    if not isinstance(chemin, str) or not chemin:
        return
    try:
        rel = Path(chemin.replace("\\", "/")).resolve().relative_to(racine.resolve()).as_posix()
    except (ValueError, OSError):
        return  # hors du projet
    if not est_fichier_methode(rel, racine):
        return

    disque = Disque(racine)
    avant_brut = disque.lire(rel)
    notes = []
    if charge.get("tool_name") == "Write":
        contenu = entree.get("content")
        apres_brut = contenu.encode("utf-8") if isinstance(contenu, str) else avant_brut
    else:
        ancien, nouveau = entree.get("old_string"), entree.get("new_string")
        t = texte(avant_brut)
        if t is not None and isinstance(ancien, str) and isinstance(nouveau, str) \
                and ancien not in t and "\r\n" in t and "\r" not in ancien \
                and ancien.replace("\n", "\r\n") in t:
            # Fichier aux fins de ligne Windows, texte donné avec des fins Unix.
            ancien, nouveau = ancien.replace("\n", "\r\n"), nouveau.replace("\n", "\r\n")
        if t is None or not isinstance(ancien, str) or not isinstance(nouveau, str) \
                or ancien not in t:
            notes.append("Texte à remplacer introuvable tel quel (fins de ligne, apostrophes "
                         "typographiques…) : la modification n'a pas pu être simulée, les "
                         "points protégés n'ont PAS été vérifiés — relire la modification "
                         "soi-même avant d'accepter.")
            apres_brut = avant_brut
        else:
            n = -1 if entree.get("replace_all") else 1
            apres_brut = t.replace(ancien, nouveau, n).encode("utf-8")

    avant, ecarts_avant = evaluer(disque)
    apres, ecarts_apres = evaluer(Surcharge(disque, rel, apres_brut))

    retires, modifies, retablis, deja = [], [], [], []
    for i in POINTS:
        a, b = avant[i], apres[i]
        if a["statut"] == "ok" and b["statut"] != "ok":
            ligne = decrire(i, b)
            if b["statut"] == "exception":
                ligne += "\n  Inscrit en écart assumé : « " + ecarts_apres[i] + " »."
            retires.append(ligne)
        elif a["statut"] != "ok" and b["statut"] == "ok":
            retablis.append(i)
        elif a["statut"] == "ok" and a["preuve"] != b["preuve"]:
            modifies.append(i)
        elif a["statut"] in ("manque", "illisible") and b["statut"] in ("manque", "illisible"):
            deja.append(i)
    ajoutes = [e for e in ecarts_apres if e not in ecarts_avant]
    enleves = [e for e in ecarts_avant if e not in ecarts_apres]

    msg = ["Protection de la méthode — modification d'un fichier de méthode : " + rel,
           "Claude doit avoir expliqué dans son message ce que cette modification change et "
           "pourquoi ; sinon, refuser et lui demander de le faire."]
    if rel.startswith(GABARITS):
        msg.append("Original du référentiel : cette modification change ce que recevront "
                   "les projets.")
        nom = rel[len(GABARITS + "hooks/"):] if rel.startswith(GABARITS + "hooks/") else ""
        if nom in EMPREINTES and apres_brut is not None \
                and hashlib.sha256(apres_brut).hexdigest() != EMPREINTES[nom]:
            msg.append("Empreinte de " + nom + " modifiée : mettre à jour EMPREINTES dans "
                       "method-guard.py dans le même commit (vérifier avec "
                       "`python3 " + MARQUE_REFERENTIEL + " --empreintes`).")
    if rel.startswith(".claude/hooks/"):
        msg.append("Script copié du référentiel : on ne le modifie pas ici, on modifie "
                   "l'original puis on le recopie tel quel.")
    msg += notes
    if retires:
        msg.append("Points protégés retirés :\n" + "\n".join(retires))
    if modifies:
        msg.append("Points protégés modifiés (toujours présents) : " + ", ".join(modifies))
    if ajoutes:
        msg.append("Écarts assumés ajoutés : " +
                   " ; ".join("`" + e + "` (« " + ecarts_apres[e] + " »)" for e in ajoutes))
    if enleves:
        msg.append("Écarts assumés retirés : " + ", ".join("`" + e + "`" for e in enleves))
    if retablis:
        msg.append("Points protégés rétablis : " + ", ".join(retablis))
    if not (retires or modifies or ajoutes or enleves or retablis or notes):
        msg.append("Aucun point protégé touché.")
    if deja:
        msg.append("Déjà manquants avant cette modification : " + ", ".join(deja))
    demander("\n".join(msg))


# --------------------------------------------------------------------------- niveau 2

_SEPARATEURS = {";", "&&", "||", "|", "|&", "&", "(", ")", "\n"}
_OPTS_GIT = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path",
             "--super-prefix"}
_SHELLS = {"bash", "sh", "dash", "zsh", "ksh"}
_ADD_SANS_EFFET = {"-v", "--verbose", "-f", "--force", "--", "-N", "--intent-to-add"}
_ADD_TOUT = {"-A", "--all", "-u", "--update", "--no-ignore-removal"}
_COMMIT_VALEUR_COURTE = set("mFCct")
_COMMIT_VALEUR_LONGUE = {"--message", "--file", "--author", "--date", "--template",
                         "--reuse-message", "--reedit-message", "--fixup", "--squash",
                         "--cleanup", "--trailer"}


def charger_detection():
    chemin = Path(__file__).resolve().parent / "code-review-gate.py"
    try:
        spec = importlib.util.spec_from_file_location("code_review_gate", chemin)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return (module._tokenize, module._is_git_commit, module.REASON,
                getattr(module, "_looks_like_commit", None))
    except Exception:
        return None


# Règle de sûreté, si la détection chargée ne l'apporte pas (copie plus ancienne).
_RESSEMBLE_COMMIT = re.compile(r"\bgit\b[\s\S]*\bcommit\b")


# Copie du rappel de `code-review-gate.py` (REASON), utilisée seulement si ce script est
# illisible : `code-review-gate.py` se tait quand la protection est active, c'est donc
# ici que le rappel est fait, dans la même demande que le contrôle.
RAPPEL_SECOURS = (
    "Rappel gate /code-review : ce commit touche-t-il du comportement ou une "
    "surface sensible (logique métier, schéma de données, appel externe, "
    "auth/sécurité) ? Si oui, /code-review doit être lancé par l'utilisateur "
    "avant de continuer. Dispense possible pour typo/doc/formatage/renommage "
    "sans impact comportemental ; dans un projet majoritairement documentaire, "
    "la documentation est le contenu : seules les fautes de frappe et la mise "
    "en forme sont dispensées."
)

# Première ligne de toute demande faite au commit : Claude Code coupe les textes longs
# (« … (+N more lines) »), elle annonce donc les deux sujets avant le détail.
RESUME_RIEN = ("Avant commit — rappel /code-review ; protection de la méthode : aucun point "
               "protégé manquant.")


def entete_commit(sujet):
    return ("Avant commit — protection de la méthode : " + sujet +
            " ; et rappel /code-review (en fin de message).\n\n")


def analyser_ajouts(jetons, dossier, tokenize=None):
    """-> (ajouts, retraits, suivis, dossier_commit) : chemins absolus que la commande
    ajoute à l'index (True = tout le disque, fichiers nouveaux compris) ou en retire avant
    le commit ;
    suivis = tous les fichiers déjà suivis par git sont ajoutés (`commit -a`, `add -u`) ;
    dossier_commit = dossier où s'exécute le `git commit`.
    Les chemins sont lus depuis le dossier courant (`cd X`, `git -C X` suivis) ; les
    sous-commandes `bash -c "…"`, `sh -c '…'` et `eval …` sont analysées aussi."""
    etat = {"dossier": str(dossier), "tout": False, "suivis": False,
            "ajouts": [], "retraits": [], "dossier_commit": None,
            "chemins_commit": [], "inclure": False, "non_analyse": False}
    _analyser(jetons, etat, tokenize, 0)
    # `git commit <chemins>` sans `-i` : seuls ces chemins sont commités (le reste : HEAD).
    seuls = etat["chemins_commit"] if etat["chemins_commit"] and not etat["inclure"] \
        else None
    return ((True if etat["tout"] else etat["ajouts"]), etat["retraits"], etat["suivis"],
            etat["dossier_commit"] or str(dossier), seuls, etat["non_analyse"])


def autre_depot(dossier, racine):
    """Vrai si `dossier` appartient à un autre dépôt git que le projet."""
    try:
        r = subprocess.run(["git", "-C", dossier, "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True)
    except OSError:
        return False
    if r.returncode != 0:
        # Pas un dépôt lisible : autre dépôt seulement si le dossier est hors du projet.
        try:
            Path(dossier).resolve().relative_to(racine.resolve())
            return False
        except (ValueError, OSError):
            return True
    return Path(r.stdout.strip()).resolve() != racine.resolve()


def _joindre(dossier, chemin):
    return os.path.normpath(os.path.join(dossier, os.path.expanduser(chemin)))


def _sans_heredoc(jetons):
    """Retire `<<` et son mot de fin : le corps du heredoc est déjà retiré par la
    détection, et les commandes qui suivent restent à analyser."""
    sortie, k = [], 0
    while k < len(jetons):
        if jetons[k] == "<<":
            k += 2
            continue
        sortie.append(jetons[k])
        k += 1
    return sortie


def _analyser(jetons, etat, tokenize, profondeur):
    jetons = _sans_heredoc(jetons)
    n = len(jetons)
    for i, tok in enumerate(jetons):
        en_tete = i == 0 or jetons[i - 1] in _SEPARATEURS
        if tokenize and profondeur < 3 and tok in _SHELLS | {"eval"}:
            k = i + 1
            while k < n and jetons[k].startswith("-") and jetons[k] != "--":
                k += 1
            if k < n:
                script = " ".join(jetons[k:]) if tok == "eval" else jetons[k]
                interne = tokenize(script)
                if interne:
                    _analyser(interne, etat, tokenize, profondeur + 1)
                elif interne is None:
                    etat["non_analyse"] = True  # texte du sous-shell non découpable
            continue
        if tok == "cd" and en_tete:
            if i + 1 < n and jetons[i + 1] not in _SEPARATEURS:
                cible = jetons[i + 1]
                if not cible.startswith("-") and "$" not in cible:
                    etat["dossier"] = _joindre(etat["dossier"], cible)
            continue
        if tok != "git":
            continue
        k, dossier = i + 1, etat["dossier"]
        while k < n and jetons[k].startswith("-"):
            if jetons[k] == "-C" and k + 1 < n:
                dossier = _joindre(dossier, jetons[k + 1])
            k += 2 if jetons[k] in _OPTS_GIT else 1
        if k >= n:
            continue
        sous, k = jetons[k], k + 1
        args = []
        while k < n and jetons[k] not in _SEPARATEURS:
            if jetons[k] and set(jetons[k]) <= set("<>&"):
                # Redirection (`> f`, `2>&1`, `< f`) : ni elle, ni sa cible, ni le numéro
                # de flux collé devant (`2`) ne sont des chemins à commiter.
                if args and args[-1].isdigit():
                    args.pop()
                k += 2
                continue
            args.append(jetons[k])
            k += 1
        if sous == "add":
            for a in args:
                if a in ("-u", "--update"):
                    etat["suivis"] = True
                elif a in _ADD_TOUT or a.startswith(":"):
                    etat["tout"] = True
                elif a.startswith("-") and a not in _ADD_SANS_EFFET:
                    etat["tout"] = True  # option non comprise : on prend le disque
                elif not a.startswith("-"):
                    etat["ajouts"].append(_joindre(dossier, a))
        elif sous == "rm":
            etat["retraits"] += [_joindre(dossier, a) for a in args if not a.startswith("-")]
        elif sous == "commit":
            etat["dossier_commit"] = dossier
            j, apres_tirets = 0, False
            while j < len(args):
                a = args[j]
                if apres_tirets or not a.startswith("-"):
                    etat["ajouts"].append(_joindre(dossier, a))
                    etat["chemins_commit"].append(_joindre(dossier, a))
                elif a == "--":
                    apres_tirets = True
                elif a in ("--all", "--include", "-i", "--only", "-o"):
                    if a == "--all":
                        etat["suivis"] = True
                    if a in ("--include", "-i"):
                        etat["inclure"] = True
                elif a.startswith("--"):
                    if a in _COMMIT_VALEUR_LONGUE:
                        j += 1
                else:
                    for p, lettre in enumerate(a[1:]):
                        if lettre == "a":
                            etat["suivis"] = True
                        if lettre == "i":
                            etat["inclure"] = True
                        if lettre in _COMMIT_VALEUR_COURTE:
                            if p == len(a) - 2:
                                j += 1
                            break
                j += 1


def relatifs(chemins, racine):
    """Chemins absolus -> chemins relatifs à la racine du projet (hors projet : ignorés)."""
    if chemins is True:
        return True
    sortie = []
    for c in chemins:
        try:
            rel = Path(c).resolve().relative_to(racine.resolve()).as_posix()
        except (ValueError, OSError):
            continue
        sortie.append(rel)
    return sortie


def niveau2(charge, racine):
    commande = (charge.get("tool_input") or {}).get("command", "")
    if not isinstance(commande, str):
        return
    pannes, non_analysee = [], False
    detection = charger_detection()
    if detection is None:
        if not re.search(r"\bgit\b[^;&|]*\bcommit\b", commande):
            return
        pannes.append("Détection des commits indisponible : .claude/hooks/code-review-gate.py "
                      "est absent ou illisible (le recopier depuis le référentiel). Contrôle "
                      "lancé par précaution.")
        import shlex
        try:
            jetons = shlex.split(commande)
        except ValueError:
            jetons = commande.split()
        tokenize, rappel = None, RAPPEL_SECOURS
    else:
        tokenize, est_commit, rappel, ressemble = detection
        jetons = tokenize(commande)
        if jetons is None:
            # Découpage impossible : règle de sûreté, jamais de silence sur ce qui
            # ressemble à un commit. Contrôle sur l'index, sans les ajouts de la commande.
            if not (ressemble(commande) if ressemble else
                    _RESSEMBLE_COMMIT.search(commande)):
                return
            non_analysee = True
            pannes.append("Commande non analysée (guillemets déséquilibrés ou forme "
                          "imprévue) : traitée comme un commit par précaution. Contrôle "
                          "fait sur le contenu indexé ; les ajouts faits par la commande "
                          "elle-même n'ont pas pu être pris en compte.")
            jetons = []
        elif not jetons or not est_commit(jetons):
            return

    # Une seule demande par commit : code-review-gate.py se tait quand ce script est actif
    # (deux demandes au même appel : Claude Code n'affiche qu'un des deux textes).
    ajouts, retraits, suivis, dossier_commit, seuls, sous_non_analyse = analyser_ajouts(
        jetons, charge.get("cwd") or racine, tokenize)
    if sous_non_analyse and not non_analysee:
        non_analysee = True
        pannes.append("Commande non analysée en partie (texte d'un `bash -c`/`eval` non "
                      "découpable) : les ajouts qu'il fait n'ont pas pu être pris en compte.")
    if autre_depot(dossier_commit, racine):
        demander(rappel)  # autre dépôt : rappel seul, ce garde-fou ne protège que ce projet
        return

    try:
        r = subprocess.run(["git", "-C", str(racine), "rev-parse", "--is-inside-work-tree"],
                           capture_output=True, text=True)
        dans_git = r.returncode == 0
    except OSError:
        dans_git = False
    if not dans_git:
        demander(entete_commit("contrôle impossible") +
                 "Protection de la méthode — contrôle avant commit impossible : " +
                 str(racine) + " n'est pas un dépôt git lisible, ou git est absent. Les "
                 "points protégés n'ont pas été contrôlés.\n\n" + rappel)
        return

    res, ecarts = evaluer(ACommiter(racine, relatifs(ajouts, racine),
                                    relatifs(retraits, racine), suivis,
                                    None if seuls is None else relatifs(seuls, racine)))
    manquants = [i for i in POINTS if res[i]["statut"] in ("manque", "illisible")]
    if not manquants and not pannes:
        demander(RESUME_RIEN + "\n\n" + rappel)
        return
    sujet = (str(len(manquants)) + " point(s) manquant(s) (" + ", ".join(manquants) + ")"
             if manquants else "contrôle fait par précaution, à lire")
    if non_analysee:
        sujet = "commande non analysée" + (", " + sujet if manquants else "")
    msg = [entete_commit(sujet) + "Protection de la méthode — contrôle avant commit :"]
    msg += pannes
    if manquants:
        msg.append(str(len(manquants)) + " point(s) protégé(s) manquant(s) dans ce qui va "
                   "être commité :")
        for i in manquants:
            msg.append(decrire(i, res[i]) + "\n  Piste : " + POINTS[i][3] + ", " + ECART + ".")
    demander("\n".join(msg) + "\n\n" + rappel)


# --------------------------------------------------------------------------- empreintes

def verifier_empreintes():
    """Règle de publication : les originaux de livrables/gabarits/hooks/ ont-ils les
    empreintes inscrites dans EMPREINTES ? À lancer à la racine du référentiel."""
    ecart = False
    for nom, attendu in EMPREINTES.items():
        chemin = Path(GABARITS) / "hooks" / nom
        try:
            h = hashlib.sha256(chemin.read_bytes()).hexdigest()
        except OSError:
            print("ILLISIBLE " + str(chemin) + " (lancer depuis la racine du référentiel)")
            ecart = True
            continue
        if h == attendu:
            print("OK       " + nom)
        else:
            print("DIFFÈRE  " + nom + " : inscrite " + attendu + ", réelle " + h +
                  " -> mettre à jour EMPREINTES dans " + MARQUE_REFERENTIEL)
            ecart = True
    return 1 if ecart else 0


def est_un_commit(charge):
    """Après une erreur interne : la commande est-elle un commit ? Même détection que
    `code-review-gate.py` (qui se tait quand ce script est actif : le rappel ne doit pas se
    perdre) ; une expression simple seulement si cette détection est inutilisable."""
    commande = str((charge.get("tool_input") or {}).get("command"))
    try:
        detection = charger_detection()
        if detection is not None:
            jetons = detection[0](commande)
            if jetons is not None:
                return bool(jetons) and detection[1](jetons)
    except Exception:
        pass
    return re.search(r"\bgit\b[^;&|]*\bcommit\b", commande) is not None


# --------------------------------------------------------------------------- vérification

def verifier_complet():
    """`--verifier` : tous les points protégés sur le disque, bilan lisible, sans rien
    demander ni modifier. Code 0 si aucun point ne manque, 1 sinon (ou si le contrôle est
    impossible : jamais « conforme » sans avoir contrôlé)."""
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                           text=True)
    except OSError:
        r = None
    if r is None or r.returncode != 0:
        print("Vérification complète impossible : le dossier courant n'est pas dans un dépôt "
              "git, ou git est absent. Piste : se placer à la racine du projet, puis relancer "
              "python3 -B .claude/hooks/method-guard.py --verifier")
        return 1
    racine = Path(r.stdout.strip())
    res, ecarts = evaluer(Disque(racine))
    print("Vérification complète des points protégés — " + str(racine) + " (fichiers du "
          "disque)")
    manquants = []
    for i in POINTS:
        st = res[i]["statut"]
        if st == "ok":
            print("OK        " + i)
        elif st == "exception":
            print("ASSUMÉ    " + i + " — écart assumé : " + ecarts.get(i, ""))
        else:
            manquants.append(i)
            print(("MANQUANT  " if st == "manque" else "ILLISIBLE ") + i)
    if manquants:
        print("\n" + str(len(manquants)) + " point(s) protégé(s) manquant(s) :")
        for i in manquants:
            print(decrire(i, res[i]) + "\n  Piste : " + POINTS[i][3] + ", " + ECART + ".")
        return 1
    print("\nVérification complète : aucun point protégé manquant.")
    return 0


# --------------------------------------------------------------------------- rappel /checkup

LIGNE_CHECKUP = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?derni[eè]re v[ée]rification "
                           r"compl[eè]te[^:\n]*:\s*(.*)$", re.IGNORECASE | re.MULTILINE)
MOIS_RAPPEL = 3


def plus_mois(jour, n):
    import calendar
    import datetime
    m = jour.month - 1 + n
    annee, mois = jour.year + m // 12, m % 12 + 1
    return datetime.date(annee, mois, min(jour.day, calendar.monthrange(annee, mois)[1]))


def rappel_checkup(racine, aujourd_hui=None):
    """Texte du rappel de /checkup, ou None si la dernière vérification complète date de
    3 mois ou moins."""
    import datetime
    aujourd_hui = aujourd_hui or datetime.date.today()
    lancer = " Lancez /checkup pour faire le bilan du projet ; à sa fin, il propose de " \
             "mettre cette date à jour."
    md = texte(Disque(racine).lire("CLAUDE.md"))
    if md is None:
        return "Rappel /checkup : CLAUDE.md est absent ou illisible, la date de la dernière " \
               "vérification complète n'a pas pu être lue." + lancer
    sec = section(md, "Rattachement au référentiel")
    if sec is None:
        return "Rappel /checkup : le CLAUDE.md n'a pas de section « Rattachement au " \
               "référentiel », donc pas de date de dernière vérification complète." + lancer
    m = LIGNE_CHECKUP.search(sec)
    if not m:
        return "Rappel /checkup : aucune date de dernière vérification complète n'est " \
               "déclarée dans la section « Rattachement au référentiel » du CLAUDE.md." + lancer
    valeur = m.group(1).strip()
    if norm(valeur).strip("`*_ .") == "aucune":
        return "Rappel /checkup : aucune vérification complète de ce projet n'a encore été " \
               "faite (CLAUDE.md, section « Rattachement au référentiel »)." + lancer
    # La date doit ouvrir la valeur (avec ou sans accents graves) : sinon la version qui
    # suit, « (version `…`) », serait prise pour elle sans rien dire.
    d = re.match(r"`?(\d{4})-(\d{2})-(\d{2})(?![\d-])`?", valeur)
    try:
        jour = datetime.date(int(d.group(1)), int(d.group(2)), int(d.group(3)))
    except (AttributeError, ValueError):
        jour = None
    if jour is None or jour > aujourd_hui:
        return "Rappel /checkup : la date de la dernière vérification complète est illisible " \
               "(« " + valeur[:60] + " » ; attendu : `AAAA-MM-JJ`, pas dans le futur)." + lancer
    if aujourd_hui > plus_mois(jour, MOIS_RAPPEL):
        return "Rappel /checkup : la dernière vérification complète de ce projet date du " + \
               jour.isoformat() + ", il y a plus de " + str(MOIS_RAPPEL) + " mois." + lancer
    return None


def lancer_rappel():
    """`--rappel-checkup` (consigne SessionStart) : affiche le rappel à l'utilisateur et le
    transmet à Claude. Toujours code 0 : ne bloque jamais le démarrage."""
    try:
        racine = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
        message = rappel_checkup(racine)
    except Exception as e:  # panne visible, jamais bloquante
        message = "Rappel /checkup : erreur interne du contrôle de date (" + \
                  type(e).__name__ + " : " + str(e)[:150] + "). Signaler le problème " \
                  "(script .claude/hooks/method-guard.py) et lancer /checkup."
    if message:
        sys.stdout.reconfigure(encoding="utf-8")
        print(json.dumps({
            "systemMessage": message,
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": message + " (Répéter ce rappel à l'utilisateur dans la "
                                     "première réponse.)",
            }}, ensure_ascii=False))
    return 0


def main():
    if "--empreintes" in sys.argv[1:]:
        return verifier_empreintes()
    if "--verifier" in sys.argv[1:]:
        return verifier_complet()
    if "--rappel-checkup" in sys.argv[1:]:
        return lancer_rappel()
    try:
        charge = json.load(sys.stdin)
    except Exception:
        return 0
    if not isinstance(charge, dict):
        return 0
    racine = Path(os.environ.get("CLAUDE_PROJECT_DIR") or charge.get("cwd") or os.getcwd())
    outil = charge.get("tool_name")
    try:
        if outil in ("Edit", "Write"):
            niveau1(charge, racine)
        elif outil == "Bash":
            niveau2(charge, racine)
    except Exception as e:  # panne visible, jamais bloquante
        if outil in ("Edit", "Write") or (outil == "Bash" and est_un_commit(charge)):
            demander((entete_commit("erreur interne") if outil == "Bash" else "") +
                     "Protection de la méthode — erreur interne du contrôle (" + type(e).__name__ +
                     " : " + str(e)[:200] + "). Rien n'a été vérifié ; signaler le problème "
                     "(script .claude/hooks/method-guard.py, original dans le référentiel)." +
                     ("\n\n" + RAPPEL_SECOURS if outil == "Bash" else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
