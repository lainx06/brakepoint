#!/bin/bash
# tools/loop/lead-sync.sh (P-01 item 2): the owner's `lead-sync` shell function as a script. It refreshes the lead's
# mirror folder from this repository's HEAD: everything at the mirror's top level is replaced except `_lead/` (the
# lead's files) and `_handoff/` (handoff.sh's copies), then MIRROR_COMMIT.txt gets "<HEAD hash> <subject>".
#
# Usage: tools/loop/lead-sync.sh [--mirror DIR]      (DIR defaults to mirror= in ~/.crashlab-loop.conf)
# Exit: 0 mirrored; 2 refused (no mirror, not a mirror, HEAD holds _lead/ or _handoff/); 1 git or tar failed.
# Order: HEAD is archived into a tar inside the mirror first; nothing is removed unless that succeeded.
set -euo pipefail
LOOP_NAME=lead-sync
. "$(dirname "$0")/common.sh"

arg_mirror=
while [ $# -gt 0 ]; do
  case $1 in
    --mirror) arg_mirror=${2:?--mirror needs a folder}; shift 2 ;;
    *) loop_die "usage: tools/loop/lead-sync.sh [--mirror DIR]" ;;
  esac
done
loop_unset_git
M=$(loop_mirror "$arg_mirror")

head=$(git -C "$LOOP_ROOT" rev-parse --verify HEAD^{commit}) || { LOOP_RC=1 loop_die "git rev-parse HEAD failed"; }
top=$(git -C "$LOOP_ROOT" ls-tree --name-only "$head") || { LOOP_RC=1 loop_die "git ls-tree HEAD failed"; }
if printf '%s\n' "$top" | grep -qx -e _lead -e _handoff; then
  loop_die "HEAD has a top-level _lead or _handoff: extracting it would overwrite the lead's files, refused"
fi

tarname=.lead-sync-$$.tar
tarpath=$M/$tarname
if ! git -C "$LOOP_ROOT" archive -o "$tarpath" "$head"; then
  rm -f -- "${tarpath:?}"
  LOOP_RC=1 loop_die "git archive HEAD failed; the mirror is unchanged"
fi
# While the old files go and the new ones arrive, MIRROR_COMMIT.txt says so (and keeps the folder a mirror).
echo "INCOMPLETE sync of $head (lead-sync.sh did not finish)" > "$M/MIRROR_COMMIT.txt"
find "$M" -mindepth 1 -maxdepth 1 ! -name _lead ! -name _handoff ! -name "$tarname" ! -name MIRROR_COMMIT.txt \
  -exec rm -rf -- {} +
if ! tar -x -f "$tarpath" -C "$M"; then
  rm -f -- "${tarpath:?}"
  LOOP_RC=1 loop_die "tar -x failed; the mirror is incomplete (MIRROR_COMMIT.txt says INCOMPLETE)"
fi
rm -f -- "${tarpath:?}"
git -C "$LOOP_ROOT" log -1 --format='%H %s' "$head" > "$M/MIRROR_COMMIT.txt"
loop_say "mirrored $(cat "$M/MIRROR_COMMIT.txt")"
