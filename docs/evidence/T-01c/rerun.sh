#!/bin/bash
# T-01c stop 3 (NEXT 18 step 3): re-runs in the builder's sandbox what build/t01c/ held from NEXT 17 (green on a clean
# clone, A3, A4, A6), because those outputs were made by commands that were not kept. Usage, from the repository root:
#   bash docs/evidence/T-01c/rerun.sh COMMIT
# Writes only under build/t01c/rerun/ (refused if it exists). Paths in the records are relative to the repository root;
# the home folder is written as ~. Git runs as the lock's /usr/bin/git with every GIT_* variable removed and no system
# or global configuration (the builder's sandbox injects GIT_CONFIG_* variables).
set -u
commit=${1:?usage: bash docs/evidence/T-01c/rerun.sh COMMIT}
self=$(cd "$(dirname "$0")" && pwd)/$(basename "$0")
root=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$root" || exit 2
out=build/t01c/rerun
[ ! -e "$out" ] || { echo "refusing: $out exists (an earlier re-run); move it away first"; exit 2; }
mkdir -p "$out/green" || exit 2
U=$(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/-u \1/p' | tr '\n' ' ')
gitc() { env $U GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null /usr/bin/git "$@"; }
home() { sed -e "s#$HOME#~#g"; }
full=$(gitc rev-parse --verify "$commit^{commit}") || { echo "refusing: no commit $commit"; exit 2; }
tree=$(gitc rev-parse "$full^{tree}")

clone_at() {   # a clean clone of this repository at $full, checked; prints nothing on success
  gitc clone -q --no-local . "$1" && gitc -C "$1" checkout -q --detach "$full" || return 1
  [ "$(gitc -C "$1" rev-parse HEAD)" = "$full" ] && [ -z "$(gitc -C "$1" status --porcelain)" ]
}

{
  echo "# T-01c re-run (NEXT 18 step 3) of $full (tree $tree), $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "## git: /usr/bin/git sha256 $(sha256sum /usr/bin/git | cut -d' ' -f1), $(/usr/bin/git --version); GIT_* removed: ${U:-none}"
  echo "## python3: $(python3 --version 2>&1) at $(command -v python3); host: $(uname -srm)"
  echo "## rerun.sh sha256 $(sha256sum "$self" | cut -d' ' -f1)"
} > "$out/header.txt"

# --- green: a clean clone of COMMIT, nothing copied in; the 12 test files of NEXT 17's green.txt
g=$out/green-clone
{
  cat "$out/header.txt"
  echo "# green (plan 3 step 2, R268): git clone -q --no-local . $g; git checkout -q --detach $full; nothing copied in"
  if ! clone_at "$g"; then echo "green_clone=FAILED"; else
    echo "## clone HEAD $(gitc -C "$g" rev-parse HEAD), tree $(gitc -C "$g" rev-parse HEAD^{tree}), git status --porcelain lines: $(gitc -C "$g" status --porcelain | wc -l)"
    for f in test_t01c_build_chain test_t01c_frozen_readers test_git_guard test_a5_check test_matrix_target \
             test_ktrace_decode test_l2_patch test_mutants test_sim_image test_t04c_r147 test_qemu_run \
             test_t04e_verify_reports; do
      echo "## command (in the clone): timeout 900 python3 -I -B -m unittest discover -v -s tests/host -t tests/host -p $f.py"
      ( cd "$g" && timeout 900 python3 -I -B -m unittest discover -v -s tests/host -t tests/host -p "$f.py" ) 2>&1 | home > "$out/green/$f.txt"
      rc=${PIPESTATUS[0]}
      echo "## $f exit=$rc $(grep -E '^Ran [0-9]+ tests? in' "$out/green/$f.txt" | tail -n 1) $(tail -n 1 "$out/green/$f.txt")"
    done
    echo "## after the runs: git status --porcelain lines in the clone: $(gitc -C "$g" status --porcelain | wc -l)"
  fi
} > "$out/green.txt"

# --- A3: a scratch clone of COMMIT, one tracked target source changed and staged, then make target with the SDP's
# QNX_HOST/QNX_TARGET (the refusal comes before qcc runs, so the sandbox's missing licence check does not matter)
a=$out/a3-clone
{
  cat "$out/header.txt"
  echo "# A3: git clone -q --no-local . $a; checkout $full; one line appended to target/sim/simd.c; git add target/sim/simd.c;"
  echo "# then, in the clone: env <GIT_* removed> QNX_HOST=~/qnx800/host/linux/x86_64 QNX_TARGET=~/qnx800/target/qnx make target"
  if ! clone_at "$a"; then echo "a3_clone=FAILED"; else
    echo "## clone HEAD $(gitc -C "$a" rev-parse HEAD)"
    printf '/* T-01c A3: one tracked target source changed and staged */\n' >> "$a/target/sim/simd.c"
    gitc -C "$a" add target/sim/simd.c
    echo "## git status --porcelain: $(gitc -C "$a" status --porcelain | tr '\n' ' ')"
    echo "## make: $(command -v make), $(make --version | head -n 1)"
    ( cd "$a" && env $U QNX_HOST="$HOME/qnx800/host/linux/x86_64" QNX_TARGET="$HOME/qnx800/target/qnx" make target ) \
      > "$out/a3-make.txt" 2>&1
    rc=$?
    home < "$out/a3-make.txt"
    echo "make_rc=$rc"
    n=$(find "$a/build/target/x86_64" -type f 2>/dev/null | wc -l)
    echo "## programs built: $n; stamp written: $([ -e "$a/build/target/build-stamp.txt" ] && echo yes || echo no); QCC lines in make's output: $(grep -c '^QCC ' "$out/a3-make.txt")"
    echo "## the tool checks that ran before the refusal (build/target/tools.txt in the clone):"
    home < "$a/build/target/tools.txt"
  fi
} > "$out/a3.txt"

# --- A4: the card's command in this repository, and the same in the green clone (a clean tree at COMMIT)
{
  cat "$out/header.txt"
  echo "# A4: env <GIT_* removed> python3 -I -B host/freeze_check.py . T-01c"
  echo "## in the repository: HEAD $(gitc rev-parse HEAD); git status --porcelain: $(gitc status --porcelain | tr '\n' ' ')"
  env $U python3 -I -B host/freeze_check.py . T-01c; echo "exit=$?"
  echo "## in the green clone ($g): HEAD $(gitc -C "$g" rev-parse HEAD); git status --porcelain lines: $(gitc -C "$g" status --porcelain | wc -l)"
  ( cd "$g" && env $U python3 -I -B host/freeze_check.py . T-01c ); echo "exit=$?"
} 2>&1 | home > "$out/a4.txt"

# --- A6: each builder commit of this card (subject starting "T-01c"), git show --name-only, checked for CHECKER_PATHS
# (taken from host/freeze_check.py) and tests/baseline/; two controls that must count at least one file each
{
  cat "$out/header.txt"
  echo "# A6: git show --name-only --format= <commit>, each path checked against host/freeze_check.py's CHECKER_PATHS and tests/baseline/"
  ctl_checker=$(gitc log -1 --format=%h -- checker/)
  ctl_baseline=$(gitc log -1 --format=%h -- tests/baseline/)
  card=$(gitc log --format='%h %s' "$full" | awk '$2 ~ /^T-01c/ {print $1}' | tac)
  env $U GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null python3 -I -B -c '
import os, subprocess, sys
sys.path.insert(0, "host")
import freeze_check
paths = tuple(freeze_check.CHECKER_PATHS)
print("## CHECKER_PATHS (host/freeze_check.py): " + " ".join(paths) + "; plus tests/baseline/")
def hits(names):
    return [n for n in names if n.startswith("tests/baseline/") or any(n == p or n.startswith(p + "/") for p in paths)]
for kind, commits in (("builder", sys.argv[1].split()), ("control", sys.argv[2:])):
    for c in commits:
        names = subprocess.run(["/usr/bin/git", "show", "--name-only", "--format=", c], capture_output=True,
                               text=True, check=True).stdout.split()
        subject = subprocess.run(["/usr/bin/git", "log", "-1", "--format=%s", c], capture_output=True, text=True,
                                 check=True).stdout.strip()
        h = hits(names)
        print("## %s %s (%s...): %d files, CHECKER_PATHS or tests/baseline files: %d %s" % (
            kind, c, subject[:40], len(names), len(h), " ".join(h[:3])))
' "$card" "$ctl_checker" "$ctl_baseline"
  echo "exit=$?"
} 2>&1 | home > "$out/a6.txt"
echo "rerun: wrote $out/green.txt $out/a3.txt $out/a4.txt $out/a6.txt"
