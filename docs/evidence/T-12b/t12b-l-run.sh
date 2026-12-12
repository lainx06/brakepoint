#!/bin/bash
# t12b-l-run.sh: throwaway, not product code (T-12b step 14h; NEXT 129 item 1; R402 item 1, R407 items 1 and 2). The
# `uses` file of docs/evidence/T-12b/block-t12b-l1.sh and block-t12b-l2.sh: `bash docs/evidence/T-12b/t12b-l-run.sh
# l1|l2` boots the image docs/evidence/T-12b/build-t12b-l.sh built in ~/t12b-scratch/block-<mode>/clone once, through
# the lab's own host/qemu-run.sh, unchanged, run in that clone with the arguments the Makefile's targets give it (R407
# item 1; Makefile `lab` and `matrix`, through QEMU_RUNNER, RUNS_DIR and ACCEL):
#   l1  CRASHLAB_MAKE_CMD="make lab" host/qemu-run.sh --mode headless --accel tcg --runs-dir docs/evidence/T-12b/runs
#       --suite lab --timeout 1200
#   l2  CRASHLAB_MAKE_CMD="make matrix CTRL=target/controllers/reference.c NAME=reference" host/qemu-run.sh --mode
#       headless --accel tcg --runs-dir docs/evidence/T-12b/runs --suite matrix-reference --timeout 1200
# so the run folder is a real lab- or matrix- run of the clone's docs/evidence/T-12b/runs/, and the raw serial log stays
# in the clone's build/run/<run id>/ (host/qemu-run.sh's own layout). qemu-run.sh is run under env -i with HOME, PATH,
# the SDP's four variables, LC_ALL=C and CRASHLAB_MAKE_CMD (it records the SDP's versions from QNX_HOST), by
# /bin/bash --norc -p, as the Makefile's SHELL and .SHELLFLAGS run a recipe; nothing is built (R370).
# Then the traced rows are decoded by the commands of the Makefile's ktrace-decode recipe (Makefile:769-833; R407 item
# 2: "by the same step and commands the lab uses for its committed traced runs"), which docs/evidence/T-12b/
# t12b-l-decode.sh holds (a uses file of the blocks, run from this repository by its path under env -i with the SDP's
# variables, ID and run), in the clone on the run folder as the recipe's RUN= form names it
# (run=docs/evidence/T-12b/runs/<id>, out=build/ktrace/<id>): ktrace.txt says overall=OK,
# result.txt status=COMPLETE, the SDP's traceprinter passes host/build_tools.py sdp-tool, each row with match=yes is
# checked against ktrace.txt's dump size and SHA-256, decoded twice by `timeout 300 traceprinter -f <kev> -o <txt>`, the
# two texts compared, and decode.txt written as the recipe writes it (the home folder as ~ by build_tools tilde-file).
# The rows decoded must be the lock's (locks/ktrace C6 C7; locks/ktrace-matrix M5). The recipe's RUN= form takes a lab
# run id only (run_re); the matrix run is decoded by the same commands on its folder (its RUN_DIR= form needs a
# committed run, whose one added check, git ls-files of each .kev, is left out here: the run is not committed yet).
# The clone's host/qemu-run.sh, serial_dump.py, vmdk_extents.py and build_tools.py (the files its shells and Python run,
# each a uses file of the blocks by this repository's hash) are checked to be HEAD's blobs before the boot.
# Record ~/t12b-scratch/block-<mode>/records/run-<mode>.txt: the build record's hash, the clone's commit, qemu-run.sh's
# hash (HEAD's blob, checked), its exit status and output file, the run id, result.txt's lines, the decode's lines.
# Exit 0 only when qemu-run.sh exited 0, result.txt says status=COMPLETE and every lock row decoded the same twice.
# Rules kept (CLAUDE.md): no stdin read (every child gets </dev/null); QEMU under timeout (qemu-run.sh's own); no
# GIT_* variable; no other QEMU running; free disk and memory checked; the home folder written as ~ (as data).
set -uo pipefail
die() { echo "t12b-l-run: STOPPED: $*"; exit 1; }
[ $# = 1 ] || die "usage: bash docs/evidence/T-12b/t12b-l-run.sh l1|l2"
MODE=$1
case $MODE in
  l1) SUITE=lab; MAKE_CMD="make lab"; LOCK=locks/ktrace; RUN_RE='^lab-[0-9]{8}T[0-9]{6}Z$' ;;
  l2) SUITE=matrix-reference; MAKE_CMD="make matrix CTRL=target/controllers/reference.c NAME=reference"
      LOCK=locks/ktrace-matrix; RUN_RE='^matrix-reference-[0-9]{8}T[0-9]{6}Z$' ;;
  *) die "usage: bash docs/evidence/T-12b/t12b-l-run.sh l1|l2" ;;
esac
S=$HOME/t12b-scratch/block-$MODE
B=$S/records/build-t12b-$MODE.txt
C=$S/clone
OUTREC=$S/records/run-$MODE.txt
QEMU=/usr/bin/qemu-system-x86_64
RUNS=docs/evidence/T-12b/runs
DECODE=$PWD/docs/evidence/T-12b/t12b-l-decode.sh
say() { echo "t12b-l-run: $MODE: $*"; }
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
[ -f docs/evidence/T-12b/t12b-l-run.sh ] && [ -f docs/evidence/T-12b/t12b-l-decode.sh ] && [ -f host/qemu-run.sh ] \
  || die "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then die "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || die "a QEMU is already running (pgrep -x qemu-system-x86); stop it first"
for v in QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE; do
  [ -n "${!v:-}" ] || die "$v is not set: load the SDP first (the decode runs the SDP's traceprinter, R407 item 2)"
done
[ -x "$QNX_HOST/usr/bin/traceprinter" ] || die "the SDP has no usr/bin/traceprinter under QNX_HOST"
[ -s "$B" ] || die "no build record ~/t12b-scratch/block-$MODE/records/build-t12b-$MODE.txt (run build-t12b-l.sh $MODE first)"
[ "$(tail -n 1 "$B")" = "build_t12b_$MODE=OK" ] || die "build_t12b_$MODE=OK is not the build record's last line"
[ "$(grep -c "^build_t12b_$MODE=" "$B")" = 1 ] || die "the build record has more than one build_t12b_$MODE= line"
head_full=$(git rev-parse HEAD)
[ "$(grep -c -x "commit=$head_full" "$B")" = 1 ] || die "the build record is not of HEAD's commit"
[ "$(grep -c -x "mode=$MODE profile=$([ "$MODE" = l1 ] && echo lab || echo matrix)" "$B")" = 1 ] \
  || die "the build record is not block $MODE's"
[ -d "$C/.git" ] || die "no clone at ~/t12b-scratch/block-$MODE/clone"
[ "$(git -C "$C" rev-parse HEAD)" = "$head_full" ] || die "the clone is not at HEAD's commit"
[ -z "$(git -C "$C" status --porcelain)" ] || die "the clone has changes or untracked files (a run folder left from an earlier boot?)"
for f in host/qemu-run.sh host/serial_dump.py host/vmdk_extents.py host/build_tools.py "$LOCK" locks/card locks/accel; do
  [ "$(git -C "$C" hash-object -- "$f")" = "$(git rev-parse "HEAD:$f")" ] || die "the clone's $f is not HEAD's blob"
done
[ "$(cat "$C/locks/card")" = T-12b ] || die "the clone's locks/card is not T-12b"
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
say "free disk under ~/t12b-scratch/block-$MODE: $((avail_kb / 1024 / 1024)) GiB; memory available: $((mem_kb / 1024 / 1024)) GiB"
[ "$avail_kb" -ge $((5 * 1024 * 1024)) ] || die "less than 5 GiB free under ~/t12b-scratch/block-$MODE"
[ "$mem_kb" -ge $((3 * 1024 * 1024)) ] || die "less than 3 GiB of memory available (QEMU takes 1 GiB)"
[ ! -e "$OUTREC" ] || die "$(tilde "$OUTREC") exists already (one boot per build)"
before=$(ls -1 "$C/$RUNS")

# ---- the run: the lab's own runner, unchanged, with the Makefile's arguments
qargs=(--mode headless --accel tcg --runs-dir "$RUNS" --suite "$SUITE" --timeout 1200)
{
  echo "t12b-l-run: T-12b block $MODE run record"
  echo "mode=$MODE suite=$SUITE"
  echo "start_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "repo_head=$head_full"
  echo "t12b_l_run_sh_sha256=$(sha256sum docs/evidence/T-12b/t12b-l-run.sh | cut -d' ' -f1)"
  echo "build_record_sha256=$(sha256sum "$B" | cut -d' ' -f1)"
  echo "clone=~/t12b-scratch/block-$MODE/clone clone_head=$head_full"
  echo "qemu_run_sh_sha256=$(sha256sum "$C/host/qemu-run.sh" | cut -d' ' -f1) (HEAD's blob)"
  echo "qemu=$QEMU sha256=$lock_sha (locks/host-tools.lock)"
  echo "command=(cd ~/t12b-scratch/block-$MODE/clone && env -i HOME PATH QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE LC_ALL=C CRASHLAB_MAKE_CMD=\"$MAKE_CMD\" /bin/bash --norc -p host/qemu-run.sh ${qargs[*]})"
} > "$OUTREC"
say "running host/qemu-run.sh ${qargs[*]} in the clone (QEMU under its own timeout, 1200 s)"
( cd "$C" && env -i "HOME=$HOME" "PATH=$PATH" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET" \
    "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C \
    "CRASHLAB_MAKE_CMD=$MAKE_CMD" /bin/bash --norc -p host/qemu-run.sh "${qargs[@]}" ) \
  < /dev/null > "$S/records/qemu-run-$MODE.txt" 2>&1
qrc=$?
out "end_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
out "qemu_run_rc=$qrc"
out "qemu_run_output=~/t12b-scratch/block-$MODE/records/qemu-run-$MODE.txt sha256=$(sha256sum "$S/records/qemu-run-$MODE.txt" | cut -d' ' -f1)"
new=$(comm -13 <(printf '%s\n' "$before") <(ls -1 "$C/$RUNS"))
[ "$(printf '%s\n' "$new" | grep -c .)" = 1 ] && [[ "$new" =~ $RUN_RE ]] || {
  out "run_folder=NONE (new entries: $(printf '%s ' $new))"
  say "qemu-run.sh exit $qrc; no single new $SUITE run folder: $(printf '%s ' $new)"
  exit 1
}
ID=$new
run=$RUNS/$ID
out "run_id=$ID"
out "run_folder=~/t12b-scratch/block-$MODE/clone/$run"
[ -f "$C/$run/result.txt" ] && while IFS= read -r l; do out "result $l"; done < "$C/$run/result.txt"
say "qemu-run.sh exit $qrc; run $ID; $(grep -E '^(status|reason)=' "$C/$run/result.txt" 2> /dev/null | tr '\n' ' ')"

# ---- the decode: the Makefile's ktrace-decode recipe's commands (docs/evidence/T-12b/t12b-l-decode.sh, a uses file
# of the block, run from this repository by its path, in the clone, on this run)
( cd "$C" && env -i "HOME=$HOME" "PATH=$PATH" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET" \
    "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C \
    "ID=$ID" "run=$run" /bin/bash --norc -p "$DECODE" ) < /dev/null > "$S/records/decode-$MODE.txt" 2>&1
drc=$?
out "decode_rc=$drc"
out "decode_output=~/t12b-scratch/block-$MODE/records/decode-$MODE.txt sha256=$(sha256sum "$S/records/decode-$MODE.txt" | cut -d' ' -f1)"
got_rows=$(sed -n 's/^decoded rows: \(.*\); record: .*$/\1/p' "$S/records/decode-$MODE.txt")
out "decoded_rows=${got_rows:-none} lock_rows=$want_rows"
if [ "$drc" = 0 ] && [ "$got_rows" = "$want_rows" ]; then
  out "decode=OK"
else
  out "decode=FAILED"
fi
say "decode exit $drc; decoded rows: ${got_rows:-none} (lock: $want_rows)"
say "the run folder stays in the clone; the copies and the readout come after the block, in the builder's sandbox"
[ "$qrc" = 0 ] && grep -qx 'status=COMPLETE' "$C/$run/result.txt" && [ "$drc" = 0 ] && [ "$got_rows" = "$want_rows" ] || exit 1
exit 0
