#!/bin/bash
# tools/loop/handoff.sh (P-01 item 3): hands a plan or report to the lead without a commit. It copies a file from this
# repository into the mirror's `_handoff/<card>-<name>`, behind one header line, then runs lead-sync.sh. The owner's
# "check" to the lead means: read `_handoff/`.
#
# Header: `# handoff: card=<ID> commit=<HEAD> file=<committed|changed|untracked> time=<UTC> source=<path> sha256=<..>`
#   file=committed: the file is HEAD's; changed: it differs from HEAD; untracked: HEAD has no such file.
#   sha256 is the SHA-256 of the bytes after the header (the header line, a blank line, then the file's bytes).
# Stricter than asked (P-01, with a test): a file holding the home folder's path is refused.
# One read (P-01c scope 4, D1, R245): the source is opened once (no symlink followed, a FIFO never waited on) and the
# opened file is checked, not the path: a regular file with one link (a second link could be a file outside the
# repository), inside this repository, not under build/. Its bytes go into a snapshot in `_handoff/` (mode 600), and
# the home check, the git state, the sha256 and the copy all come from that snapshot; the copy's bytes after the
# header are hashed again and must equal the header's sha256.
# No overwrite (P-01b item 4, B04; P-01c scope 5, D2, R246): an existing `_handoff/<card>-<name>` is refused, naming
# it. The finished copy is published with link(2) (`ln -T`), which fails if the name holds anything, so neither a
# concurrent hand-off of the same name nor any other writer of that name is ever replaced; of two concurrent hand-offs
# of one name, one is refused. No name is created before that. To hand a file over again, give it another name:
# --as NAME (the header keeps the source path). A file system without hard links refuses every hand-off (fails closed).
#
# Usage: tools/loop/handoff.sh [--mirror DIR] [--card ID] [--as NAME] [--no-sync] <file>
#   the card comes from a docs/evidence/<ID>/ path, else from --card; ID is one or two capital letters, a dash, two
#   digits, then lower-case letters or digits (P-01, SP-01, ST-01, S-02, T-04b; P-01c scope 9, R250); --no-sync skips
#   lead-sync.sh;
#   NAME is [A-Za-z0-9][A-Za-z0-9._-]{0,80} (no slash), and the copy is `_handoff/<card>-<NAME>`.
# Exit: 0 copied (and synced); 2 refused; 1 the copy or the sync failed.
set -euo pipefail
LOOP_NAME=handoff
. "$(dirname "$0")/common.sh"

arg_mirror= card= sync=yes src= as= as_given=no
while [ $# -gt 0 ]; do
  case $1 in
    --mirror) arg_mirror=${2:?--mirror needs a folder}; shift 2 ;;
    --card) card=${2:?--card needs an ID}; shift 2 ;;
    --as) [ $# -ge 2 ] || loop_die "--as needs a name"; as=$2; as_given=yes; shift 2 ;;
    --no-sync) sync=no; shift ;;
    -*) loop_die "unknown option $1" ;;
    *) [ -z "$src" ] || loop_die "one file only"; src=$1; shift ;;
  esac
done
[ -n "$src" ] || loop_die "usage: tools/loop/handoff.sh [--mirror DIR] [--card ID] [--as NAME] [--no-sync] <file>"
if [ "$as_given" = yes ] && ! [[ $as =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$ ]]; then
  loop_die "--as '$as' is not a name like plan-2.md (letters, digits, . _ -, no slash)"
fi
loop_unset_git
[ -f "$src" ] && [ ! -L "$src" ] || loop_die "$src is not a regular file"
abs=$(realpath -e -- "$src")
case $abs in "$LOOP_ROOT"/*) ;; *) loop_die "$src is not inside this repository" ;; esac
rel=${abs#"$LOOP_ROOT"/}
case $rel in build/*) loop_die "$rel is under build/ (not the repository's files): refused" ;; esac
if [ -z "$card" ] && [[ $rel =~ ^docs/evidence/([^/]+)/ ]]; then card=${BASH_REMATCH[1]}; fi
[ -n "$card" ] || loop_die "no card: give --card ID for a file outside docs/evidence/<ID>/"
[[ $card =~ ^[A-Z]{1,2}-[0-9]{2}[a-z0-9]*$ ]] || loop_die "card '$card' is not an ID like P-01, SP-01 or T-04b"
M=$(loop_mirror "$arg_mirror")
dest_dir=$M/_handoff
mkdir -p -- "$dest_dir"
if [ "$as_given" = yes ]; then name=$card-$as; else name=$card-$(basename -- "$rel"); fi
dest=$dest_dir/$name
exists() { loop_die "_handoff/$name exists: refused (pass another name: --as NAME)"; }
if [ -e "$dest" ] || [ -L "$dest" ]; then exists; fi

snap=$dest_dir/.$name.snap.$$
tmp=$dest_dir/.$name.tmp.$$
trap 'rm -f -- "${snap:?}" "${tmp:?}"' EXIT
# The one read of the source (D1): open it once, check what was opened, copy its bytes into the snapshot.
snapshot_py='
import os, stat, sys
src, snap, root, shown = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
def refuse(why):
    sys.stderr.write("handoff: %s: %s: refused\n" % (shown, why))
    sys.exit(2)
try:
    fd = os.open(src, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
except OSError as e:
    refuse("cannot be opened without following a link (%s)" % e.strerror)
st = os.fstat(fd)
if not stat.S_ISREG(st.st_mode):
    refuse("the opened file is not a regular file")
if st.st_nlink != 1:
    refuse("the opened file has %d hard links (one may be a file outside the repository)" % st.st_nlink)
real = os.readlink("/proc/self/fd/%d" % fd)
if real.endswith(" (deleted)") or not real.startswith(root + "/"):
    refuse("the opened file is not inside this repository")
rel = real[len(root) + 1:]
if rel.startswith("build/"):
    refuse("the opened file is under build/")
out = os.open(snap, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
while True:
    chunk = os.read(fd, 1 << 20)
    if not chunk:
        break
    while chunk:
        chunk = chunk[os.write(out, chunk):]
os.close(out)
end = os.fstat(fd)
if (end.st_size, end.st_mtime_ns) != (st.st_size, st.st_mtime_ns):
    refuse("the file changed while it was read")
print(rel)
'
rc=0
opened=$(python3 -I -c "$snapshot_py" "$abs" "$snap" "$LOOP_ROOT" "$rel") || rc=$?
[ "$rc" = 0 ] || { LOOP_RC=$rc; [ "$rc" = 2 ] || LOOP_RC=1; loop_die "the source could not be read once (see above)"; }
[ "$opened" = "$rel" ] || loop_die "$rel moved while it was opened (the opened file is $opened): refused"
if grep -qF -- "$HOME" "$snap"; then
  loop_die "$rel holds the home folder's path: refused (write it as ~)"
fi
head=$(git -C "$LOOP_ROOT" rev-parse --verify HEAD^{commit}) || { LOOP_RC=1 loop_die "git rev-parse HEAD failed"; }
if ! git -C "$LOOP_ROOT" cat-file -e "$head:$rel" 2>/dev/null; then
  state=untracked
elif [ "$(git -C "$LOOP_ROOT" rev-parse "$head:$rel")" = "$(git -C "$LOOP_ROOT" hash-object --no-filters --stdin < "$snap")" ]; then
  state=committed
else
  state=changed
fi
sha=$(sha256sum < "$snap" | cut -d' ' -f1)
now=$(date -u +%Y-%m-%dT%H:%M:%SZ)
header=$(printf '# handoff: card=%s commit=%s file=%s time=%s source=%s sha256=%s' "$card" "$head" "$state" "$now" "$rel" "$sha")
if ! { printf '%s\n\n' "$header"; cat -- "$snap"; } > "$tmp"; then
  LOOP_RC=1 loop_die "copy failed"
fi
hlen=$(printf '%s\n\n' "$header" | wc -c)
[ "$(tail -c "+$((hlen + 1))" -- "$tmp" | sha256sum | cut -d' ' -f1)" = "$sha" ] \
  || { LOOP_RC=1 loop_die "the copy's bytes after the header are not the snapshot's: nothing published"; }
# Publish (D2): link(2) fails if the name holds anything at all.
if ! err=$(ln -T -- "$tmp" "$dest" 2>&1); then
  if [ -e "$dest" ] || [ -L "$dest" ]; then exists; fi
  LOOP_RC=1 loop_die "cannot publish _handoff/$name (link failed: ${err##*: }): nothing published"
fi
loop_say "copied $rel ($state at ${head:0:12}, sha256 $sha) to _handoff/$name"
if [ "$sync" = yes ]; then
  bash "$LOOP_ROOT/tools/loop/lead-sync.sh" --mirror "$M" || { LOOP_RC=1 loop_die "the copy is in place; lead-sync.sh failed"; }
fi
