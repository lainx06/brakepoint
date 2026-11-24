#!/bin/bash
# T-01c A2 and A2b (card A2; plan 4; R268 Q5, Q8): the owner's real build with the SDP loaded, in the Ubuntu terminal
# app (VS Code's terminal sets GIT_* variables, R43). Usage, from the repository root:
#   . ~/qnx800/qnxsdp-env.sh
#   bash docs/evidence/T-01c/a2.sh
# Refuses unless QNX_HOST and QNX_TARGET are set, no GIT_* variable is set, the tree is clean and build/t01c/a2/ does
# not exist. Then, with every output under build/t01c/a2/ (the builder copies it into docs/evidence/T-01c/a2/):
#  1. the programs of the build now in build/target/ (if any) are copied to before-bin/, with their SHA-256;
#  2. make target, with the make on PATH (as the owner runs it); the stamp is copied;
#  3. the SDP's ntox86_64-readelf -h -l on every program built: a cross-check of the stamp's elf_check lines, not a
#     condition;
#  4. evidence beside A2 (R268 Q5), not a condition: each program's SHA-256 against T-04d's committed sim manifest; for
#     a program that differs, its .text, .rodata and .data sections against before-bin's copy when that copy has
#     T-04d's hash (a2_sections.sh; CLAUDE.md, T-01 M4);
#  5. A2b (R268 Q8): make image PROFILE=sim, only if make target exited 0 (no QEMU); the manifest is copied when it
#     exits 0;
#  6. a2_check.py: one line per A2 condition and a2=PASS or a2=FAIL. The exit status is a2_check.py's (0 for PASS).
# It runs no QEMU, uses no network and writes no tracked file; make target and make image replace build/target/ and
# build/image/ as they always do. The home folder is written as ~ in every record it writes except the two copies
# (build-stamp.txt, deploy-manifest.txt), which are byte copies; a2.txt counts their lines holding the home folder.
set -u
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
cd "$root" || exit 2
out=build/t01c/a2
refuse() { echo "a2: refusing: $*"; exit 2; }
[ -n "${QNX_HOST:-}" ] && [ -n "${QNX_TARGET:-}" ] || refuse "QNX_HOST/QNX_TARGET are not set; first: . ~/qnx800/qnxsdp-env.sh"
names=$(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/\1/p' | tr '\n' ' ')
[ -z "$names" ] || refuse "GIT_* variables are set ($names); run in the Ubuntu terminal app, not VS Code's terminal (R43)"
[ ! -e "$out" ] || refuse "$out exists (an earlier run's output); move it away first"
gitc() { GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null /usr/bin/git "$@"; }
[ -z "$(gitc status --porcelain)" ] || refuse "the tree is not clean (git status --porcelain prints lines)"
manifest_t04d=docs/evidence/T-04d/runs/sim-20261119T174932Z/deploy-manifest.txt
[ -s "$manifest_t04d" ] || refuse "missing $manifest_t04d"
readelf=$QNX_HOST/usr/bin/ntox86_64-readelf
objcopy=$QNX_HOST/usr/bin/ntox86_64-objcopy
[ -x "$readelf" ] && [ -x "$objcopy" ] || refuse "no ntox86_64-readelf or ntox86_64-objcopy in \$QNX_HOST/usr/bin"
home() { sed -e "s#$HOME#~#g"; }
mkdir -p "$out/before-bin" || exit 2
sdp=${QNX_HOST%/host/linux/x86_64}
{
  echo "# T-01c A2 (plan 4), $(date -u +%Y-%m-%dT%H:%M:%SZ): HEAD $(gitc rev-parse HEAD), git status --porcelain lines 0"
  echo "## scripts (sha256): $(cd "$here" && sha256sum a2.sh a2_check.py a2_sections.sh | awk '{printf "%s %s  ", $2, $1}')"
  echo "## host: $(uname -srm); make on PATH: $(command -v make), $(make --version | head -n 1); python3: $(command -v python3), $(python3 --version 2>&1)"
  echo "## QNX_HOST=$QNX_HOST QNX_TARGET=$QNX_TARGET"
  echo "## SDP base package: $(ls -d "$sdp"/.packages/metadata/com.qnx.qnx800/*/ 2>/dev/null | head -n 1 | xargs -r basename)"
  echo "## SDP gcc package: $(grep -ho 'buildversion: [^"]*' "$sdp"/.packages/metadata/com.qnx.qnx800.host.linux.x86_64.gcc/*/ResourceDescriptor.afd 2>/dev/null | head -n 1)"
  echo "## compiler: $("$QNX_HOST/usr/bin/x86_64-pc-nto-qnx8.0.0-gcc" --version 2>&1 | head -n 1)"
} | home > "$out/a2.txt"

# 1. the build now in build/target/
if [ -s build/target/build-stamp.txt ] && ls build/target/x86_64/* > /dev/null 2>&1; then
  cp -p build/target/x86_64/* "$out/before-bin/"
  echo "## before: the build in build/target/ (its stamp's git_commit=$(sed -n 's/^git_commit=//p' build/target/build-stamp.txt)): $(ls "$out/before-bin" | wc -l) programs copied to before-bin/" >> "$out/a2.txt"
else
  echo "## before: no earlier build in build/target/" >> "$out/a2.txt"
fi
( cd "$out/before-bin" && sha256sum -- * 2>/dev/null ) > "$out/before-bin.sha256"

# 2. make target
make target 2>&1 | home > "$out/make-target.txt"
rc_target=${PIPESTATUS[0]}
echo "## make target: exit $rc_target (make-target.txt)" >> "$out/a2.txt"
[ -s build/target/build-stamp.txt ] && cp -p build/target/build-stamp.txt "$out/build-stamp.txt"

# 3. readelf on every program built
n=0
for p in build/target/x86_64/*; do
  [ -f "$p" ] || continue
  n=$((n + 1))
  echo "### $(basename "$p")"
  "$readelf" -h -l "$p"
  echo "readelf_exit=$?"
done > "$out/readelf.txt" 2>&1
echo "## readelf -h -l: $n programs; exit 0: $(grep -c '^readelf_exit=0$' "$out/readelf.txt"); machine X86-64: $(grep -cE 'Machine: +Advanced Micro Devices X86-64' "$out/readelf.txt"); interpreter /usr/lib/ldqnx-64.so.2: $(grep -c 'Requesting program interpreter: /usr/lib/ldqnx-64.so.2' "$out/readelf.txt") (readelf.txt)" >> "$out/a2.txt"

# 4. against T-04d's committed sim manifest (evidence beside A2)
awk '$2 ~ /^stage\/bin\// {n = $2; sub("^stage/bin/", "", n); print n, $1}' "$manifest_t04d" | LC_ALL=C sort > "$out/t04d-bin.txt"
( cd build/target/x86_64 2>/dev/null && sha256sum -- * 2>/dev/null ) | awk '{print $2, $1}' | LC_ALL=C sort > "$out/new-bin.txt"
LC_ALL=C join -a 1 -a 2 -e none -o 0,1.2,2.2 "$out/t04d-bin.txt" "$out/new-bin.txt" > "$out/vs-t04d.txt"
eq=0 df=0 mi=0 ex=0
while read -r name old new; do
  if [ "$old" = "$new" ]; then
    eq=$((eq + 1)); echo "$name EQUAL"
  elif [ "$new" = none ]; then
    mi=$((mi + 1)); echo "$name MISSING (in T-04d's manifest, not built)"
  elif [ "$old" = none ]; then
    ex=$((ex + 1)); echo "$name EXTRA (built, not in T-04d's manifest)"
  else
    df=$((df + 1))
    b=$out/before-bin/$name
    if [ -f "$b" ] && [ "$(sha256sum "$b" | cut -d' ' -f1)" = "$old" ]; then
      echo "$name DIFFERS; sections against before-bin's copy (T-04d's hash):$(bash "$here/a2_sections.sh" "$objcopy" "$b" "build/target/x86_64/$name" "$out")"
    else
      echo "$name DIFFERS; no copy with T-04d's hash to compare sections with"
    fi
  fi
done < "$out/vs-t04d.txt" > "$out/vs-t04d-result.txt"
echo "a2_vs_t04d equal=$eq differ=$df missing=$mi extra=$ex (evidence beside A2, R268 Q5; vs-t04d-result.txt)" >> "$out/a2.txt"

# 5. A2b: make image PROFILE=sim
if [ "$rc_target" = 0 ]; then
  make image PROFILE=sim 2>&1 | home > "$out/make-image.txt"
  rc_image=${PIPESTATUS[0]}
  if [ "$rc_image" = 0 ] && [ -s build/deploy-manifest.txt ]; then cp -p build/deploy-manifest.txt "$out/deploy-manifest.txt"; fi
else
  rc_image=not-run
fi
echo "## make image PROFILE=sim: exit $rc_image (make-image.txt)" >> "$out/a2.txt"
homelines() { if [ -e "$1" ]; then grep -cF "$HOME" "$1" || true; else echo absent; fi; }
echo "## lines holding the home folder: build-stamp.txt $(homelines "$out/build-stamp.txt"), deploy-manifest.txt $(homelines "$out/deploy-manifest.txt")" >> "$out/a2.txt"

# 6. the conditions
/usr/bin/python3 -I -B "$here/a2_check.py" --lock locks/host-tools.lock --stamp "$out/build-stamp.txt" --bin build/target/x86_64 \
  --make-target-rc "$rc_target" --manifest "$out/deploy-manifest.txt" --make-image-rc "$rc_image" 2>&1 | home > "$out/a2-check.txt"
rc_check=${PIPESTATUS[0]}
cat "$out/a2-check.txt" >> "$out/a2.txt"
cat "$out/a2.txt"
exit "$rc_check"
