#!/bin/bash
# t12c-f-run.sh: throwaway, not product code (T-12c scope item 2; R414 item 4; R408's form). T-12b's
# docs/evidence/T-12b/t12b-l-run.sh (block L's run, d3112590) with T-12c's names and the commit rule of
# docs/evidence/T-12c/build-t12c-f.sh; every other check and step is that script's. `bash
# docs/evidence/T-12c/t12c-f-run.sh f1|f2` boots the image build-t12c-f.sh built in ~/t12c-scratch/run-<mode>/clone
# once, through the lab's own host/qemu-run.sh, unchanged, run in that clone with the arguments the Makefile's
# targets give it (R407 item 1; Makefile `lab` and `matrix`, through QEMU_RUNNER, RUNS_DIR and ACCEL):
#   f1  CRASHLAB_MAKE_CMD="make lab" host/qemu-run.sh --mode headless --accel tcg --runs-dir docs/evidence/T-12c/runs
#       --suite lab --timeout 1200
#   f2  CRASHLAB_MAKE_CMD="make matrix CTRL=target/controllers/reference.c NAME=reference" host/qemu-run.sh --mode
#       headless --accel tcg --runs-dir docs/evidence/T-12c/runs --suite matrix-reference --timeout 1200
# so the run folder is a real lab- or matrix- run of the clone's docs/evidence/T-12c/runs/, and the raw serial log stays
# in the clone's build/run/<run id>/ (host/qemu-run.sh's own layout). qemu-run.sh is run under env -i with HOME, PATH,
# the SDP's four variables, LC_ALL=C and CRASHLAB_MAKE_CMD (it records the SDP's versions from QNX_HOST), by
# /bin/bash --norc -p, as the Makefile's SHELL and .SHELLFLAGS run a recipe; nothing is built (R370). It runs outside
# tools/loop/run-block.sh, as R408 item 1 rules for these runs (the guard refuses host/qemu-run.sh in a block).
# Then the traced rows are decoded by the commands of the Makefile's ktrace-decode recipe (R407 item 2: "by the same
# step and commands the lab uses for its committed traced runs"), which docs/evidence/T-12c/t12c-f-decode.sh holds
# (run from this repository by its path under env -i with the SDP's variables, ID and run), in the clone on the run
# folder as the recipe's RUN= form names it (run=docs/evidence/T-12c/runs/<id>, out=build/ktrace/<id>): ktrace.txt
# says overall=OK, result.txt status=COMPLETE, the SDP's traceprinter passes host/build_tools.py sdp-tool, each row
# with match=yes is checked against ktrace.txt's dump size and SHA-256, decoded twice by `timeout 300 traceprinter -f
# <kev> -o <txt>`, the two texts compared, and decode.txt written as the recipe writes it (the home folder as ~ by
# build_tools tilde-file). The rows decoded must be the lock's (locks/ktrace C6 C7; locks/ktrace-matrix M5). The
# recipe's RUN= form takes a lab run id only (run_re); the matrix run is decoded by the same commands on its folder
# (its RUN_DIR= form needs a committed run, whose one added check, git ls-files of each .kev, is left out here: the
# run is not committed yet).
# The commit: the build record's commit= line names the swap commit; it must still be the last commit that changes
# checker/, HEAD or an ancestor of HEAD, with no difference to HEAD outside docs/evidence/T-12c/; the clone must be
# at it. The clone's host/qemu-run.sh, serial_dump.py, vmdk_extents.py and build_tools.py (the files its shells and
# Python run) and the locks are checked to be HEAD's blobs before the boot.
# Record ~/t12c-scratch/run-<mode>/records/run-<mode>.txt: the build record's hash, the built commit and HEAD,
# qemu-run.sh's hash (HEAD's blob, checked), its exit status and output file, the run id, result.txt's lines, the
# decode's lines.
# Exit 0 only when qemu-run.sh exited 0, result.txt says status=COMPLETE and every lock row decoded the same twice.
# Rules kept (CLAUDE.md): no stdin read (every child gets </dev/null); QEMU under timeout (qemu-run.sh's own); no
# GIT_* variable; no other QEMU running; free disk and memory checked; the home folder written as ~ (as data).
set -uo pipefail
die() { echo "t12c-f-run: STOPPED: $*"; exit 1; }
[ $# = 1 ] || die "usage: bash docs/evidence/T-12c/t12c-f-run.sh f1|f2"
MODE=$1
case $MODE in
  f1) SUITE=lab; MAKE_CMD="make lab"; LOCK=locks/ktrace; RUN_RE='^lab-[0-9]{8}T[0-9]{6}Z$' ;;
  f2) SUITE=matrix-reference; MAKE_CMD="make matrix CTRL=target/controllers/reference.c NAME=reference"
      LOCK=locks/ktrace-matrix; RUN_RE='^matrix-reference-[0-9]{8}T[0-9]{6}Z$' ;;
  *) die "usage: bash docs/evidence/T-12c/t12c-f-run.sh f1|f2" ;;
esac
S=$HOME/t12c-scratch/run-$MODE
B=$S/records/build-t12c-$MODE.txt
C=$S/clone
OUTREC=$S/records/run-$MODE.txt
QEMU=/usr/bin/qemu-system-x86_64
RUNS=docs/evidence/T-12c/runs
DECODE=$PWD/docs/evidence/T-12c/t12c-f-decode.sh
say() { echo "t12c-f-run: $MODE: $*"; }
tilde() {
  python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
s = sys.argv[1]
print(s.replace(h, "~") if h.startswith("/") else s)' "$1"
}
recline() {   # recline ROLE: "<path> <sha256> <bytes>" of the build record's "file ROLE ..." line
  sed -n "s/^file $1 \(\S*\) sha256=\([0-9a-f]\{64\}\) bytes=\([0-9]*\)$/\1 \2 \3/p" "$B"
}
out() { printf '%s\n' "$*" >> "$OUTREC"; }

# ---- checks before anything runs
[ -f docs/evidence/T-12c/t12c-f-run.sh ] && [ -f docs/evidence/T-12c/t12c-f-decode.sh ] && [ -f host/qemu-run.sh ] \
  || die "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then die "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || die "a QEMU is already running (pgrep -x qemu-system-x86); stop it first"
for v in QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE; do
  [ -n "${!v:-}" ] || die "$v is not set: load the SDP first (the decode runs the SDP's traceprinter, R407 item 2)"
done
[ -x "$QNX_HOST/usr/bin/traceprinter" ] || die "the SDP has no usr/bin/traceprinter under QNX_HOST"
[ -s "$B" ] || die "no build record ~/t12c-scratch/run-$MODE/records/build-t12c-$MODE.txt (run build-t12c-f.sh $MODE first)"
[ "$(tail -n 1 "$B")" = "build_t12c_$MODE=OK" ] || die "build_t12c_$MODE=OK is not the build record's last line"
[ "$(grep -c "^build_t12c_$MODE=" "$B")" = 1 ] || die "the build record has more than one build_t12c_$MODE= line"
head_full=$(git rev-parse HEAD)
[ "$(grep -c '^commit=' "$B")" = 1 ] || die "the build record has not exactly one commit= line"
full=$(sed -n 's/^commit=\([0-9a-f]\{40\}\)$/\1/p' "$B")
[ -n "$full" ] || die "the build record's commit= line is not a commit id"
git merge-base --is-ancestor "$full" "$head_full" || die "the built commit is not HEAD or an ancestor of HEAD"
[ "$(git log -1 --format=%H "$head_full" -- checker)" = "$full" ] \
  || die "the built commit is not the swap commit (the last commit that changes checker/)"
# R419 item 3: the paths a commit after the built commit may change (build-t12c-f.sh has the same list)
AFTER_OK=(':(exclude)docs/evidence' ':(exclude)docs/tasks' ':(exclude)docs/verify-v8' \
  ':(exclude)tests/baseline/verdicts.json' ':(exclude)tests/host/test_t12_readers.py')
git diff --quiet "$full" "$head_full" -- . "${AFTER_OK[@]}" \
  || die "HEAD differs from the built commit in $(git diff --name-only "$full" "$head_full" -- . "${AFTER_OK[@]}" | head -n 1) (after it only docs/evidence/, docs/tasks/, docs/verify-v8/, tests/baseline/verdicts.json and tests/host/test_t12_readers.py may change: R419 item 3)"
[ "$(grep -c -x "mode=$MODE profile=$([ "$MODE" = f1 ] && echo lab || echo matrix)" "$B")" = 1 ] \
  || die "the build record is not run $MODE's"
[ -d "$C/.git" ] || die "no clone at ~/t12c-scratch/run-$MODE/clone"
[ "$(git -C "$C" rev-parse HEAD)" = "$full" ] || die "the clone is not at the built commit"
[ -z "$(git -C "$C" status --porcelain)" ] || die "the clone has changes or untracked files (a run folder left from an earlier boot?)"
for f in host/qemu-run.sh host/serial_dump.py host/vmdk_extents.py host/build_tools.py "$LOCK" locks/card locks/accel; do
  [ "$(git -C "$C" hash-object -- "$f")" = "$(git rev-parse "HEAD:$f")" ] || die "the clone's $f is not HEAD's blob"
done
[ "$(cat "$C/locks/card")" = T-12c ] || die "the clone's locks/card is not T-12c"
[ "$(cat "$C/locks/accel")" = tcg ] || die "locks/accel is not tcg"
want_rows=$(cat "$C/$LOCK")
lock_sha=$(sed -n 's/^qemu-system-x86_64 sha256=\([0-9a-f]\{64\}\) .*/\1/p' locks/host-tools.lock)
[ -n "$lock_sha" ] && [ "$(sha256sum "$QEMU" | cut -d' ' -f1)" = "$lock_sha" ] || die "$QEMU differs from locks/host-tools.lock"
for role in clone_ifs.bin clone_disk-qemu.vmdk clone_disk-qemu clone_manifest; do
  set -- $(recline "$role")
  [ $# = 3 ] || die "the build record has no single file line for $role"
  [ -f "$S/$1" ] && [ "$(sha256sum "$S/$1" | cut -d' ' -f1)" = "$2" ] || die "$(tilde "$S/$1") is not the file the build record names"
done
avail_kb=$(df -Pk "$S" | awk 'NR == 2 {print $4}')
mem_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
say "free disk under ~/t12c-scratch/run-$MODE: $((avail_kb / 1024 / 1024)) GiB; memory available: $((mem_kb / 1024 / 1024)) GiB"
[ "$avail_kb" -ge $((5 * 1024 * 1024)) ] || die "less than 5 GiB free under ~/t12c-scratch/run-$MODE"
[ "$mem_kb" -ge $((3 * 1024 * 1024)) ] || die "less than 3 GiB of memory available (QEMU takes 1 GiB)"
[ ! -e "$OUTREC" ] || die "$(tilde "$OUTREC") exists already (one boot per build)"
before=""
if [ -d "$C/$RUNS" ]; then before=$(ls -1 "$C/$RUNS"); fi

# ---- the run: the lab's own runner, unchanged, with the Makefile's arguments
qargs=(--mode headless --accel tcg --runs-dir "$RUNS" --suite "$SUITE" --timeout 1200)
{
  echo "t12c-f-run: T-12c fresh run $MODE run record"
  echo "mode=$MODE suite=$SUITE"
  echo "start_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "repo_head=$head_full"
  echo "built_commit=$full (the swap commit: the last that changes checker/)"
  echo "t12c_f_run_sh_sha256=$(sha256sum docs/evidence/T-12c/t12c-f-run.sh | cut -d' ' -f1)"
  echo "build_record_sha256=$(sha256sum "$B" | cut -d' ' -f1)"
  echo "clone=~/t12c-scratch/run-$MODE/clone clone_head=$full"
  echo "qemu_run_sh_sha256=$(sha256sum "$C/host/qemu-run.sh" | cut -d' ' -f1) (HEAD's blob)"
  echo "qemu=$QEMU sha256=$lock_sha (locks/host-tools.lock)"
  echo "command=(cd ~/t12c-scratch/run-$MODE/clone && env -i HOME PATH QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE LC_ALL=C CRASHLAB_MAKE_CMD=\"$MAKE_CMD\" /bin/bash --norc -p host/qemu-run.sh ${qargs[*]})"
} > "$OUTREC"
say "running host/qemu-run.sh ${qargs[*]} in the clone (QEMU under its own timeout, 1200 s)"
( cd "$C" && env -i "HOME=$HOME" "PATH=$PATH" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET" \
    "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C \
    "CRASHLAB_MAKE_CMD=$MAKE_CMD" /bin/bash --norc -p host/qemu-run.sh "${qargs[@]}" ) \
  < /dev/null > "$S/records/qemu-run-$MODE.txt" 2>&1
qrc=$?
out "end_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
out "qemu_run_rc=$qrc"
out "qemu_run_output=~/t12c-scratch/run-$MODE/records/qemu-run-$MODE.txt sha256=$(sha256sum "$S/records/qemu-run-$MODE.txt" | cut -d' ' -f1)"
new=$(comm -13 <(printf '%s\n' "$before") <(ls -1 "$C/$RUNS"))
[ "$(printf '%s\n' "$new" | grep -c .)" = 1 ] && [[ "$new" =~ $RUN_RE ]] || {
  out "run_folder=NONE (new entries: $(printf '%s ' $new))"
  say "qemu-run.sh exit $qrc; no single new $SUITE run folder: $(printf '%s ' $new)"
  exit 1
}
ID=$new
run=$RUNS/$ID
out "run_id=$ID"
out "run_folder=~/t12c-scratch/run-$MODE/clone/$run"
[ -f "$C/$run/result.txt" ] && while IFS= read -r l; do out "result $l"; done < "$C/$run/result.txt"
say "qemu-run.sh exit $qrc; run $ID; $(grep -E '^(status|reason)=' "$C/$run/result.txt" 2> /dev/null | tr '\n' ' ')"

# ---- the decode: the Makefile's ktrace-decode recipe's commands (docs/evidence/T-12c/t12c-f-decode.sh,
# run from this repository by its path, in the clone, on this run)
( cd "$C" && env -i "HOME=$HOME" "PATH=$PATH" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET" \
    "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C \
    "ID=$ID" "run=$run" /bin/bash --norc -p "$DECODE" ) < /dev/null > "$S/records/decode-$MODE.txt" 2>&1
drc=$?
out "decode_rc=$drc"
out "decode_output=~/t12c-scratch/run-$MODE/records/decode-$MODE.txt sha256=$(sha256sum "$S/records/decode-$MODE.txt" | cut -d' ' -f1)"
got_rows=$(sed -n 's/^decoded rows: \(.*\); record: .*$/\1/p' "$S/records/decode-$MODE.txt")
out "decoded_rows=${got_rows:-none} lock_rows=$want_rows"
if [ "$drc" = 0 ] && [ "$got_rows" = "$want_rows" ]; then
  out "decode=OK"
else
  out "decode=FAILED"
fi
say "decode exit $drc; decoded rows: ${got_rows:-none} (lock: $want_rows)"
say "the run folder stays in the clone; the copies and the readout come after the run, in the builder's sandbox"
[ "$qrc" = 0 ] && grep -qx 'status=COMPLETE' "$C/$run/result.txt" && [ "$drc" = 0 ] && [ "$got_rows" = "$want_rows" ] || exit 1
exit 0
