#!/bin/bash
# t12c-f.sh: throwaway, not product code (T-12c scope item 2: "each the owner's one command outside run-block (R408's
# form)"). The owner's one command for one fresh run: the build, then the boot and the decode, with the console kept
# under build/t12c/ (R408 item 1). In the Ubuntu terminal app (not VS Code's: R43), from the repository root, the SDP
# loaded (`. ~/qnx800/qnxsdp-env.sh`) and MAKEFLAGS unset (`unset MAKEFLAGS`), Docker Desktop quit, the builder
# stopped, no review round and nothing else running (R318), the repository clean, the lab run first:
#   bash docs/evidence/T-12c/t12c-f.sh f1
#   bash docs/evidence/T-12c/t12c-f.sh f2        (only after f1 printed `t12c-f: f1 exit=0`; this script checks it)
# It runs, in order:
#   python3 -I -B docs/evidence/T-12c/clock_check.py 40      (CLOCK=PASS is needed, else no build and no boot: see
#                                                            that script's header and step1/clock.md)
#   bash docs/evidence/T-12c/build-t12c-f.sh <mode> <the swap commit>
#   timeout 3000 bash docs/evidence/T-12c/t12c-f-run.sh <mode>           (only if the build exited 0)
#   python3 -I -B docs/evidence/T-12c/clock_check.py 40      (again after the run; if it fails the exit is 1 and
#                                                            the console says the run was made on an unsteady clock)
# where the swap commit is the last commit that changes checker/ (`git log -1 --format=%H HEAD -- checker`; the build
# script checks the rest of the commit rule). Both scripts' output goes to the terminal and to
# build/t12c/<mode>-console.txt (refused if it exists: one console per attempt; rename it and ~/t12c-scratch/run-<mode>
# to repeat). The last line is `t12c-f: <mode> exit=<n>`: 0 only when the build ended build_t12c_<mode>=OK, QEMU's
# runner exited 0, the run is status=COMPLETE and every traced row of the lock decoded the same twice.
# No commit is made between f1's build and the end of f2 (R408 item 1). It builds nothing itself, deletes nothing and
# never changes the repository's tracked files.
set -u
die() { echo "t12c-f: STOPPED: $*"; exit 1; }
[ $# = 1 ] || die "usage: bash docs/evidence/T-12c/t12c-f.sh f1|f2"
MODE=$1
case $MODE in f1|f2) ;; *) die "usage: bash docs/evidence/T-12c/t12c-f.sh f1|f2" ;; esac
E=docs/evidence/T-12c
[ -f "$E/t12c-f.sh" ] && [ -f "$E/build-t12c-f.sh" ] && [ -f "$E/t12c-f-run.sh" ] && [ -f "$E/clock_check.py" ] \
  && [ -f Makefile ] \
  || die "run me from the repository root"
CON=build/t12c/$MODE-console.txt
[ ! -e "$CON" ] || die "$CON exists already (one console per attempt: rename it to repeat)"
if [ "$MODE" = f2 ]; then
  [ -f build/t12c/f1-console.txt ] && [ "$(tail -n 1 build/t12c/f1-console.txt)" = "t12c-f: f1 exit=0" ] \
    || die "f2 runs only after f1 printed 't12c-f: f1 exit=0' (build/t12c/f1-console.txt's last line)"
fi
swap=$(/usr/bin/git log -1 --format=%H HEAD -- checker) || die "git log failed"
[[ $swap =~ ^[0-9a-f]{40}$ ]] || die "no commit changes checker/"
mkdir -p -- build/t12c || die "cannot make build/t12c"
(
  echo "t12c-f: $MODE: started $(date -u +%Y-%m-%dT%H:%M:%SZ); the swap commit $swap; script sha256 $(sha256sum "$E/t12c-f.sh" | cut -d' ' -f1)"
  echo "t12c-f: $MODE: the clock check before the build (40 s; CLOCK=PASS is needed)"
  if python3 -I -B "$E/clock_check.py" 40 < /dev/null; then
    bash "$E/build-t12c-f.sh" "$MODE" "$swap" < /dev/null && timeout 3000 bash "$E/t12c-f-run.sh" "$MODE" < /dev/null
    rc=$?
    echo "t12c-f: $MODE: the clock check after the run (40 s)"
    if ! python3 -I -B "$E/clock_check.py" 40 < /dev/null; then
      echo "t12c-f: $MODE: STOPPED: the clock check after the run did not pass: the run was made on a clock that was not steady at its end"
      [ "$rc" != 0 ] || rc=1
    fi
  else
    echo "t12c-f: $MODE: STOPPED: the clock check did not pass: no build, no boot (restart WSL, check again; step1/clock.md)"
    rc=1
  fi
  echo "t12c-f: $MODE: ended $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "t12c-f: $MODE exit=$rc"
  exit "$rc"
) 2>&1 | tee -- "$CON"
exit "${PIPESTATUS[0]}"
