#!/bin/bash
# tools/loop/lead-sync.sh (P-01 item 2): the owner's `lead-sync` shell function as a script. It refreshes the lead's
# mirror folder from this repository's HEAD: everything at the mirror's top level is replaced except `_lead/` (the
# lead's files) and `_handoff/` (handoff.sh's copies), then MIRROR_COMMIT.txt gets "<HEAD hash> <subject>".
#
# Usage: tools/loop/lead-sync.sh [--mirror DIR]      (DIR defaults to mirror= in ~/.crashlab-loop.conf)
# Exit: 0 mirrored; 2 refused (no mirror, not a mirror, HEAD holds _lead/ or _handoff/; the lock below not taken: held
# by another run past the wait, a symlink, can't be opened; a bad test wait); 1 git or tar failed.
# Order: HEAD is archived into a tar inside the mirror first; nothing is removed unless that succeeded.
# One run at a time (R336, P-03; finding F-SYNC1): two runs at once (the post-commit hook's and a manual one, or two
# hooks) removed each other's archive (the find below removes every top-level name but its own), and one failed with
# the mirror INCOMPLETE. So a run first takes an exclusive flock on ~/.crashlab-loop-sync.lock (outside every mirror,
# one for all of them, never removed, as next.sh's ~/.crashlab-loop-state.lock) and holds it on fd 9 until it exits;
# its children inherit fd 9. If another run holds it, it waits up to 300 s, then refuses (exit 2) before touching the
# mirror. Test-only wait: CRASHLAB_LOOP_SYNC_WAIT (1 to 300 s, so only shorter) is read only with
# CRASHLAB_LOOP_TEST=1, and in test mode any other value is refused (R337 Q3).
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
lock=$HOME/.crashlab-loop-sync.lock
wait_s=300
if [ "${CRASHLAB_LOOP_TEST:-}" = 1 ] && [ -n "${CRASHLAB_LOOP_SYNC_WAIT+set}" ]; then
  if ! [[ $CRASHLAB_LOOP_SYNC_WAIT =~ ^[1-9][0-9]{0,2}$ ]] || [ "$CRASHLAB_LOOP_SYNC_WAIT" -gt 300 ]; then
    loop_die "CRASHLAB_LOOP_SYNC_WAIT must be 1 to 300 (whole seconds, no sign or leading zero) in test mode:" \
      "refused, the mirror is unchanged"
  fi
  wait_s=$CRASHLAB_LOOP_SYNC_WAIT
fi
[ ! -L "$lock" ] || loop_die "$(loop_show "$lock") is a symlink: refused, the mirror is unchanged"
if ! { exec 9>>"$lock"; } 2>/dev/null; then
  loop_die "cannot open the lock $(loop_show "$lock"): refused, the mirror is unchanged"
fi
if ! flock -n 9; then
  echo "$LOOP_NAME: another lead-sync.sh holds $(loop_show "$lock"): waiting up to $wait_s s" >&2
  flock -w "$wait_s" 9 \
    || loop_die "another lead-sync.sh holds $(loop_show "$lock") (waited $wait_s s): refused, the mirror is unchanged"
fi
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
