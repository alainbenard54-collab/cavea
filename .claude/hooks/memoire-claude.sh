#!/usr/bin/env bash
# GABARIT — original unique. Copié tel quel vers :
#   - <projet>/.claude/hooks/memoire-claude.sh   (Phase 0 du guide de mise en place)
#   - ~/.claude/hooks/memoire-claude.sh           (poste, consignes transitoires :
#                                                  voir livrables/outillage-poste/)
# Toute modification se fait ici, puis est recopiée partout.
#
# Sauvegarde / restauration de la mémoire Claude Code d'un projet dans <projet>/.local/memoire-claude/
#
#   memoire-claude.sh sauvegarde    (consigne SessionEnd)   : mémoire → .local/memoire-claude/
#                                    (miroir : une note supprimée de la mémoire disparaît aussi
#                                    de la sauvegarde ; rien n'est touché si la mémoire ne
#                                    contient aucune note)
#   memoire-claude.sh restauration  (consigne SessionStart) : .local/memoire-claude/ → mémoire,
#                                    seulement si la mémoire ne contient aucune note (ex. après
#                                    réinstallation) ; n'écrase jamais un fichier présent.
#                                    Claude Code a pu lire la mémoire avant la restauration :
#                                    le message demande de relancer la session.
#
# Reçoit sur stdin le JSON de la consigne (champs transcript_path et cwd ; python3 requis pour
# le lire). Dans un dossier sans .local/ (pas un projet du référentiel), ne fait rien en silence.
# Dans un projet doté de .local/, toute impossibilité de sauvegarder est signalée au démarrage
# de la session avec une piste (règle : une sauvegarde qui ne marche pas doit se voir) :
#   python3 absent, informations de Claude Code manquantes, projet hors git, .local/ non ignoré
#   par git (la mémoire ne doit jamais devenir versionnable), session hors de la racine du
#   dépôt (sous-dossier, worktree : la mémoire n'y est pas au même endroit), restauration
#   interrompue, et échec de la dernière sauvegarde de fin de session (noté dans
#   .local/memoire-claude.echec, puisqu'un message de fin de session ne serait pas vu).
# Lancé depuis le poste (~/.claude/hooks/), ne fait rien si le projet a sa propre copie du script
# et que son .claude/settings.json la lance : seule la copie du projet agit (pas de double
# exécution pendant la transition).
# Hypothèse : la mémoire de Claude Code est le dossier memory/ voisin de l'historique des
# conversations (transcript_path) ; si Claude Code la déplace, ce script ne la voit plus.
# Doit rester rapide : Claude Code peut couper la consigne de fin de session au bout de 1,5 s.
# Ne bloque jamais Claude Code : toute erreur sort en code 0.

mode="$1"
payload="$(cat)"
inactive="Sauvegarde de la mémoire Claude inactive"

# Message affiché à l'utilisateur au démarrage seulement (en fin de session, il ne serait pas vu).
# $prefixe : message d'un échec précédent, ajouté devant (un seul message par démarrage).
prefixe=""
avertir() {
  local texte="${prefixe:+$prefixe }$1"
  if [ "$mode" = restauration ] && [ -n "$texte" ]; then
    python3 -c 'import json,sys; print(json.dumps({"systemMessage": sys.argv[1]}, ensure_ascii=False))' "$texte" 2>/dev/null \
      || printf '{"systemMessage": "%s"}\n' "$texte"
  fi
  exit 0
}
a_des_notes() { for f in "$1"/*.md; do [ -e "$f" ] && return 0; done; return 1; }

# Copie propre au projet présente dans $1, lancée par ses consignes, et ce n'est pas elle qui
# tourne : la laisser agir seule.
autre_copie() {
  [ -f "$1/.claude/hooks/memoire-claude.sh" ] || return 1
  grep -q "memoire-claude.sh" "$1/.claude/settings.json" 2>/dev/null || return 1
  [ "$(readlink -f "$1/.claude/hooks/memoire-claude.sh" 2>/dev/null)" != "$(readlink -f "${BASH_SOURCE[0]}" 2>/dev/null)" ]
}

if ! command -v python3 >/dev/null 2>&1; then
  projet="${CLAUDE_PROJECT_DIR:-}"
  [ -n "$projet" ] && [ -d "$projet/.local" ] || exit 0
  autre_copie "$projet" && exit 0
  avertir "$inactive : python3 est absent du poste. Piste : l'installer (sudo apt install python3)."
fi

lire() { python3 -c 'import json,sys; print(json.load(sys.stdin).get(sys.argv[1]) or "")' "$1" <<<"$payload" 2>/dev/null; }
transcript="$(lire transcript_path)"
projet="${CLAUDE_PROJECT_DIR:-$(lire cwd)}"
[ -n "$projet" ] || exit 0
autre_copie "$projet" && exit 0

racine="$(git -C "$projet" rev-parse --show-toplevel 2>/dev/null)"
if [ -z "$racine" ]; then
  [ -d "$projet/.local" ] || exit 0
  avertir "$inactive : ce dossier n'est pas un dépôt git, impossible de vérifier que .local/ est ignoré. Piste : lancer Claude Code depuis un projet git (ou git init)."
fi
[ -d "$racine/.local" ] || exit 0

# Session hors de la racine du dépôt (sous-dossier) ou dans un worktree : ne rien faire, prévenir.
if [ "$(readlink -f "$projet")" != "$(readlink -f "$racine")" ] \
   || [ "$(git -C "$racine" rev-parse --absolute-git-dir 2>/dev/null)" != "$(cd "$racine" && readlink -f "$(git rev-parse --git-common-dir 2>/dev/null)")" ]; then
  avertir "$inactive : session ouverte hors de la racine du projet ($racine). Piste : relancer Claude Code depuis la racine."
fi

[ -n "$transcript" ] || avertir "$inactive : Claude Code n'a pas transmis l'emplacement de la conversation (transcript_path), la mémoire est introuvable. Piste : une nouvelle version de Claude Code a peut-être changé ses consignes ; vérifier le script .claude/hooks/memoire-claude.sh."

memoire="$(dirname "$transcript")/memory"
sauvegarde="$racine/.local/memoire-claude"
echec="$racine/.local/memoire-claude.echec"
git -C "$racine" check-ignore -q "$sauvegarde/MEMORY.md" 2>/dev/null \
  || avertir "$inactive : git n'ignore pas .local/ (la mémoire deviendrait versionnable). Piste : ajouter la ligne .local/ au .gitignore du projet."

case "$mode" in
  sauvegarde)
    a_des_notes "$memoire" || exit 0
    if mkdir -p "$sauvegarde" && cp -p "$memoire"/*.md "$sauvegarde"/ 2>/dev/null; then
      for f in "$sauvegarde"/*.md; do
        [ -e "$f" ] || continue
        [ -e "$memoire/$(basename "$f")" ] || rm -f "$f"
      done
      rm -f "$echec"
    else
      # Rien n'est supprimé de la sauvegarde ; l'échec sera signalé au prochain démarrage.
      echo "La dernière sauvegarde de la mémoire Claude (fin de session du $(date '+%Y-%m-%d %H:%M')) a échoué. Piste : faire de la place sur le disque ou vérifier les droits de .local/memoire-claude/ ; elle sera retentée à la fin de cette session." > "$echec" 2>/dev/null
    fi
    ;;
  restauration)
    if [ -f "$echec" ]; then
      prefixe="$(cat "$echec" 2>/dev/null)"; rm -f "$echec"
      prefixe="${prefixe:-La dernière sauvegarde de la mémoire Claude a échoué.}"
    fi
    if ! a_des_notes "$memoire" && a_des_notes "$sauvegarde"; then
      mkdir -p "$memoire" || avertir "Échec de la restauration de la mémoire Claude : impossible de créer $memoire. Piste : vérifier l'espace disque et les droits, puis relancer Claude Code."
      copies=()
      for f in "$sauvegarde"/*.md; do
        cible="$memoire/$(basename "$f")"
        [ -e "$cible" ] && continue
        if cp -p "$f" "$cible" 2>/dev/null; then
          copies+=("$cible")
        else
          # Échec : remettre la mémoire vide, sinon la fin de session alignerait la sauvegarde
          # sur une mémoire incomplète et effacerait les notes non restaurées.
          rm -f "${copies[@]}" "$cible"
          avertir "Échec de la restauration de la mémoire Claude depuis .local/memoire-claude/ : mémoire laissée vide, sauvegarde intacte. Piste : faire de la place sur le disque ou vérifier les droits, puis relancer Claude Code."
        fi
      done
      avertir "Mémoire Claude restaurée depuis .local/memoire-claude/. Quitter et relancer Claude Code pour qu'elle soit prise en compte."
    fi
    avertir ""
    ;;
esac
exit 0
