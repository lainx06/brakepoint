# tools/loop/common.sh (P-01): shared by the loop scripts; sourced, never run. Process tooling, not lab code.
#
# The mirror folder's path is never written in a committed file (A5 item 4 refuses that path form). It comes from
# --mirror DIR, or from the line `mirror=<absolute path>` in ~/.crashlab-loop.conf (outside the repository, written
# by the owner once).

LOOP_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)
LOOP_CONF=$HOME/.crashlab-loop.conf

loop_die() { echo "$LOOP_NAME: $*" >&2; exit "${LOOP_RC:-2}"; }
loop_say() { echo "$LOOP_NAME: $*"; }

# Every GIT_* variable redirects or configures git (git sets GIT_DIR, GIT_INDEX_FILE etc. for hooks; the builder's
# harness injects GIT_CONFIG_*). The loop's git calls name the repository with -C and run with none of them.
loop_unset_git() {
  local v
  for v in $(compgen -e); do
    case $v in GIT_*) unset "$v" ;; esac
  done
}

# loop_mirror DIR-OR-EMPTY: prints the mirror folder (from the argument, else the conf file), checked: absolute, not
# "/", an existing directory, and either empty or holding MIRROR_COMMIT.txt (so a wrong path is never wiped).
loop_mirror() {
  local m=${1:-}
  if [ -z "$m" ]; then
    [ -f "$LOOP_CONF" ] || loop_die "no --mirror given and no ~/.crashlab-loop.conf (owner step: write mirror=<path> there)"
    m=$(sed -n 's/^mirror=//p' "$LOOP_CONF" | tail -n 1)
    [ -n "$m" ] || loop_die "~/.crashlab-loop.conf has no mirror=<path> line"
  fi
  case $m in /*) ;; *) loop_die "the mirror path must be absolute" ;; esac
  m=${m%/}
  [ -n "$m" ] || loop_die "the mirror path is /, refused"
  [ -d "$m" ] || loop_die "mirror folder missing: $(loop_show "$m")"
  if [ -n "$(ls -A -- "$m")" ] && [ ! -f "$m/MIRROR_COMMIT.txt" ]; then
    loop_die "$(loop_show "$m") is not empty and has no MIRROR_COMMIT.txt: refused (not a mirror)"
  fi
  printf '%s\n' "$m"
}

# A path as printed: the home folder shown as ~ (output may be copied into evidence). T-01f (R286 B1): HOME is compared
# and cut as data (quoted patterns are literal in bash), never made into sed program text; only the home folder itself
# or a path below it is shown with ~.
loop_show() {
  local p=$1 h=${HOME%/}
  if [ -n "$h" ] && { [ "$p" = "$h" ] || [[ $p == "$h"/* ]]; }; then p="~${p#"$h"}"; fi
  printf '%s' "$p"
}
