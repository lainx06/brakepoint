#!/bin/bash
# tools/loop/handoff.sh (P-01 item 3): hands a plan or report to the lead without a commit. It copies a file from this
# repository into the mirror's `_handoff/<card>-<name>`, behind one header line, then runs lead-sync.sh. The owner's
# "check" to the lead means: read `_handoff/`.
#
# Header: `# handoff: card=<ID> commit=<HEAD> file=<committed|changed|untracked> time=<UTC> source=<path> sha256=<..>`
#   file=committed: the file is HEAD's; changed: it differs from HEAD; untracked: HEAD has no such file.
#   sha256 is the source file's (the copy is the header line, then the file's bytes unchanged).
# Stricter than asked (P-01, with a test): a file holding the home folder's path is refused.
# No overwrite (P-01b item 4, B04): an existing `_handoff/<card>-<name>` is refused, naming it. The name is reserved
# with the shell's noclobber (an O_EXCL create) before the copy is moved onto it, so of two concurrent handoffs of one
# name, one is refused. To hand a file over again, give it another name: --as NAME (the header keeps the source path).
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
if grep -qF -- "$HOME" "$abs"; then
  loop_die "$rel holds the home folder's path: refused (write it as ~)"
fi
M=$(loop_mirror "$arg_mirror")

head=$(git -C "$LOOP_ROOT" rev-parse --verify HEAD^{commit}) || { LOOP_RC=1 loop_die "git rev-parse HEAD failed"; }
if ! git -C "$LOOP_ROOT" cat-file -e "$head:$rel" 2>/dev/null; then
  state=untracked
elif [ "$(git -C "$LOOP_ROOT" rev-parse "$head:$rel")" = "$(git -C "$LOOP_ROOT" hash-object --no-filters -- "$rel")" ]; then
  state=committed
else
  state=changed
fi
sha=$(sha256sum -- "$abs" | cut -d' ' -f1)
now=$(date -u +%Y-%m-%dT%H:%M:%SZ)
dest_dir=$M/_handoff
mkdir -p -- "$dest_dir"
if [ "$as_given" = yes ]; then name=$card-$as; else name=$card-$(basename -- "$rel"); fi
dest=$dest_dir/$name
exists() { loop_die "_handoff/$name exists: refused (pass another name: --as NAME)"; }
if [ -e "$dest" ] || [ -L "$dest" ]; then exists; fi
if ! ( set -C; : > "$dest" ) 2>/dev/null; then     # reserve the name (O_EXCL): a concurrent handoff loses here
  if [ -e "$dest" ] || [ -L "$dest" ]; then exists; fi
  LOOP_RC=1 loop_die "cannot create _handoff/$name"
fi
tmp=$dest_dir/.$name.tmp.$$
if ! { printf '# handoff: card=%s commit=%s file=%s time=%s source=%s sha256=%s\n\n' \
         "$card" "$head" "$state" "$now" "$rel" "$sha"
       cat -- "$abs"; } > "$tmp"; then
  rm -f -- "${tmp:?}"
  [ -s "$dest" ] || rm -f -- "${dest:?}"           # our own empty reservation
  LOOP_RC=1 loop_die "copy failed"
fi
mv -f -- "$tmp" "$dest"
loop_say "copied $rel ($state at ${head:0:12}, sha256 $sha) to _handoff/$name"
if [ "$sync" = yes ]; then
  bash "$LOOP_ROOT/tools/loop/lead-sync.sh" --mirror "$M" || { LOOP_RC=1 loop_die "the copy is in place; lead-sync.sh failed"; }
fi
