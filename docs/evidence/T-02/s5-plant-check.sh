#!/bin/bash
# T-02 R37 point 4: does a late tick change any plant result? For each run folder given, this replays the run's own
# S5 accept log (the WRITER/ACCEPT lines simd printed in its simd.S5 section) through the same core on the host
# (tests/host/sim_host.c replay: a fake clock puts every tick exactly 10 ms after the one before), and compares every
# TRACE field except wall_ns with the run's. Equal means the plant trace is what the core computes from the scenario
# and the accept log alone: the run's real tick timing (including any late tick) changed no plant field.
#
# R39 (Codex finding B-T02-03): everything compiled comes from git objects at the run's own commit (the manifest's
# git_commit), never from the working tree: the headers (git show <commit>:target/include/...), the driver
# (<commit>:tests/host/sim_host.c), the scenario (<commit>:target/tests/fixtures/s5.scn) and, for a mutant run, its
# patch (<commit>:docs/evidence/T-02/mutants/mN.patch, applied as `make target` applies it). Each extracted file's
# git blob id is checked against the commit's, and printed with its sha256.
# R42/R43 (Codex round 2, R2-02): it refuses to run (exit 2) if any GIT_* variable is set (its callers remove them),
# and every git call goes through the git() function below: git --no-replace-objects, with GIT_CONFIG_NOSYSTEM=1 and
# GIT_CONFIG_GLOBAL=/dev/null set here, so a replace ref can't stand another commit's objects in for the run commit's.
# Host only; runs inside the sandbox; writes only under build/s5-plant/.
# Usage, from the repository root: docs/evidence/T-02/s5-plant-check.sh RUN_DIR...
# Exit 0 only if every run's S5 plant trace equals its replay.
set -uo pipefail
cd "$(cd "${0%/*}" && pwd -P)/../../.." || exit 2
names=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
if [ -n "$names" ]; then
  echo "s5 plant check: refused, GIT_* variables are set (${names% }); run it with them removed (R43)"
  exit 2
fi
git() { GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null command git --no-replace-objects "$@"; }
w=build/s5-plant
rm -rf "${w:?}" && mkdir -p "$w"
bad=0
neq=0
ndiff=0
differ=
section() {   # section RUN_DIR: the simd.S5 section's lines, CR stripped
  tr -d '\r' < "$1/serial.log" | awk '/^=== CRASHLAB BEGIN simd.S5$/{s=1; next} /^=== CRASHLAB END simd.S5 /{s=0} s'
}
plant() { awk '$1 == "TRACE" { $NF = ""; print }'; }   # TRACE lines without the last field (wall_ns)
extract() {   # extract COMMIT PATH DEST: git show COMMIT:PATH > DEST, and check DEST's blob id is the commit's
  git show "$1:$2" > "$3" 2>/dev/null || return 1
  [ "$(git hash-object "$3")" = "$(git rev-parse "$1:$2")" ] || return 1
  echo "  $2 at ${1:0:7}: blob $(git rev-parse "$1:$2" | cut -c1-12) sha256 $(sha256sum < "$3" | cut -c1-16)"
}
for d in "$@"; do
  d=${d%/}
  n=$(basename "$d")
  m=$(sed -n 's/^mutant=//p' "$d/deploy-manifest.txt")
  c=$(sed -n 's/^git_commit=//p' "$d/deploy-manifest.txt")
  [ -n "$m" ] && [ -n "$c" ] || { echo "FAIL  $n: no mutant= or git_commit= in its manifest"; bad=1; continue; }
  b="$w/$n"
  mkdir -p "$b/target/include"
  files=$(
    ok=1
    for h in $(git ls-tree --name-only "$c" target/include/); do extract "$c" "$h" "$b/$h" || ok=0; done
    extract "$c" tests/host/sim_host.c "$b/sim_host.c" || ok=0
    extract "$c" target/tests/fixtures/s5.scn "$b/s5.scn" || ok=0
    if [ "$m" != none ]; then extract "$c" "docs/evidence/T-02/mutants/$m.patch" "$b/$m.patch" || ok=0; fi
    [ "$ok" = 1 ]
  ) || { echo "FAIL  $n: cannot extract its files from commit ${c:0:7}"; echo "$files"; bad=1; continue; }
  core="${c:0:7}:target/include"
  if [ "$m" != none ]; then
    if grep -q '^+++ b/target/include/' "$b/$m.patch"; then
      patch -p1 --batch --forward -s -d "$b" < "$b/$m.patch" || { echo "FAIL  $n: $m.patch does not apply"; bad=1; continue; }
      core="$core + $m"
    else
      core="$core (unpatched: $m changes $(sed -n 's/^+++ b\///p' "$b/$m.patch") only)"
    fi
  fi
  gcc -std=c11 -O2 -Wall -Wextra -Werror -I "$b/target/include" -o "$b/sim_host" "$b/sim_host.c" \
    || { echo "FAIL  $n: sim_host does not build"; bad=1; continue; }
  section "$d" > "$b/run.txt"
  grep -E '^(WRITER|ACCEPT) ' "$b/run.txt" > "$b/s5.accept"
  rs=$(sed -n 's/^SCENARIO sha256=\([0-9a-f]*\) .*/\1/p' "$b/run.txt")
  [ "$rs" = "$(sha256sum < "$b/s5.scn" | cut -d' ' -f1)" ] || { echo "FAIL  $n: its SCENARIO hash is not s5.scn's"; bad=1; continue; }
  "$b/sim_host" replay "$b/s5.scn" "$b/s5.accept" S5 > "$b/replay.txt"
  rc=$?
  plant < "$b/run.txt" > "$b/run.plant"
  plant < "$b/replay.txt" > "$b/replay.plant"
  nr=$(wc -l < "$b/run.plant"); np=$(wc -l < "$b/replay.plant")
  gap=$(awk '$1 == "TRACE" { if (seen && $NF - p > g) { g = $NF - p; k = $2 } p = $NF; seen = 1 }
             END { printf "%.3f ms at tick %d", g / 1e6, k }' "$b/run.txt")
  # the same, over the ticks where the robot moved (v at tick k-1 or k nonzero)
  mgap=$(awk '$1 == "TRACE" { if (seen && (pv != 0 || $4 != 0) && $NF - p > g) { g = $NF - p; k = $2 }
                              p = $NF; pv = $4; seen = 1 }
              END { printf "%.3f ms at tick %d", g / 1e6, k }' "$b/run.txt")
  ea=$(wc -l < "$b/s5.accept"); eb=$(grep -cE '^(WRITER|ACCEPT) ' "$b/replay.txt")
  if [ "$rc" = 0 ] && [ "$nr" -gt 0 ] && [ "$nr" = "$np" ] && cmp -s "$b/run.plant" "$b/replay.plant" \
     && diff -q "$b/s5.accept" <(grep -E '^(WRITER|ACCEPT) ' "$b/replay.txt") > /dev/null; then
    r=EQUAL; neq=$((neq + 1))
  else
    r=DIFFER; bad=1; ndiff=$((ndiff + 1)); differ="$differ $n"
  fi
  echo "$r  $n: mutant=$m core=$core; replay rc=$rc; TRACE lines run=$nr replay=$np; accept log lines run=$ea replay=$eb;" \
       "plant sha256 run=$(sha256sum < "$b/run.plant" | cut -c1-16) replay=$(sha256sum < "$b/replay.plant" | cut -c1-16);" \
       "longest tick gap in the run: $gap; longest while moving: $mgap"
  echo "$files"
done
echo "s5 plant check: runs=$# equal=$neq differ=$ndiff${differ:+ (differ:$differ)}"
exit "$bad"
