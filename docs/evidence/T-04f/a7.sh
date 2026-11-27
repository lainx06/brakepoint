#!/bin/bash
# a7.sh: card T-04f's acceptance item A7 (R292, R293, R295): the README's "Build and run" steps 1-8, in order, on a
# fresh clone, each judged by its exit status against the README's "It ends with" column, which says exit 0 for every
# step. Steps 2-4 (the host steps) run before step 5 loads the SDP (R295).
#
#   bash a7.sh SRC OUT            the owner's run, in the Ubuntu terminal app: steps 1-8; step 5 sources
#                                 ~/qnx800/qnxsdp-env.sh (the README's `<your SDP folder>` on the lab's computer)
#   bash a7.sh --trial SRC OUT    the builder's sandbox trial: steps 1-4 and 6 only (no SDP, no QEMU there)
#
# SRC is the checkout to clone, with nothing changed or untracked in it. OUT must not exist; a7.sh writes only there
# (OUT/crashlab, the clone; OUT/a7-log/, one file per step and a7.txt), apart from the temporary folders the steps
# themselves make and remove. Each step runs in this shell, from the clone's top folder, with stdin /dev/null and a
# `timeout --foreground` backstop; QEMU is stopped by host/qemu-run.sh's own limit (`make lab`: --timeout 1200).
#
# Refusals, before anything is written (exit 2): QNX_HOST or QNX_TARGET set (step 5 sets them), a GIT_* variable set,
# SRC not a clean git checkout, OUT present or its path holding anything but letters, digits and _ . / + - (the
# README's rule), under 20 GB free where OUT will be or under 4 GiB of available memory (CLAUDE.md: stay under 20 GB of
# new scratch and of memory; the lab's QEMU is given 1 GiB, Makefile --ram=1G), the SDP's qnxsdp-env.sh missing (the
# owner's run), or a command a7.sh runs not appearing word for word, as its README row's command, at SRC's HEAD,
# with "exit 0" in that row. Before step 7 the disk and memory checks run again, and step 7 is not run if they fail.
#
# Output: one line per step, `A7 <n> exit=<rc> expected=0 PASS|FAIL` (or `A7 <n> not run (<why>)`), `A7 7 record:`
# lines naming the new lab run, its result.txt status and its TESTS line (information, not judged here), and a last
# line `A7 PASS`, `A7 FAIL` or `A7 INCONCLUSIVE` (a step not run, no step failed); the trial's last line is
# `A7 TRIAL steps 1-4,6 PASS|FAIL`. Exit 0 for PASS, 1 for FAIL or INCONCLUSIVE, 2 for a refusal.
set -u
exec < /dev/null

MIN_DISK_BYTES=20000000000          # 20 GB
MIN_MEM_KIB=$((4 * 1024 * 1024))    # 4 GiB

die() { printf 'A7 refused: %s\n' "$1"; exit 2; }
tilde() {                            # the home folder written as ~, by string comparison (data, never program text)
  local p=$1
  case $p in "$HOME" | "$HOME"/*) p="~${p#"$HOME"}" ;; esac
  printf '%s' "$p"
}

trial=0
if [ "${1:-}" = --trial ]; then trial=1; shift; fi
[ $# -eq 2 ] || die "usage: bash a7.sh [--trial] SRC OUT"
src_arg=$1
out_arg=$2

# ---- refusals ----
[ -z "${QNX_HOST+x}" ] && [ -z "${QNX_TARGET+x}" ] || die "QNX_HOST or QNX_TARGET is set: start from a new terminal (the README's step 5 sets them)"
for v in $(compgen -e); do
  case $v in GIT_*) die "a GIT_* variable is set (VS Code's terminal sets them): use the Ubuntu terminal app" ;; esac
done
src=$(cd -- "$src_arg" 2>/dev/null && pwd -P) || die "SRC is not a folder"
top=$(git -C "$src" rev-parse --show-toplevel 2>/dev/null) || die "SRC is not a git checkout"
[ "$top" = "$src" ] || die "SRC is not the top folder of its checkout"
[ -z "$(git -C "$src" status --porcelain --untracked-files=all 2>&1)" ] || die "SRC has changed or untracked files (git status --porcelain is not empty)"
src_head=$(git -C "$src" rev-parse --verify -q 'HEAD^{commit}') || die "SRC has no HEAD commit"
case $out_arg in /*) out=$out_arg ;; *) out="$PWD/$out_arg" ;; esac
[ ! -e "$out" ] && [ ! -L "$out" ] || die "OUT exists: give a folder that does not exist yet"
parent=$(dirname -- "$out")
[ -d "$parent" ] || die "OUT's parent folder does not exist"
( LC_ALL=C; case $out in *[!A-Za-z0-9_./+-]*) exit 1 ;; esac ) \
  || die "OUT's path holds a character other than letters, digits and _ . / + - (the README's checkout rule)"
sdp_env="$HOME/qnx800/qnxsdp-env.sh"
if [ $trial -eq 0 ]; then [ -f "$sdp_env" ] || die "$(tilde "$sdp_env") is not a file"; fi

room() {   # disk where OUT is (or will be) and available memory; prints the figures; returns 1 under either limit
  local where=$1 avail_kib mem_kib
  avail_kib=$(df -Pk -- "$where" | awk 'NR == 2 {print $4}')
  mem_kib=$(awk '$1 == "MemAvailable:" {print $2}' /proc/meminfo)
  printf 'A7 room: disk_free_bytes=%s (needed %s) mem_available_kib=%s (needed %s)\n' \
    "$((avail_kib * 1024))" "$MIN_DISK_BYTES" "$mem_kib" "$MIN_MEM_KIB"
  [ "$((avail_kib * 1024))" -ge "$MIN_DISK_BYTES" ] && [ "$mem_kib" -ge "$MIN_MEM_KIB" ]
}
room "$parent" || die "under 20 GB free disk or under 4 GiB available memory"

# The commands a7.sh runs, and each one's README row text (the row's command column, word for word)
readme=$(git -C "$src" show "$src_head:README.md" 2>/dev/null) || die "README.md is not in SRC's HEAD"
declare -A CELL=(
  [1]='`git clone <this repository> crashlab` then `cd crashlab`'
  [2]='`make host-test`'
  [3]='`make hero-test`'
  [4]='`./verify.sh --evidence-only`'
  [5]='`. <your SDP folder>/qnxsdp-env.sh`'
  [6]='`make check-prereqs`'
  [7]='`make lab`'
  [8]='`make a6-check`'
)
declare -A LIMIT=([1]=600 [2]=3600 [3]=900 [4]=3600 [6]=300 [7]=4800 [8]=900)
for n in 1 2 3 4 5 6 7 8; do
  row="| $n | ${CELL[$n]} |"
  hits=$(printf '%s\n' "$readme" | awk -v r="$row" 'index($0, r) == 1' | wc -l)
  [ "$hits" -eq 1 ] || die "README.md at $src_head has $hits rows starting \"$row\" (1 needed)"
  printf '%s\n' "$readme" | awk -v r="$row" 'index($0, r) == 1' | grep -q -F 'exit 0' \
    || die "README.md row $n does not say exit 0"
done

# ---- the run ----
mkdir -- "$out" "$out/a7-log" || die "could not make OUT"
log=$out/a7-log
{
  printf 'a7_mode=%s\n' "$([ $trial -eq 1 ] && echo trial || echo owner)"
  printf 'date_utc=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf 'a7_sh_sha256=%s\n' "$(sha256sum -- "$0" | cut -d' ' -f1)"
  printf 'src=%s\nsrc_head=%s\nout=%s\n' "$(tilde "$src")" "$src_head" "$(tilde "$out")"
  printf 'bash=%s\nuname=%s\n' "$BASH_VERSION" "$(uname -srm)"
  printf 'git=%s %s\n' "$(command -v git)" "$(git --version)"
  printf 'make=%s %s\n' "$(command -v make)" "$(make --version 2>/dev/null | head -1)"
} > "$log/a7.txt"
room "$parent" >> "$log/a7.txt"

failed=0
missing=0
step_line() {   # n rc
  local verdict=PASS
  [ "$2" -eq 0 ] || { verdict=FAIL; failed=1; }
  printf 'A7 %s exit=%s expected=0 %s\n' "$1" "$2" "$verdict" | tee -a "$log/a7.txt"
}
not_run() {     # n why
  printf 'A7 %s not run (%s)\n' "$1" "$2" | tee -a "$log/a7.txt"
}
run_step() {    # n command words...
  local n=$1 rc
  shift
  printf 'command: %s\n' "$*" > "$log/step$n.txt"
  timeout --foreground --kill-after=60 "${LIMIT[$n]}" "$@" >> "$log/step$n.txt" 2>&1 < /dev/null
  rc=$?
  printf 'exit=%s\n' "$rc" >> "$log/step$n.txt"
  step_line "$n" "$rc"
}

# step 1: `git clone <this repository> crashlab` then `cd crashlab`, with SRC as <this repository>
cd -- "$out" || die "could not enter OUT"
run_step 1 git clone "$src" crashlab
if ! cd -- "$out/crashlab" 2>/dev/null || [ "$(git rev-parse HEAD 2>/dev/null)" != "$src_head" ]; then
  not_run 2-8 "the clone is missing or not at SRC's HEAD"
  printf 'A7 FAIL\n' | tee -a "$log/a7.txt"
  exit 1
fi

# steps 2-4, before the SDP is loaded (R295: the host tests' scratch builds refuse the real SDP's make)
run_step 2 make host-test
run_step 3 make hero-test
run_step 4 ./verify.sh --evidence-only

# step 5: `. <your SDP folder>/qnxsdp-env.sh`, sourced into this shell (it sets the environment of steps 6-8)
if [ $trial -eq 1 ]; then
  not_run 5 trial
else
  printf 'command: . %s\n' "$(tilde "$sdp_env")" > "$log/step5.txt"
  set +u                                   # the SDP's script is not written for set -u, which would end this shell
  . "$sdp_env" >> "$log/step5.txt" 2>&1 < /dev/null
  rc=$?
  set -u
  printf 'exit=%s\n' "$rc" >> "$log/step5.txt"
  step_line 5 "$rc"
fi

run_step 6 make check-prereqs

if [ $trial -eq 1 ]; then
  not_run 7 trial
  not_run 8 trial
  verdict=PASS
  [ $failed -eq 0 ] || verdict=FAIL
  printf 'A7 TRIAL steps 1-4,6 %s\n' "$verdict" | tee -a "$log/a7.txt"
  printf 'A7 log: %s\n' "$(tilde "$log")"
  [ $failed -eq 0 ]
  exit
fi

# step 7: the disk and memory checks again, then `make lab`
df -h -- "$out" | tee -a "$log/a7.txt"
free -g | tee -a "$log/a7.txt"
room_out=$(room "$out")
room_rc=$?
printf '%s\n' "$room_out" | tee -a "$log/a7.txt"
if [ "$room_rc" -ne 0 ]; then
  not_run 7 "under 20 GB free disk or under 4 GiB available memory"
  not_run 8 "step 7 not run"
  missing=1
else
  before=$(ls -d docs/evidence/*/runs/lab-* 2>/dev/null | sort)
  run_step 7 make lab
  after=$(ls -d docs/evidence/*/runs/lab-* 2>/dev/null | sort)
  new=$(comm -13 <(printf '%s\n' "$before") <(printf '%s\n' "$after") | grep -v '^$')
  count=$(printf '%s\n' "$new" | grep -c .)
  printf 'A7 7 record: new lab run folders: %s\n' "$count" | tee -a "$log/a7.txt"
  if [ "$count" -eq 1 ]; then
    printf 'A7 7 record: run %s\n' "$new" | tee -a "$log/a7.txt"
    st=$(grep -a -m1 '^status=' "$new/result.txt" 2>/dev/null | tr -d '\r')
    tests=$(grep -a '^TESTS ' "$new/serial.log" 2>/dev/null | tr -d '\r')
    printf 'A7 7 record: result.txt %s\n' "${st:-(no status line)}" | tee -a "$log/a7.txt"
    printf 'A7 7 record: serial.log %s\n' "${tests:-(no TESTS line)}" | tee -a "$log/a7.txt"
  fi
  run_step 8 make a6-check
fi

if [ $failed -ne 0 ]; then
  printf 'A7 FAIL\n' | tee -a "$log/a7.txt"
elif [ $missing -ne 0 ]; then
  printf 'A7 INCONCLUSIVE\n' | tee -a "$log/a7.txt"
else
  printf 'A7 PASS\n' | tee -a "$log/a7.txt"
fi
printf 'A7 log: %s\n' "$(tilde "$log")"
[ $failed -eq 0 ] && [ $missing -eq 0 ]
