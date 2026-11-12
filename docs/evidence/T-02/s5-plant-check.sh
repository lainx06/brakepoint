#!/bin/bash
# T-02 R37 point 4: does a late tick change any plant result? For each run folder given, this replays the run's own
# S5 accept log (the WRITER/ACCEPT lines simd printed in its simd.S5 section) through the same core on the host
# (tests/host/sim_host.c replay: a fake clock puts every tick exactly 10 ms after the one before), built against the
# run's own core (the run's mutant patch applied when it changes target/include/), and compares every TRACE field
# except wall_ns with the run's. Equal means the plant trace is what the core computes from the scenario and the accept
# log alone: the run's real tick timing (including any late tick) changed no plant field.
# Host only; runs inside the sandbox; writes only under build/s5-plant/.
# Usage, from the repository root: docs/evidence/T-02/s5-plant-check.sh RUN_DIR...
# Exit 0 only if every run's S5 plant trace equals its replay.
set -uo pipefail
cd "$(cd "${0%/*}" && pwd -P)/../../.." || exit 2
w=build/s5-plant
rm -rf "${w:?}" && mkdir -p "$w"
scn=target/tests/fixtures/s5.scn
bad=0
neq=0
ndiff=0
differ=
echo "core: target/include at $(git rev-parse --short HEAD); sim_host.c sha256 $(sha256sum tests/host/sim_host.c | cut -c1-16)"
echo "scenario: $scn sha256 $(sha256sum "$scn" | cut -d' ' -f1)"
section() {   # section RUN_DIR: the simd.S5 section's lines, CR stripped
  tr -d '\r' < "$1/serial.log" | awk '/^=== CRASHLAB BEGIN simd.S5$/{s=1; next} /^=== CRASHLAB END simd.S5 /{s=0} s'
}
plant() { awk '$1 == "TRACE" { $NF = ""; print }'; }   # TRACE lines without the last field (wall_ns)
for d in "$@"; do
  d=${d%/}
  n=$(basename "$d")
  m=$(sed -n 's/^mutant=//p' "$d/deploy-manifest.txt")
  c=$(sed -n 's/^git_commit=//p' "$d/deploy-manifest.txt")
  [ -n "$m" ] && [ -n "$c" ] || { echo "FAIL  $n: no mutant= or git_commit= in its manifest"; bad=1; continue; }
  git diff --quiet "$c" HEAD -- target/include tests/host/sim_host.c "$scn" \
    || { echo "FAIL  $n: target/include, sim_host.c or s5.scn changed since its commit ${c:0:7}"; bad=1; continue; }
  b="$w/$n"
  mkdir -p "$b/target"
  cp -a target/include "$b/target/include"
  core=unpatched
  if [ "$m" != none ]; then
    p=docs/evidence/T-02/mutants/$m.patch
    if grep -q '^+++ b/target/include/' "$p"; then
      patch -p1 --batch --forward -s -d "$b" < "$p" || { echo "FAIL  $n: $m.patch does not apply"; bad=1; continue; }
      core="$m patch applied"
    else
      core="unpatched ($m changes $(sed -n 's/^+++ b\///p' "$p") only)"
    fi
  fi
  gcc -std=c11 -O2 -Wall -Wextra -Werror -I "$b/target/include" -o "$b/sim_host" tests/host/sim_host.c \
    || { echo "FAIL  $n: sim_host does not build"; bad=1; continue; }
  section "$d" > "$b/run.txt"
  grep -E '^(WRITER|ACCEPT) ' "$b/run.txt" > "$b/s5.accept"
  rs=$(sed -n 's/^SCENARIO sha256=\([0-9a-f]*\) .*/\1/p' "$b/run.txt")
  [ "$rs" = "$(sha256sum "$scn" | cut -d' ' -f1)" ] || { echo "FAIL  $n: its SCENARIO hash is not $scn's"; bad=1; continue; }
  "$b/sim_host" replay "$scn" "$b/s5.accept" S5 > "$b/replay.txt"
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
done
echo "s5 plant check: runs=$# equal=$neq differ=$ndiff${differ:+ (differ:$differ)}"
exit "$bad"
