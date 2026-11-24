#!/bin/bash
# verify.sh: check the committed evidence again, on this computer, without QNX (T-04c R152, R153; plan.md section 3;
# T-04e R226, R263: the reports too).
#
#   ./verify.sh --evidence-only [--runs FILE]
#   ./verify.sh                  the same, when no QNX environment is set up (QNX_HOST, QNX_TARGET unset, no qcc)
#   ./verify.sh --help
#
# For each run of the run list (docs/verify-runs.txt; one line per run: run folder, rows, committed checker-v6
# verdict folder, report folder, subjects file, timeline folder or -, and the commit whose host/run_report.py made the
# report) it runs, from this checkout:
#   1. host/a6_check.py: the run's records name each other (hashes, commands, versions; rule 9's replay);
#   2. checker/check.py matrix: the verdicts again, each cell compared with the committed checker-v6 record
#      (host/verify_compare.py);
#   3. host/replay.py --report: the run's recorded commands replayed on the host; every row's plant trace SAME;
#   4. host/verify_report.py (T-04e): the committed report.json and report.md, what judges read. Every verdict the
#      report states must be the cell made in step 2, and its scope sentences the ones made again; and both files must
#      be byte for byte what the run list's commit's host/run_report.py makes from the committed records, which must be
#      this checkout's. That run_report.py runs in a `git clone --shared` of this checkout, checked out at that commit,
#      in the temporary folder below: about 390 MB there (2d1e7d0's tree) for each commit the list names.
# It prints one line per run, a second line with the report check, and a plain-English summary, and exits 0 only if
# every run passes all four; 1 if any differs; 2 for bad arguments, a bad run-list line, a missing tool, or the full
# mode (booting QEMU), which is not built yet.
# It needs bash, python3, gcc and git (a full git clone with its tags). It writes only into a folder from mktemp -d,
# removed on exit, and runs Python with -I -B, so nothing is written into the checkout.
set -u
export LC_ALL=C
TAG=checker-v6
RUNS=docs/verify-runs.txt
MODE=

usage() {
  printf '%s\n' "usage: ./verify.sh --evidence-only [--runs FILE]" \
    "  Checks every committed run in the run list again, without QNX: the evidence check (a6), the checker's" \
    "  verdicts against the committed $TAG record, the host replay of each row's plant trace, and the run's report" \
    "  (every verdict and scope sentence it states, and report.md and report.json byte for byte as the run list's" \
    "  commit's run_report.py makes them, in a clone of about 390 MB in the temporary folder)." \
    "  Without a flag and without a QNX environment, it does the same. The full mode (booting QEMU) is not built yet." \
    "  Exit 0: every run checked out; 1: something differs (the summary says what); 2: bad arguments, a bad run-list" \
    "  line or a missing tool."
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
mkdir -- "$T/bin" "$T/gen" || exit 2
printf '#!/bin/bash\nexec -a "$0" %s -B "$@"\n' "$(command -v python3)" > "$T/bin/python3" || exit 2
chmod +x -- "$T/bin/python3" || exit 2
PY="$T/bin/python3 -I -B"

bad_line() {    # T-04e: a run-list line verify.sh can't check is refused, naming why
  printf 'verify.sh: bad line in %s (%s): %s\n' "$RUNS" "$1" "$line"
  exit 2
}

n=0; bad=0; why=(); tp=0; tf=0; ti=0; tn=0
while read -r run rows vdir rdir subj tl gen extra; do
  case $run in ''|'#'*) continue ;; esac
  line="$run $rows $vdir $rdir $subj $tl $gen${extra:+ $extra}"
  if [ -z "$gen" ] || [ -n "$extra" ]; then
    bad_line "needs 7 fields: run folder, rows, verdict folder, report folder, subjects file, timeline folder or -, generator commit"
  fi
  [ -d "$run" ] || bad_line "no run folder $run"
  [ -d "$vdir" ] || bad_line "no verdict folder $vdir"
  [ -f "$rdir/report.json" ] || bad_line "no report.json in $rdir"
  [ -f "$subj" ] || bad_line "no subjects file $subj"
  [ "$tl" = - ] || [ -d "$tl" ] || bad_line "the timeline is neither - nor a folder: $tl"
  [[ $gen =~ ^[0-9a-f]{40}$ ]] || bad_line "the generator commit $gen is not 40 lowercase hex"
  git --no-replace-objects cat-file -e "$gen^{commit}" 2>/dev/null ||
    bad_line "the generator commit $gen is not a commit of this clone"
  git --no-replace-objects merge-base --is-ancestor "$gen" HEAD 2>/dev/null ||
    bad_line "the generator commit $gen is not an ancestor of HEAD"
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
  # 4 (T-04e): the report. Its two words come first, at fixed places; the rest of its line is the differences.
  rep_line=$($PY host/verify_report.py "$run" "$rows" "$out/verdicts/matrix.json" "$vdir" "$rdir" "$subj" "$tl" \
    "$gen" "$TAG" "$T/gen" 2>&1 </dev/null)
  rprt=$?
  re='^report verdicts (EQUAL|DIFFERENT)  report text (EQUAL|DIFFERENT)  '
  if [ $rprt -le 1 ] && [ "$(printf '%s\n' "$rep_line" | wc -l)" -eq 1 ] && [[ $rep_line =~ $re ]]; then
    rv=${BASH_REMATCH[1]}; rt=${BASH_REMATCH[2]}
    if [ $rv = DIFFERENT ] || [ $rt = DIFFERENT ]; then rprt=1      # either word decides, whatever the exit
    elif [ $rprt -ne 0 ]; then rv=DIFFERENT; rt=DIFFERENT; fi       # and a non-zero exit is never EQUAL
  else
    rep_line="report verdicts DIFFERENT  report text DIFFERENT  [the report check could not run (exit $rprt): $(
      printf '%s\n' "$rep_line" | tail -n 1)]"
    rv=DIFFERENT; rt=DIFFERENT; rprt=1
  fi
  printf '%s  a6 %s  %s  replay %s\n' "$id" "$a6" "$cmp_line" "$rp"
  printf '  %s\n' "$rep_line"
  if [ $a6 != PASS ] || [ $cmprc -ne 0 ] || [ $rp != SAME ] || [ $rprt -ne 0 ]; then
    bad=$((bad + 1))
    w=""
    [ $a6 = PASS ] || w="$w; its evidence check (a6) failed: $(grep -m 3 '^  - ' "$out/a6.txt" | tr '\n' ' ')"
    [ $cmprc -eq 0 ] || w="$w; its verdicts differ from the committed record"
    [ $rp = SAME ] || w="$w; its replay gave a DIFFERENT plant trace ($(grep -m 1 'DIFFERENT' "$out/replay.txt"))"
    [ $rv = EQUAL ] || w="$w; its report states verdicts or scope sentences that are not the checker's here"
    [ $rt = EQUAL ] || w="$w; its report files are not what run_report.py of ${gen:0:7} makes from the committed records"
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
  printf '%s\n' "Every run's records passed the evidence check, every verdict equals its committed record, every" \
    "report states the checker's verdicts and scope sentences, every report.md and report.json is byte for byte" \
    "what run_report.py (of the commit the run list names) makes from the committed records, and every replay gave" \
    "the SAME plant trace. The checker's verdicts, as recorded: PASS $tp, FAIL $tf, INCONCLUSIVE $ti (does not" \
    "apply $tn)."
else
  printf '%d of %d run(s) differ from the committed evidence:\n' "$bad" "$n"
  for w in "${why[@]}"; do printf -- '- %s\n' "$w"; done
fi
printf '%s\n' "These are the recorded runs, in emulation, under the assumptions in each run's report; nothing was run on" \
  "QNX here."
case $RUNS in "$ROOT"/*) shown=${RUNS#"$ROOT"/} ;; *) shown=$RUNS ;; esac
printf 'checker: %s (%s); run list %s (sha256 %s)\n' "$TAG" "$TAG_COMMIT" "$shown" "$(sha256sum < "$RUNS" | cut -c1-64)"
[ $bad -eq 0 ]
