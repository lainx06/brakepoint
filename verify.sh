#!/bin/bash
# verify.sh: check the committed evidence again, on this computer, without QNX (T-04c R152, R153; plan.md section 3).
#
#   ./verify.sh --evidence-only [--runs FILE]
#   ./verify.sh                  the same, when no QNX environment is set up (QNX_HOST, QNX_TARGET unset, no qcc)
#   ./verify.sh --help
#
# For each run of the run list (docs/verify-runs.txt; one line per run: run folder, rows, committed checker-v6
# verdict folder, report folder) it runs, from this checkout:
#   1. host/a6_check.py: the run's records name each other (hashes, commands, versions; rule 9's replay);
#   2. checker/check.py matrix: the verdicts again, each cell compared with the committed checker-v6 record
#      (host/verify_compare.py);
#   3. host/replay.py --report: the run's recorded commands replayed on the host; every row's plant trace SAME.
# It prints one line per run and a plain-English summary, and exits 0 only if every run passes all three; 1 if any
# differs; 2 for bad arguments, a missing tool, or the full mode (booting QEMU), which is not built yet.
# It needs bash, python3, gcc and git (a git clone with its tags). It writes only into a folder from mktemp -d,
# removed on exit, and runs Python with -I -B, so nothing is written into the checkout.
set -u
export LC_ALL=C
TAG=checker-v6
RUNS=docs/verify-runs.txt
MODE=

usage() {
  printf '%s\n' "usage: ./verify.sh --evidence-only [--runs FILE]" \
    "  Checks every committed run in the run list again, without QNX: the evidence check (a6), the checker's" \
    "  verdicts against the committed $TAG record, and the host replay of each row's plant trace." \
    "  Without a flag and without a QNX environment, it does the same. The full mode (booting QEMU) is not built yet." \
    "  Exit 0: every run checked out; 1: something differs (the summary says what); 2: bad arguments or a missing tool."
}

while [ $# -gt 0 ]; do
  case $1 in
    --evidence-only) MODE=evidence ;;
    --runs)
      if [ $# -lt 2 ]; then usage; exit 2; fi
      case $2 in /*) RUNS=$2 ;; *) RUNS="$PWD/$2" ;; esac    # a given list is read from where it was named
      shift ;;
    -h|--help) usage; exit 0 ;;
    *) printf 'verify.sh: unknown argument: %s\n' "$1"; usage; exit 2 ;;
  esac
  shift
done

if [ -z "$MODE" ]; then
  if [ -n "${QNX_HOST:-}" ] || [ -n "${QNX_TARGET:-}" ] || command -v qcc >/dev/null 2>&1; then
    printf '%s\n' "verify.sh: the full mode (booting QEMU) is not built yet; run ./verify.sh --evidence-only"
    exit 2
  fi
  MODE=evidence
fi

for tool in python3 gcc git mktemp sha256sum; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    printf 'verify.sh: needs %s, which is not on PATH\n' "$tool"
    exit 2
  fi
done

ROOT=$(cd -- "$(dirname -- "$0")" && pwd -P) || exit 2
cd -- "$ROOT" || exit 2
for v in $(compgen -e); do       # every GIT_* variable, digits included (rule 9 refuses them, R43)
  case $v in GIT_*) unset "$v" ;; esac
done
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  printf '%s\n' "verify.sh: this folder is not a git clone; the checks read the run commits' files from git"
  exit 2
fi
TAG_COMMIT=$(git rev-parse --verify -q "refs/tags/$TAG^{commit}") || {
  printf 'verify.sh: the tag %s is not in this clone (git fetch --tags)\n' "$TAG"; exit 2; }
if [ ! -f "$RUNS" ]; then
  printf 'verify.sh: no run list %s\n' "$RUNS"
  exit 2
fi

T=$(mktemp -d) || exit 2
trap 'rm -rf -- "${T:?}"' EXIT
trap 'exit 130' INT TERM
export TMPDIR="$T"
# checker/check.py (checker-v6, not changed here) starts the run gate with its own interpreter and -I but without -B,
# which would write host/__pycache__ into the checkout. The interpreter here is a two-line wrapper in $T that adds -B;
# exec -a keeps its own path as sys.executable, so the checker's child gets -B as well.
mkdir -- "$T/bin" || exit 2
printf '#!/bin/bash\nexec -a "$0" %s -B "$@"\n' "$(command -v python3)" > "$T/bin/python3" || exit 2
chmod +x -- "$T/bin/python3" || exit 2
PY="$T/bin/python3 -I -B"

n=0; bad=0; why=(); tp=0; tf=0; ti=0; tn=0
while read -r run rows vdir rdir extra; do
  case $run in ''|'#'*) continue ;; esac
  if [ -z "$rdir" ] || [ -n "$extra" ] || [ ! -d "$run" ] || [ ! -d "$vdir" ] || [ ! -f "$rdir/report.json" ]; then
    printf 'verify.sh: bad line in %s: %s %s %s %s %s\n' "$RUNS" "$run" "$rows" "$vdir" "$rdir" "$extra"
    exit 2
  fi
  n=$((n + 1))
  id=${run##*/}
  out="$T/$n"
  mkdir -p -- "$out"
  $PY host/a6_check.py "${run%/*}" --only "$id" >"$out/a6.txt" 2>&1 </dev/null
  a6rc=$?
  if [ $a6rc -eq 0 ] && grep -qx "A6 PASS run=$id (acceptance)" "$out/a6.txt"; then a6=PASS; else a6=FAIL; fi
  $PY checker/check.py matrix "$run" --rows "$rows" --out "$out/verdicts" >"$out/check.txt" 2>&1 </dev/null
  ckrc=$?     # 3: a rule or row the checker could not judge (INCONCLUSIVE); the cells still decide
  if [ -f "$out/verdicts/matrix.json" ]; then
    cmp_line=$($PY host/verify_compare.py "$run" "$rows" "$out/verdicts/matrix.json" "$vdir" "$rdir/report.json" \
      "$TAG" 2>&1 </dev/null)
    cmprc=$?
  else
    cmp_line="verdicts DIFFERENT [the checker wrote no verdicts (exit $ckrc): $(tail -n 1 "$out/check.txt")]"
    cmprc=1
  fi
  $PY host/replay.py --report "$rdir/report.json" >"$out/replay.txt" 2>&1 </dev/null
  rprc=$?
  last=$(tail -n 1 "$out/replay.txt")
  if [ $rprc -eq 0 ] && [[ $last == "replay: SAME ("* ]]; then rp=SAME; else rp=DIFFERENT; fi
  printf '%s  a6 %s  %s  replay %s\n' "$id" "$a6" "$cmp_line" "$rp"
  if [ $a6 != PASS ] || [ $cmprc -ne 0 ] || [ $rp != SAME ]; then
    bad=$((bad + 1))
    w=""
    [ $a6 = PASS ] || w="$w; its evidence check (a6) failed: $(grep -m 3 '^  - ' "$out/a6.txt" | tr '\n' ' ')"
    [ $cmprc -eq 0 ] || w="$w; its verdicts differ from the committed record"
    [ $rp = SAME ] || w="$w; its replay gave a DIFFERENT plant trace ($(grep -m 1 'DIFFERENT' "$out/replay.txt"))"
    why+=("$id${w}")
  fi
  if [[ $cmp_line =~ PASS\ ([0-9]+)\ \ FAIL\ ([0-9]+)\ \ INCONCLUSIVE\ ([0-9]+)\ \ \(does\ not\ apply\ ([0-9]+)\) ]]; then
    tp=$((tp + BASH_REMATCH[1])); tf=$((tf + BASH_REMATCH[2])); ti=$((ti + BASH_REMATCH[3]))
    tn=$((tn + BASH_REMATCH[4]))
  fi
done < "$RUNS"

echo
if [ $n -eq 0 ]; then
  printf 'verify.sh, evidence-only: the run list %s names no run; nothing was checked.\n' "$RUNS"
  exit 1
fi
printf 'verify.sh, evidence-only: %d committed run(s) were checked again on this computer, without QNX.\n' "$n"
if [ $bad -eq 0 ]; then
  printf '%s\n' "Every run's records passed the evidence check, every verdict equals its committed record, and every" \
    "replay gave the SAME plant trace. The checker's verdicts, as recorded: PASS $tp, FAIL $tf, INCONCLUSIVE $ti" \
    "(does not apply $tn)."
else
  printf '%d of %d run(s) differ from the committed evidence:\n' "$bad" "$n"
  for w in "${why[@]}"; do printf -- '- %s\n' "$w"; done
fi
printf '%s\n' "These are the recorded runs, in emulation, under the assumptions in each run's report; nothing was run on" \
  "QNX here."
case $RUNS in "$ROOT"/*) shown=${RUNS#"$ROOT"/} ;; *) shown=$RUNS ;; esac
printf 'checker: %s (%s); run list %s (sha256 %s)\n' "$TAG" "$TAG_COMMIT" "$shown" "$(sha256sum < "$RUNS" | cut -c1-64)"
[ $bad -eq 0 ]
