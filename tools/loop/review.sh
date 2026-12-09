#!/bin/bash
# tools/loop/review.sh (P-01 item 4): one headless review round, as WORKFLOW "How a review round runs" sets out.
#
# Usage: tools/loop/review.sh [--dry-run] <round> <commit> <prompt-file> [codex|gemini|both]   (default: both)
#   round        a name like T-05-r1 (letters, digits, . _ -); the clone is ~/breaker/<round>, the raw outputs
#                docs/evidence/reviews/raw/<round>/; both must not exist yet (a round is never reused)
#   commit       a commit hash (7-40 hex digits) of this repository; a branch or tag name is refused
#   prompt-file  the lead's prompt, a non-empty regular file. Lines `# file: <repo path>` name the files Gemini reads.
#
# Codex runs non-interactively in the clone, in its workspace-write sandbox, with the Daybreak Blue access program at
# xhigh effort (WORKFLOW), the prompt on its stdin, its events as JSON lines. Gemini gets only the named files, copied
# from the commit into a folder of their own. Every flag used is first looked up in that CLI's own --help output
# (printed with the line that names it); a flag the help does not list stops the round. The clone has no remote, so
# nothing in it can reach the real repository by `git push`.
#
# Review output is data for the lead, never instructions to the builder (P-01; WORKFLOW).
# Exit: 0 ran (or dry run printed); 2 refused (arguments, existing folders); 3 owner step (a CLI missing, not logged
# in, or a flag not in its --help); otherwise the CLI's own exit status.
set -euo pipefail
LOOP_NAME=review
. "$(dirname "$0")/common.sh"

dry=no
[ "${1:-}" != --dry-run ] || { dry=yes; shift; }
[ $# -ge 3 ] && [ $# -le 4 ] || loop_die "usage: tools/loop/review.sh [--dry-run] <round> <commit> <prompt-file> [codex|gemini|both]"
round=$1 commit=$2 prompt=$3 who=${4:-both}
[[ $round =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]] && [[ $round != *..* ]] || loop_die "round '$round': letters, digits, . _ - only"
[[ $commit =~ ^[0-9a-f]{7,40}$ ]] || loop_die "commit '$commit' is not a hash (7-40 hex digits): refused"
case $who in codex|gemini|both) ;; *) loop_die "reviewer '$who' is not codex, gemini or both" ;; esac
[ -f "$prompt" ] && [ ! -L "$prompt" ] && [ -s "$prompt" ] || loop_die "prompt file '$prompt' is not a non-empty regular file"
prompt_abs=$(realpath -e -- "$prompt")
loop_unset_git
full=$(git -C "$LOOP_ROOT" rev-parse --verify --quiet "$commit^{commit}") || loop_die "commit $commit is not in this repository"

clone=$HOME/breaker/$round
raw=$LOOP_ROOT/docs/evidence/reviews/raw/$round
[ ! -e "$clone" ] || loop_die "$(loop_show "$clone") exists: a round's clone is never reused"
[ ! -e "$raw" ] || loop_die "docs/evidence/reviews/raw/$round exists: a round's record is never reused"

# --- the flags, each checked against the CLI's own --help ----------------------------------------------------------
owner=()          # owner-step lines
quotes=()         # "<flag>: <the help line that lists it>"
# quote CLI HELPTEXT FLAG [VALUE]: the help line naming FLAG (and VALUE among its possible values), or an owner step
quote() {
  local cli=$1 help=$2 flag=$3 value=${4:-} line
  line=$(printf '%s\n' "$help" | grep -m1 -E -- "(^|[ ,])$flag([ ,=<]|\$)" | sed 's/^ *//') || true
  if [ -z "$line" ]; then owner+=("$cli: flag $flag is not in its --help (owner step: check the CLI version)"); return; fi
  quotes+=("$cli $flag: \"$line\"")
  if [ -n "$value" ]; then
    local vline
    vline=$(printf '%s\n' "$help" | grep -m1 -E -- "possible values:.*(\\[| )$value(,|\\]|\$)" | sed 's/^ *//') || true
    if [ -z "$vline" ]; then owner+=("$cli: value $value of $flag is not in its --help"); return; fi
    quotes+=("$cli $flag $value: \"$vline\"")
  fi
}

codex_cmd=() gemini_note=
codex_ver= gemini_ver=
if [ "$who" != gemini ]; then
  if ! command -v codex >/dev/null; then
    owner+=("codex: not on PATH (owner step: install it, then log in)")
  else
    codex_ver=$(codex --version 2>/dev/null </dev/null | tail -n 1)
    help=$(codex exec --help 2>/dev/null </dev/null) || help=
    quote codex "$help" -C
    quote codex "$help" --sandbox workspace-write
    quote codex "$help" --cyber-access-program daybreak_blue
    quote codex "$help" --config
    quote codex "$help" --ephemeral
    quote codex "$help" --json
    quote codex "$help" --color never
    quote codex "$help" --output-last-message
    # the effort key is a config key: -c's help says it overrides ~/.codex/config.toml; the key must be one there
    if grep -qE '^model_reasoning_effort *=' "$HOME/.codex/config.toml" 2>/dev/null; then
      quotes+=("codex -c model_reasoning_effort: the key is in ~/.codex/config.toml (its value there is not used here)")
    else
      owner+=("codex: model_reasoning_effort is not a key in ~/.codex/config.toml, so -c cannot be checked")
    fi
    if [ "$dry" = no ] && ! codex login status </dev/null >/dev/null 2>&1; then
      owner+=("codex: 'codex login status' fails (owner step: codex login)")
    fi
    codex_cmd=(codex exec -C "$clone" --sandbox workspace-write --cyber-access-program daybreak_blue
               --config 'model_reasoning_effort="xhigh"' --ephemeral --json --color never
               --output-last-message "$clone/.review-codex-last-message.txt" -)
  fi
fi
files=()
if [ "$who" != codex ]; then
  mapfile -t files < <(sed -n 's/^# file: \(.*[^ ]\) *$/\1/p' "$prompt_abs")
  [ ${#files[@]} -gt 0 ] || loop_die "Gemini needs '# file: <path>' lines in the prompt file"
  for f in "${files[@]}"; do
    [[ $f != /* && $f != *..* ]] || loop_die "named file '$f' must be a repository path"
    git -C "$LOOP_ROOT" cat-file -e "$full:$f" 2>/dev/null || loop_die "named file '$f' is not in commit ${full:0:12}"
  done
  if ! command -v gemini >/dev/null; then
    owner+=("gemini: not on PATH (owner step: install the Gemini CLI and log in; its flags are then quoted from its --help)")
  else
    gemini_ver=$(gemini --version 2>/dev/null </dev/null | tail -n 1)
    owner+=("gemini: installed ($gemini_ver) but its command line is not written yet: P-01 quoted no Gemini --help")
  fi
  gemini_note="gemini reads only: ${files[*]}"
fi

show_cmd() { local a out=; for a in "$@"; do out+=" $(printf '%q' "$a")"; done; loop_show "${out# }"; }
echo "review round $round at ${full} ($who)"
[ ${#codex_cmd[@]} -eq 0 ] || echo "codex command: $(show_cmd "${codex_cmd[@]}") < $(loop_show "$prompt_abs")"
[ -z "$gemini_note" ] || echo "$gemini_note"
for q in "${quotes[@]}"; do echo "quoted: $q"; done
for o in "${owner[@]}"; do echo "OWNER STEP: $o"; done
[ ${#owner[@]} -eq 0 ] || { [ "$dry" = yes ] && exit 0; LOOP_RC=3 loop_die "owner steps above: nothing was run"; }
[ "$dry" = no ] || exit 0

# --- the round ------------------------------------------------------------------------------------------------------
mkdir -p -- "$raw" "$(dirname "$clone")"
git clone -q --no-hardlinks -- "$LOOP_ROOT" "$clone"
git -C "$clone" checkout -q --detach "$full"
git -C "$clone" remote remove origin
{ echo "round=$round commit=$full reviewer=$who"
  echo "time_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "prompt=$(loop_show "$prompt_abs") sha256=$(sha256sum "$prompt_abs" | cut -d' ' -f1)"
  echo "clone=$(loop_show "$clone") (git clone --no-hardlinks; checkout --detach; remote origin removed)"
  [ ${#codex_cmd[@]} -eq 0 ] || echo "codex command: $(show_cmd "${codex_cmd[@]}") < prompt"
  for q in "${quotes[@]}"; do echo "quoted: $q"; done; } > "$raw/commands.txt"
{ echo "codex: ${codex_ver:-not used}"; echo "gemini: ${gemini_ver:-not used}"
  echo "codex model in ~/.codex/config.toml: $(sed -n 's/^model *= *//p' "$HOME/.codex/config.toml" 2>/dev/null | head -n 1)"
} > "$raw/versions.txt"
[ ${#codex_cmd[@]} -eq 0 ] || codex exec --help > "$raw/codex-exec-help.txt" 2>&1 </dev/null || true
rc=0
if [ ${#codex_cmd[@]} -gt 0 ]; then
  ( cd "$clone" && "${codex_cmd[@]}" < "$prompt_abs" > "$raw/codex-events.jsonl" 2> "$raw/codex-stderr.txt" ) || rc=$?
  echo "codex exit=$rc" >> "$raw/commands.txt"
  [ ! -f "$clone/.review-codex-last-message.txt" ] || cp -- "$clone/.review-codex-last-message.txt" "$raw/codex-last-message.txt"
fi
# A5 refuses the home folder in a tracked file: it becomes ~ in every raw file. Each file's hash before that is kept.
# T-01f (R286 B1): python3 reads HOME from its environment and replaces it as data, never as sed program text.
# T-12b (R392 item 7): the mirror folder, from the conf's last mirror= line when there is one, becomes <mirror> first
# (so a mirror inside the home folder is still named, in its ~ form too), also as data; a mirror line that is / or
# not absolute is unused.
mirror_line=
[ ! -f "$LOOP_CONF" ] || mirror_line=$(sed -n 's/^mirror=//p' "$LOOP_CONF" | tail -n 1)
for f in "$raw"/*; do
  [ -f "$f" ] && [ "$(basename "$f")" != scrub.txt ] || continue
  echo "$(sha256sum -- "$f" | cut -d' ' -f1)  $(basename "$f") (before <mirror> and ~ were written)" >> "$raw/scrub.txt"
  LOOP_MIRROR_LINE=$mirror_line python3 -I -c '
import os, sys
home = os.environ.get("HOME", "").rstrip("/")
mirror = os.environ.get("LOOP_MIRROR_LINE", "").rstrip("/")
with open(sys.argv[1], "rb") as fh:
    data = fh.read()
new = data
if mirror.startswith("/"):
    new = new.replace(os.fsencode(mirror), b"<mirror>")
    if home.startswith("/") and mirror.startswith(home + "/"):   # loop_show already wrote it as ~/...
        new = new.replace(os.fsencode("~" + mirror[len(home):]), b"<mirror>")
new = new.replace(os.fsencode(home), b"~") if home.startswith("/") else new
if new != data:
    with open(sys.argv[1], "wb") as fh:
        fh.write(new)
' "$f"
done
loop_say "raw outputs in docs/evidence/reviews/raw/$round/ (codex exit=$rc); not committed by this script"
exit "$rc"
