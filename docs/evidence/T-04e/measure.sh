#!/bin/bash
# T-04e scope 1 (plan.md section 1): regenerate the report of each run in docs/verify-runs.txt and compare it, byte for
# byte, with the committed report.md and report.json.
#
#   measure.sh today      today's host/run_report.py: HEAD's, after a check that this checkout's generator files are
#                         HEAD's
#   measure.sh COMMIT     the run_report.py of COMMIT, with the host modules it imports from the same commit
#
# Each runs in a shared clone checked out at that commit, under build/T-04e/gen/, with --out the report's own folder:
# the report names its own path (its replay command), so it can be regenerated as committed only there (run 1 wrote
# to build/ and differed in replay.command for that reason alone). The clone's copy of report.md and report.json is
# deleted first, so a generator that refuses leaves nothing to compare. The output is copied to
# build/T-04e/regen/<today|commit>/<run>/ and the clone is removed.
#
# The inputs of each report are the ones T-04c used (docs/evidence/T-04c/make_reports.sh): the run folder and the
# committed verdict folder of docs/verify-runs.txt, --subjects docs/evidence/T-04c/subjects.json, --checker-tag
# checker-v6, and the --timeline folder make_reports.sh gives the run (three of the eight). For each input it also
# says whether this checkout's copy is the commit's. Writes only under build/ (its TMPDIR too: build/T-04e/tmp, which
# must be empty at the end). Prints no absolute path.
set -u
export LC_ALL=C
for v in $(compgen -e); do case $v in GIT_*) unset "$v" ;; esac; done   # digits included (R43)
ROOT=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel) || exit 2
cd -- "$ROOT" || exit 2
WHICH=${1:?usage: measure.sh today|COMMIT}
B=build/T-04e
SUBJ=docs/evidence/T-04c/subjects.json
TAG=checker-v6
GENFILES=(host/run_report.py host/a6_check.py host/evidence.py host/ktrace.py host/replay.py host/src_stamp.py
          tests/host/sim_replay.c)
HERE=$(cd -- "$(dirname -- "$0")" && pwd -P) || exit 2          # first_diff.py lives next to this script
FD="python3 -I -B $HERE/first_diff.py"
[ -f "$HERE/first_diff.py" ] || { echo "measure: no first_diff.py next to this script"; exit 2; }
export TMPDIR="$ROOT/$B/tmp"
mkdir -p -- "$TMPDIR"
[ -z "$(ls -A -- "$TMPDIR")" ] || { echo "measure: $B/tmp is not empty"; exit 2; }

if [ "$WHICH" = today ]; then
  C=$(git rev-parse --verify -q HEAD^{commit}) || exit 2
  git diff --quiet HEAD -- "${GENFILES[@]}" "$SUBJ" || { echo "measure: this checkout's generator files are not HEAD's"; exit 2; }
  OUT=$B/regen/today
else
  C=$(git rev-parse --verify -q "$WHICH^{commit}") || { echo "measure: no commit $WHICH"; exit 2; }
  OUT=$B/regen/${C:0:7}
fi
G=$B/gen/${C:0:7}
[ ! -e "$G" ] || rm -rf -- "${G:?}"
mkdir -p -- "$G" || exit 2
git clone --quiet --shared --no-checkout -- "$ROOT" "$G/repo" || exit 2
git -C "$G/repo" -c advice.detachedHead=false checkout --quiet "$C" || exit 2
[ ! -e "$OUT" ] || rm -rf -- "${OUT:?}"
mkdir -p -- "$OUT" || exit 2

echo "T-04e scope 1 measurement: $WHICH"
echo "date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) checkout_head=$(git rev-parse HEAD) generator_commit=$C"
echo "tools: $(git --version); $(python3 --version 2>&1); $(gcc --version | head -n 1)"
echo "generator files (as run, in the clone at ${C:0:7}), sha256:"
for f in "${GENFILES[@]}" "$SUBJ"; do
  printf '  %s  %s\n' "$( (cd -- "$G/repo" && sha256sum -- "$f") | cut -c1-64)" "$f"
done
echo "checker tag $TAG = $(git rev-parse "refs/tags/$TAG^{commit}")"

# the timeline folders T-04c gave each run (make_reports.sh's list: its lines that start with docs/evidence/)
declare -A TL
nl=0
while read -r run tl; do
  nl=$((nl + 1)); TL[${run##*/}]=${tl:-}
done < <(grep '^docs/evidence/' docs/evidence/T-04c/make_reports.sh)
[ "$nl" -eq 8 ] || { echo "measure: make_reports.sh lists $nl runs, not 8"; exit 2; }

n=0; same=0; summary=()
while read -r run rows vdir rdir extra; do
  case $run in ''|'#'*) continue ;; esac
  id=${run##*/}
  [ -n "${TL[$id]+x}" ] || { echo "measure: $id is not in make_reports.sh's list"; exit 2; }
  n=$((n + 1))
  tl=${TL[$id]}
  echo
  echo "== $id (rows $rows)"
  cmd=(python3 -I -B host/run_report.py --run "$run" --verdicts "$vdir" --subjects "$SUBJ" --checker-tag "$TAG"
       --out "$rdir")
  [ -z "$tl" ] || cmd+=(--timeline "$tl")
  echo "command (in the clone at ${C:0:7}): ${cmd[*]}"
  for p in "$run" "$vdir" "$SUBJ" ${tl:+"$tl"} "$rdir"; do
    if git diff --quiet "$C" -- "$p"; then d=same; else d="DIFFERENT ($(git diff --name-only "$C" -- "$p" | wc -l) files)"; fi
    echo "  input $p: this checkout vs ${C:0:7}: $d"
  done
  rm -f -- "${G:?}/repo/${rdir:?}/report.md" "${G:?}/repo/${rdir:?}/report.json"
  s0=$SECONDS
  (cd -- "$G/repo" && timeout 900 "${cmd[@]}" </dev/null) > "$OUT/$id.gen.txt" 2>&1
  rc=$?
  echo "  exit $rc after $((SECONDS - s0)) s: $(sed "s#$ROOT#<repo>#g" "$OUT/$id.gen.txt" | tail -n 1)"
  mkdir -p -- "$OUT/$id"
  for f in report.md report.json; do
    [ ! -f "$G/repo/$rdir/$f" ] || cp -- "$G/repo/$rdir/$f" "$OUT/$id/$f"
  done
  res=()
  for f in report.md report.json; do
    echo " $f (committed $rdir/$f, regenerated ${OUT#"$B/"}/$id/$f):"
    $FD "$rdir/$f" "$OUT/$id/$f" | sed "s#$ROOT#<repo>#g"
    case ${PIPESTATUS[0]} in 0) res+=("$f SAME") ;; 1) res+=("$f DIFFERENT") ;; *) res+=("$f MISSING") ;; esac
  done
  [ "${res[*]}" != "report.md SAME report.json SAME" ] || same=$((same + 1))
  summary+=("$id: ${res[0]}, ${res[1]}")
done < docs/verify-runs.txt

rm -rf -- "${G:?}"
echo
echo "summary ($WHICH, generator commit $C): $same of $n runs SAME in both files"
for s in "${summary[@]}"; do echo "  $s"; done
left=$(ls -A -- "$TMPDIR" | wc -l)
echo "tmp files left: $left"
[ "$left" -eq 0 ] && [ "$same" -eq "$n" ]
