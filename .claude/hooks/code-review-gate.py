#!/usr/bin/env python3
"""GABARIT — copier vers `.claude/hooks/code-review-gate.py` (Phase 0 du guide de mise
en place, en même temps que `.claude/settings.json`). Copié tel quel, pas de passe
éditoriale.

Gate /code-review — rappel avant un `git commit`.

Hook PreToolUse/Bash de type `command` (voir `.claude/settings.json`). Lit la charge
utile du hook sur stdin ; si la commande Bash est un vrai `git commit`, émet
`permissionDecision: "ask"` pour que Claude Code marque une pause et que l'utilisateur
confirme si `/code-review` doit d'abord être lancé. Toute autre commande : `exit 0`
silencieux, l'appel d'outil se poursuit sans modification.

Le filtrage `git commit` est fait ICI, pas par une clé `if` sur l'entrée de hook :
`if` est documenté mais n'a pas été honoré de façon fiable en pratique (le rappel se
déclenchait alors sur TOUTES les commandes Bash). Voir `referentiel-standardise.md` §4.
Hypothèse d'environnement : `python3` disponible sur le poste (aucun fallback fourni) ;
l'entrée de hook dans `.claude/settings.json` protège l'absence du script par un test
`[ -f ]` pour qu'un script manquant reste un no-op et ne bloque jamais Bash.

La commande est découpée en tokens shell (`shlex`) plutôt qu'analysée par une regex sur
la chaîne brute : ça distingue la structure shell du texte. Conséquences voulues —
`echo "… git commit …"` et un corps de heredoc (`<<EOF … EOF`) ne déclenchent PAS ;
`GIT_COMMITTER_DATE=… git commit`, `sudo git commit`, `git config alias.ci commit` sont
classés correctement ; `bash -c "git commit"`, `sh -lc '…'` et `eval "…"` sont
ré-analysés (leur argument-script est retokenisé).
Avant le découpage (`_prepare`, depuis la version qui suit 2026-12-16) : le corps de
chaque heredoc est retiré — ses apostrophes faisaient échouer `shlex`, et le commit
passait en silence — et chaque retour à la ligne hors guillemets devient un séparateur
de commandes (un `git commit` seul sur sa ligne est reconnu ; `\\` en fin de ligne
continue la commande). Règle de sûreté : une commande qui ne peut toujours pas être
découpée mais dont le texte contient `git` puis `commit` donne le rappel, précédé de
« Commande non analysée » — jamais de silence. Elle vaut aussi pour le texte d'un
`bash -c`/`eval` non découpable. Le texte de chaque `$(…)` est analysé comme une
commande, même dans une chaîne entre guillemets (la substitution s'exécute) :
`echo "$(git commit …)"` déclenche.
NE détecte volontairement pas : un commit obscurci (variable, base64, alias git) ni un
commit sur un shell distant (`ssh hôte "…"`). Le rappel textuel du gabarit CLAUDE.md
reste le filet portable pour ces cas.

Quand la protection de la méthode est active (`method-guard.py` à côté de ce script ET
lancé sur `Bash` par `.claude/settings.json`), ce script se tait : `method-guard.py` fait
au commit une seule demande qui reprend ce rappel (REASON) avec le résultat de son
contrôle. Raison (constaté le 2026-12-16) : quand deux consignes demandent l'accord au
même appel, Claude Code n'affiche qu'un des deux textes. Au moindre doute (fichier
absent ou qui ne se compile pas, settings illisible), le rappel est émis ici comme
avant. Limite : ce script lit `.claude/settings.json` sur le disque, alors que Claude
Code ne prend en compte une consigne ajoutée qu'à la session suivante — relancer la
session après avoir ajouté les consignes de `method-guard.py`, avant tout commit.
"""
import json
import re
import shlex
import sys
from pathlib import Path

REASON = (
    "Rappel gate /code-review : ce commit touche-t-il du comportement ou une "
    "surface sensible (logique métier, schéma de données, appel externe, "
    "auth/sécurité) ? Si oui, /code-review doit être lancé par l'utilisateur "
    "avant de continuer. Dispense possible pour typo/doc/formatage/renommage "
    "sans impact comportemental ; dans un projet majoritairement documentaire, "
    "la documentation est le contenu : seules les fautes de frappe et la mise "
    "en forme sont dispensées."
)
# Préfixe du rappel quand la commande n'a pas pu être découpée (règle de sûreté).
NOT_ANALYZED = (
    "Commande non analysée (guillemets déséquilibrés ou forme imprévue) : traitée comme "
    "un commit par précaution.\n\n"
)

# Tokens qui marquent une frontière de commande : `git` juste après l'un d'eux (ou en
# tête) est en position de commande.
_SEPARATORS = {";", "&&", "||", "|", "|&", "&", "(", ")", "\n"}
# Préfixes « transparents » qui exécutent la commande suivante sans sous-shell.
_WRAPPERS = {
    "command", "sudo", "doas", "env", "time",
    "nice", "nohup", "stdbuf", "setsid",
}
# Lanceurs de sous-shell : leur argument-script est ré-analysé (`bash -c "git commit"`).
_SHELLS = {"bash", "sh", "dash", "zsh", "ksh"}
# Options globales de `git` qui consomment le token suivant comme valeur.
_VALUE_OPTS = {
    "-C", "-c", "--git-dir", "--work-tree",
    "--namespace", "--exec-path", "--super-prefix",
}
_ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


# Opérateur de heredoc et son mot de fin : `<<MOT`, `<<'MOT'`, `<<"MOT"`, `<<-MOT`.
# Le mot nu commence par une lettre ou `_` : `<< 2`, `<<=` ne sont pas des heredocs.
_HEREDOC = re.compile(
    r"<<(-?)[ \t]*(?:'([^'\n]*)'|\"([^\"\n]*)\"|\\?([A-Za-z_][^\s;&|<>()'\"`]*))")
# Ce qui ressemble à un commit dans un texte qu'on n'a pas pu découper (règle de sûreté).
_LOOKS_LIKE_COMMIT = re.compile(r"\bgit\b[\s\S]*\bcommit\b")


def _looks_like_commit(command):
    """Règle de sûreté : texte non découpable qui contient `git` puis `commit`."""
    return isinstance(command, str) and _LOOKS_LIKE_COMMIT.search(command) is not None


def _prepare(command):
    """Texte prêt pour shlex : corps des heredocs retirés, retour à la ligne hors
    guillemets = séparateur de commandes (` ; `), ligne terminée par `\\` jointe à la
    suivante. Les guillemets sont suivis d'une ligne à l'autre pour ne pas couper un
    message `-m "…"` écrit sur plusieurs lignes ; un heredoc est reconnu hors guillemets,
    ou entre guillemets doubles à l'intérieur de `$(…)` (forme `-m "$(cat <<'EOF' …)"`)."""
    lines = command.split("\n")
    out = []
    quote, subst, arith = None, 0, 0
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        pending = []
        comment = False
        j, n = 0, len(line)
        while j < n:
            c = line[j]
            if quote == "'":
                if c == "'":
                    quote = None
            elif c == "\\":
                j += 1
            elif quote == '"' and c == '"':
                quote, subst = None, 0
            elif quote == '"' and line.startswith("$(", j) and not line.startswith("$((", j):
                subst += 1
                j += 1
            elif quote == '"' and c == ")" and subst:
                subst -= 1
            elif quote is None and c in "'\"":
                quote = c
            elif quote is None and c == "#" and (j == 0 or line[j - 1] in " \t;&|()"):
                comment = True  # commentaire jusqu'à la fin de la ligne
                break
            elif line.startswith("((", j):
                arith += 1  # `((…))` / `$((…))` : `<<` y est un décalage, pas un heredoc
                j += 1
            elif line.startswith("))", j) and arith:
                arith -= 1
                j += 1
            elif (quote is None or subst) and not arith and line.startswith("<<", j) \
                    and not line.startswith("<<<", j):
                m = _HEREDOC.match(line, j)
                if m:
                    mot = next(g for g in m.groups()[1:] if g is not None)
                    pending.append((m.group(1) == "-", mot))
                    j = m.end()
                    continue
            j += 1
        if quote is None and not pending and not comment and line.endswith("\\") \
                and (len(line) - len(line.rstrip("\\"))) % 2 == 1:
            out.append(line[:-1])  # ligne continuée : même commande
            continue
        out.append(line + ("\n" if quote else "\n ; "))
        for tabs, mot in pending:  # corps des heredocs de cette ligne, dans l'ordre
            while i < len(lines):
                fin = lines[i].lstrip("\t") if tabs else lines[i]
                i += 1
                if fin == mot:
                    break
    return "".join(out)


def _skip_heredoc_ops(tokens):
    """Retire l'opérateur `<<` et son mot de fin (le corps est déjà retiré)."""
    out, k = [], 0
    while k < len(tokens):
        if tokens[k] == "<<":
            k += 2
            continue
        out.append(tokens[k])
        k += 1
    return out


def _tokenize(command):
    command = _prepare(command)
    # Les backticks ne sont pas dans le jeu de ponctuation de shlex : les remplacer par
    # une espace pour que `` `git commit` `` soit vu comme des tokens `git` / `commit`.
    command = command.replace("`", " ")
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        return list(lexer)
    except ValueError:
        return None  # guillemets déséquilibrés, etc. → l'appelant applique la règle de sûreté


def _substitutions(token):
    """Textes des `$(…)` d'un jeton (même venu d'une chaîne entre guillemets doubles :
    la substitution s'exécute) ; `$((…))` est un calcul, ignoré."""
    found, start = [], 0
    while True:
        k = token.find("$(", start)
        if k < 0:
            return found
        if token.startswith("$((", k):
            start = k + 3
            continue
        depth, j = 1, k + 2
        while j < len(token) and depth:
            depth += {"(": 1, ")": -1}.get(token[j], 0)
            j += 1
        found.append(token[k + 2:j - 1 if depth == 0 else j])
        start = j


def _script_is_commit(script, depth):
    """Texte d'un sous-shell (`bash -c`, `eval`, `$(…)`) : commit reconnu, ou texte non
    découpable qui ressemble à un commit (règle de sûreté, jamais de silence)."""
    inner = _tokenize(script)
    if inner is None:
        return _looks_like_commit(script)
    return _is_git_commit(inner, depth + 1)


def _is_git_commit(tokens, _depth=0):
    if not tokens or _depth > 3:
        return False
    for tok in tokens:
        if "$(" in tok and any(_script_is_commit(sub, _depth) for sub in _substitutions(tok)):
            return True
    # Heredoc : le corps est déjà retiré par `_prepare` ; on saute `<<` et le mot de fin,
    # les commandes qui suivent le heredoc restent analysées.
    tokens = _skip_heredoc_ops(tokens)
    n = len(tokens)
    for i, tok in enumerate(tokens):
        # Sous-shell explicite : `bash -c "<script>"`, `sh -lc '<script>'`,
        # `eval "<script>"` — on ré-analyse l'argument-script.
        if tok in _SHELLS or tok == "eval":
            k = i + 1
            while k < n and tokens[k].startswith("-") and tokens[k] != "--":
                k += 1
            if k < n and _script_is_commit(tokens[k], _depth):
                return True
            if tok == "eval" and k < n and _script_is_commit(" ".join(tokens[k:]), _depth):
                return True
        if tok != "git":
            continue
        # `git` en position de commande : en tête, ou juste après un séparateur, en
        # autorisant des affectations d'environnement `NAME=VALUE` et des préfixes
        # transparents (`sudo`, `command`, `env`, `time`…) devant.
        j = i - 1
        while j >= 0 and (_ENV_ASSIGN.match(tokens[j]) or tokens[j] in _WRAPPERS):
            j -= 1
        if j >= 0 and tokens[j] not in _SEPARATORS:
            continue  # `git` est un argument d'une autre commande
        # avancer au-delà des options globales jusqu'à la sous-commande
        k = i + 1
        while k < n:
            t = tokens[k]
            if t in _VALUE_OPTS:
                k += 2
            elif t.startswith("-"):
                k += 1
            else:
                break
        if k < n and tokens[k] == "commit":
            return True
    return False


def _protection_active() -> bool:
    """Vrai si `method-guard.py` est là et lancé sur `Bash` : il reprend alors ce rappel."""
    hooks_dir = Path(__file__).resolve().parent
    guard = hooks_dir / "method-guard.py"
    if not guard.is_file():
        return False
    try:
        # Script abîmé (copie incomplète, erreur de syntaxe) : il ne pourrait pas faire le
        # rappel, on le fait ici. Compilé en mémoire, rien n'est écrit sur le disque.
        compile(guard.read_bytes(), str(guard), "exec")
    except Exception:
        return False
    try:
        settings = json.loads((hooks_dir.parent / "settings.json").read_text(encoding="utf-8"))
        for entry in settings["hooks"]["PreToolUse"]:
            matcher = entry.get("matcher") or ""
            try:
                couvre = matcher in ("", "*") or re.fullmatch(matcher, "Bash") is not None
            except re.error:
                couvre = matcher == "Bash"
            if couvre and any("method-guard.py" in str(h.get("command", ""))
                              for h in entry.get("hooks", [])):
                return True
    except Exception:
        return False
    return False


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    command = (payload.get("tool_input") or {}).get("command", "")
    if not isinstance(command, str):
        return 0
    tokens = _tokenize(command)
    if tokens is None:
        # Découpage impossible : jamais de silence sur ce qui ressemble à un commit.
        if not _looks_like_commit(command):
            return 0
        reason = NOT_ANALYZED + REASON
    elif not tokens or not _is_git_commit(tokens):
        return 0
    else:
        reason = REASON
    if _protection_active():
        return 0  # method-guard.py fait une seule demande qui reprend ce rappel
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
