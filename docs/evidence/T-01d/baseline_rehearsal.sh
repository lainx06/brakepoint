#!/bin/bash
# T-01d: the owner's baseline steps B1, B2, B3a-B3c and B4 of report.md (R277 Q1), rehearsed in a throwaway clone
# (T-01c's baseline_rehearsal.sh, with T-01d's paths and B3 split into one command per step, R271). Usage, from the
# repository root:  bash docs/evidence/T-01d/baseline_rehearsal.sh
# A clean clone of HEAD in build/t01d/baseline-rehearsal/clone (refused if build/t01d/baseline-rehearsal exists). The
# working tree's docs/evidence/T-01d/proposed-baseline.json is copied in and committed there as a scratch commit (the
# report's commit holds it), and the clone gets a local user name for its commits. Each step is the one line in the
# fenced block after report.md's `- **<step>**` marker, read from the working tree's report.md by this script before it
# changes folder (T-01c's lesson: an empty command is refused), and run with bash -c in the clone, with every GIT_*
# variable removed (the owner's shell has none). Its output (home folder as ~, the mktemp folder as <mktemp>) and exit
# status are recorded under build/t01d/baseline-rehearsal/. Nothing else is written, apart from the mktemp folders the
# steps make and remove; nothing is pushed.
set -u
self=$(cd "$(dirname "$0")" && pwd)/$(basename "$0")
root=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$root" || exit 2
out=build/t01d/baseline-rehearsal
[ ! -e "$out" ] || { echo "refusing: $out exists"; exit 2; }
U=$(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/-u \1/p' | tr '\n' ' ')
gitc() { env $U GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null /usr/bin/git "$@"; }
mkdir -p "$out" || exit 2
c=$out/clone
steps="B1 B2 B3a B3b B3c B4"
python3 -I -B -c '
import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
for n in sys.argv[3].split():
    at = [i for i, l in enumerate(lines) if l.lstrip().startswith("- **%s**" % n)]
    if len(at) != 1:
        sys.exit("rehearsal: %s marker found %d times" % (n, len(at)))
    i = at[0] + 1
    if lines[i].strip() != "```" or lines[i + 2].strip() != "```":
        sys.exit("rehearsal: %s is not a one-line fenced block" % n)
    with open("%s/%s.cmd" % (sys.argv[2], n), "w", encoding="utf-8") as f:
        f.write(lines[i + 1].strip() + "\n")
' docs/evidence/T-01d/report.md "$out" "$steps" || exit 2
{
  echo "# T-01d: the owner's baseline steps rehearsed in a throwaway clone, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "## baseline_rehearsal.sh sha256 $(sha256sum "$self" | cut -d' ' -f1); report.md (working tree) sha256 $(sha256sum docs/evidence/T-01d/report.md | cut -d' ' -f1)"
  for n in $steps; do echo "## $n.cmd sha256 $(sha256sum "$out/$n.cmd" | cut -d' ' -f1)"; done
  gitc clone -q --no-local . "$c" || { echo "clone=FAILED"; exit 2; }
  cp docs/evidence/T-01d/proposed-baseline.json "$c/docs/evidence/T-01d/proposed-baseline.json"
  gitc -C "$c" config user.name rehearsal && gitc -C "$c" config user.email rehearsal@example.invalid
  gitc -C "$c" add docs/evidence/T-01d/proposed-baseline.json
  gitc -C "$c" -c commit.gpgsign=false commit -q -m "rehearsal: the report commit's proposal (scratch clone only)"
  echo "## clone: HEAD $(gitc -C "$c" rev-parse HEAD) (parent $(gitc -C "$c" rev-parse HEAD~1)), git status --porcelain lines: $(gitc -C "$c" status --porcelain | wc -l)"
  for n in $steps; do
    echo "## $n: $(cut -c1-160 "$out/$n.cmd")$( [ "$(wc -c < "$out/$n.cmd")" -gt 161 ] && echo ' ...')"
    cmd=$(cat "$out/$n.cmd")
    [ -n "$cmd" ] || { echo "## $n: refusing: empty command"; exit 2; }
    ( cd "$c" && env $U bash -c "$cmd" ) > "$out/$n.out" 2>&1 < /dev/null
    rc=$?
    sed -e "s#$HOME#~#g" -e "s#${TMPDIR:-/tmp}/tmp[A-Za-z0-9.]*#<mktemp>#g" "$out/$n.out"
    echo "## $n bash exit status: $rc"
  done
  echo "## after B4: clone git status --porcelain lines: $(gitc -C "$c" status --porcelain | wc -l); log: $(gitc -C "$c" log --format='%h %s' -3 | cut -c1-60 | tr '\n' ';')"
} 2>&1 | sed -e "s#$HOME#~#g" > "$out/rehearsal.txt"
cat "$out/rehearsal.txt"
