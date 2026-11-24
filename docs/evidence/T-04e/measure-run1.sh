#!/bin/bash
# T-04e scope 1 (plan.md section 1): regenerate the report of each run in docs/verify-runs.txt and compare it, byte for
# byte, with the committed report.md and report.json.
#
#   measure.sh today      today's host/run_report.py, in this checkout; output under build/T-04e/regen/today/<run>/
#   measure.sh COMMIT     the run_report.py of COMMIT (and the host modules it imports, from the same commit), run in
#                         a shared clone checked out at COMMIT under build/T-04e/gen/; output copied to
#                         build/T-04e/regen/<COMMIT>/<run>/; the clone is removed afterwards
#
# The inputs of each report are the ones T-04c used (docs/evidence/T-04c/make_reports.sh): the run folder and the
# committed verdict folder of docs/verify-runs.txt, --subjects docs/evidence/T-04c/subjects.json, --checker-tag
# checker-v6, and the --timeline folder make_reports.sh gives the run (three of the eight). Writes only under build/
# (its TMPDIR too: build/T-04e/tmp, which must be empty at the end). Prints no absolute path.
set -u
export LC_ALL=C
for v in $(compgen -e); do case $v in GIT_*) unset "$v" ;; esac; done   # digits included (R43)
ROOT=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel) || exit 2
cd -- "$ROOT" || exit 2
WHICH=${1:?usage: measure.sh today|COMMIT}
B=build/T-04e
SUBJ=docs/evidence/T-04c/subjects.json
TAG=checker-v6
FD="python3 -I -B $ROOT/$B/first_diff.py"
[ -f "$B/first_diff.py" ] || { echo "measure: no $B/first_diff.py"; exit 2; }
export TMPDIR="$ROOT/$B/tmp"
mkdir -p -- "$TMPDIR"
[ -z "$(ls -A -- "$TMPDIR")" ] || { echo "measure: $B/tmp is not empty"; exit 2; }

if [ "$WHICH" = today ]; then
  C=$(git rev-parse --verify -q HEAD^{commit}) || exit 2
  GEN=.                                   # the generator runs in this checkout
  OUT=$B/regen/today
else
  C=$(git rev-parse --verify -q "$WHICH^{commit}") || { echo "measure: no commit $WHICH"; exit 2; }
  G=$B/gen/${C:0:7}
  OUT=$B/regen/${C:0:7}
  [ ! -e "$G" ] || rm -rf -- "${G:?}"
  mkdir -p -- "$G" || exit 2
  git clone --quiet --shared --no-checkout -- "$ROOT" "$G/repo" || exit 2
  git -C "$G/repo" -c advice.detachedHead=false checkout --quiet "$C" || exit 2
  GEN=$G/repo
fi
[ ! -e "$OUT" ] || rm -rf -- "${OUT:?}"
mkdir -p -- "$OUT" || exit 2

echo "T-04e scope 1 measurement: $WHICH"
echo "date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) checkout_head=$(git rev-parse HEAD) generator_commit=$C"
echo "tools: $(git --version); $(python3 --version 2>&1); $(gcc --version | head -n 1)"
echo "generator files (as run), sha256:"
for f in host/run_report.py host/a6_check.py host/evidence.py host/ktrace.py host/replay.py host/src_stamp.py \
    tests/host/sim_replay.c "$SUBJ"; do
  printf '  %s  %s\n' "$( (cd -- "$GEN" && sha256sum -- "$f") | cut -c1-64)" "$f"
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
       --out "build/T-04e-regen/$id")
  [ -z "$tl" ] || cmd+=(--timeline "$tl")
  echo "command (in ${GEN#"$B/"}): ${cmd[*]}"
  if [ "$GEN" != . ]; then
    for p in "$run" "$vdir" "$SUBJ" ${tl:+"$tl"} "$rdir"; do
      if git diff --quiet "$C" -- "$p"; then d=same; else d="DIFFERENT ($(git diff --name-only "$C" -- "$p" | wc -l) files)"; fi
      echo "  $p: this checkout vs $C: $d"
    done
  fi
  (cd -- "$GEN" && timeout 900 "${cmd[@]}" </dev/null) > "$OUT/$id.gen.txt" 2>&1
  rc=$?
  echo "  exit $rc: $(sed "s#$ROOT#<repo>#g" "$OUT/$id.gen.txt" | tail -n 1)"
  mkdir -p -- "$OUT/$id"
  for f in report.md report.json; do
    [ ! -f "$GEN/build/T-04e-regen/$id/$f" ] || cp -- "$GEN/build/T-04e-regen/$id/$f" "$OUT/$id/$f"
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

[ "$GEN" = . ] || rm -rf -- "${G:?}"
rm -rf -- "${ROOT:?}/build/T-04e-regen"     # today's generator writes into this checkout's build/
echo
echo "summary ($WHICH, generator commit $C): $same of $n runs SAME in both files"
for s in "${summary[@]}"; do echo "  $s"; done
left=$(ls -A -- "$TMPDIR" | wc -l)
echo "tmp files left: $left"
[ "$left" -eq 0 ] && [ "$same" -eq "$n" ]
