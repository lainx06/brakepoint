#!/bin/bash
# T-01f A5 (card A5; plan.md section 5; R288 Q9): the owner's real build with the SDP loaded, in the Ubuntu terminal
# app (VS Code's terminal sets GIT_* variables, R43). Usage, from the repository root, at the evidence commit:
#   . ~/qnx800/qnxsdp-env.sh
#   bash docs/evidence/T-01f/a5.sh <fix commit>
# T-01e's approved a5.sh with T-01f's start commit and two more steps (7, 8). Refuses unless QNX_HOST and QNX_TARGET
# are set, no GIT_* variable is set, the tree is clean, <fix commit> names a commit, and build/t01f/a5/ does not exist.
# Then, every output under build/t01f/a5/ (the builder copies it into docs/evidence/T-01f/a5/):
#  1. two clean clones of this repository: start/ at the card's start commit 214db3d, green/ at <fix commit>;
#  2. make target in start/ (the make on PATH, as the owner runs it);
#  3. in green/: make target, make image PROFILE=none, make image PROFILE=trace (no QEMU), each image's manifest kept;
#  4. the SHA-256 of every program each build made (start-bin.sha256, green-bin.sha256) and byte copies of the two
#     stamps and green's two manifests;
#  5. for each program, its .text, .rodata and .data in both builds, compared by docs/evidence/T-01c/a2_sections.sh
#     with the SDP's ntox86_64-objcopy (CLAUDE.md, T-01 M4: whole files differ between builds made in two folders);
#  6. make deploy PROFILE=none in green/ (its two sub-makes), and a byte copy of the stamp it wrote;
#  7. (Q9) in green/, `make -i target` with the make on PATH (the SDP's 4.4.1) and with /usr/bin/make (4.3): each must
#     stop while reading the Makefile (scope 1), the stamp's SHA-256 the same before and after;
#  8. (Q9) in green/, make ktrace-decode RUN_DIR=docs/evidence/T-03b/runs/lab-20261115T163055Z (a committed traced lab
#     run): the SDP's host traceprinter, checked by sdp-tool (scope 4's real-path rule included), decodes its rows;
#     decode.txt copied, and the host traceprinter's SHA-256 recorded;
#  9. a5_check.py: one line per A5 condition and a5=PASS or a5=FAIL. The exit status is a5_check.py's (0 for PASS).
# It runs no QEMU, uses no network and writes no tracked file. The home folder is written as ~ in every record it writes
# except the byte copies, by a python3 -I step that reads HOME as data (R282 Q5). It lists the environment's names with
# bash's compgen -e, never a command that prints values (R282 condition 3).
set -u
START=214db3ded221499f4e90706f5594dbb87210487d
DECODE_RUN=docs/evidence/T-03b/runs/lab-20261115T163055Z
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
cd "$root" || exit 2
out=build/t01f/a5
refuse() { echo "a5: refusing: $*"; exit 2; }
[ -n "${QNX_HOST:-}" ] && [ -n "${QNX_TARGET:-}" ] || refuse "QNX_HOST/QNX_TARGET are not set; first: . ~/qnx800/qnxsdp-env.sh"
names=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
[ -z "$names" ] || refuse "GIT_* variables are set ($names); run in the Ubuntu terminal app, not VS Code's terminal (R43)"
gitc() { GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null /usr/bin/git "$@"; }
[ $# -eq 1 ] || refuse "usage: bash docs/evidence/T-01f/a5.sh <fix commit>"
FIX=$(gitc rev-parse --verify -q "$1^{commit}") || refuse "no commit $1"
[ -z "$(gitc status --porcelain)" ] || refuse "the tree is not clean (git status --porcelain prints lines)"
[ ! -e "$out" ] || refuse "$out exists (an earlier run's output); move it away first"
objcopy=$QNX_HOST/usr/bin/ntox86_64-objcopy
[ -x "$objcopy" ] || refuse "no ntox86_64-objcopy in \$QNX_HOST/usr/bin"
sections=docs/evidence/T-01c/a2_sections.sh
[ -f "$sections" ] || refuse "missing $sections"
home() { python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
d = sys.stdin.read()
sys.stdout.write(d.replace(h, "~") if h and os.path.isabs(h) else d)'; }
mkdir -p "$out/work" || exit 2
sdp=${QNX_HOST%/host/linux/x86_64}
{
  echo "# T-01f A5 (plan section 5), $(date -u +%Y-%m-%dT%H:%M:%SZ): HEAD $(gitc rev-parse HEAD), start $START, fix $FIX"
  echo "## scripts (sha256): $(sha256sum docs/evidence/T-01f/a5.sh docs/evidence/T-01f/a5_check.py "$sections" | awk '{printf "%s %s  ", $2, $1}')"
  echo "## host: $(uname -srm); make on PATH: $(command -v make), $(make --version | head -n 1); $(bash --version | head -n 1); python3: $(command -v python3), $(python3 --version 2>&1)"
  echo "## QNX_HOST=$QNX_HOST QNX_TARGET=$QNX_TARGET MAKEFLAGS=${MAKEFLAGS:-}"
  echo "## loader variables set: $(compgen -e | grep '^LD_' | tr '\n' ' ')"
  echo "## SDP base package: $(ls -d "$sdp"/.packages/metadata/com.qnx.qnx800/*/ 2>/dev/null | head -n 1 | xargs -r basename)"
  echo "## SDP gcc package: $(grep -ho 'buildversion: [^"]*' "$sdp"/.packages/metadata/com.qnx.qnx800.host.linux.x86_64.gcc/*/ResourceDescriptor.afd 2>/dev/null | head -n 1)"
  echo "## compiler: $("$QNX_HOST/usr/bin/x86_64-pc-nto-qnx8.0.0-gcc" --version 2>&1 | head -n 1)"
  echo "## traceprinter: $(sha256sum "$QNX_TARGET/x86_64/usr/bin/traceprinter" 2>&1)"
  echo "host_traceprinter_sha256=$(sha256sum < "$QNX_HOST/usr/bin/traceprinter" 2>/dev/null | cut -c1-64)"
} | home > "$out/a5.txt"

# 1. the two clones
for c in start green; do
  rev=$START; [ "$c" = green ] && rev=$FIX
  gitc clone -q --no-hardlinks -- . "$out/$c" || refuse "git clone into $out/$c failed"
  gitc -C "$out/$c" -c advice.detachedHead=false checkout -q "$rev" || refuse "checkout of $rev in $out/$c failed"
  echo "clone_${c}_head=$(gitc -C "$out/$c" rev-parse HEAD) clone_${c}_status_lines=$(gitc -C "$out/$c" status --porcelain | wc -l)" >> "$out/a5.txt"
done

# 2-3. the builds (the make on PATH, from this shell's environment)
run() {   # run LABEL DIR ARGS...: make -C DIR ARGS, console kept, exit status recorded
  local label=$1 dir=$2; shift 2
  echo "## command: make -C $dir $*" | home >> "$out/a5.txt"
  make -C "$dir" "$@" < /dev/null > "$out/$label.raw" 2>&1
  local rc=$?
  home < "$out/$label.raw" > "$out/$label.txt"; rm -f -- "${out:?}/$label.raw"
  echo "${label//-/_}_exit=$rc" >> "$out/a5.txt"
  return $rc
}
run start-target "$out/start" target
if run green-target "$out/green" target; then
  run green-image-none "$out/green" image PROFILE=none && cp -p "$out/green/build/deploy-manifest.txt" "$out/green-manifest-none.txt"
  run green-image-trace "$out/green" image PROFILE=trace && cp -p "$out/green/build/deploy-manifest.txt" "$out/green-manifest-trace.txt"
fi

# 4. the programs, the stamps
for c in start green; do
  ( cd "$out/$c/build/target/x86_64" 2>/dev/null && sha256sum -- * ) > "$out/$c-bin.sha256" 2>/dev/null
  cp -p "$out/$c/build/target/build-stamp.txt" "$out/$c-stamp.txt" 2>/dev/null
done

# 5. the sections of each program, start against green
: > "$out/sections.txt"
for f in "$out"/green/build/target/x86_64/*; do
  [ -f "$f" ] || continue
  p=$(basename "$f")
  if [ -f "$out/start/build/target/x86_64/$p" ]; then
    echo "section $p:$(bash "$sections" "$objcopy" "$out/start/build/target/x86_64/$p" "$f" "$out/work")" >> "$out/sections.txt"
  else
    echo "section $p: MISSING in start" >> "$out/sections.txt"
  fi
done
rm -rf -- "${out:?}/work"

# 6. make deploy PROFILE=none: its sub-makes run the parent's make (T-01e B1), each through the parse-time block
run green-deploy "$out/green" deploy PROFILE=none && cp -p "$out/green/build/target/build-stamp.txt" "$out/green-deploy-stamp.txt"

# 7. (Q9) make -i target with each real make: refused while make reads the Makefile; nothing built
stamp_sha() { sha256sum < "$out/green/build/target/build-stamp.txt" 2>/dev/null | cut -c1-64; }
for m in path:"$(command -v make)" system:/usr/bin/make; do
  label=${m%%:*} prog=${m#*:}
  before=$(stamp_sha)
  echo "## command: $prog -C $out/green -i target ($("$prog" --version | head -n 1))" | home >> "$out/a5.txt"
  "$prog" -C "$out/green" -i target < /dev/null > "$out/refuse-$label.raw" 2>&1
  rc=$?
  home < "$out/refuse-$label.raw" > "$out/refuse-$label.txt"; rm -f -- "${out:?}/refuse-$label.raw"
  echo "refuse_${label}_exit=$rc refuse_${label}_stamp_before=${before:-none} refuse_${label}_stamp_after=$(stamp_sha)" >> "$out/a5.txt"
done

# 8. (Q9) make ktrace-decode on a committed traced lab run: the SDP's host traceprinter, checked by sdp-tool
run green-decode "$out/green" ktrace-decode RUN_DIR=$DECODE_RUN \
  && cp -p "$out/green/build/ktrace/${DECODE_RUN##*/}/decode.txt" "$out/green-decode.txt"

# 9. the conditions
python3 -I -B "$here/a5_check.py" "$out" | tee -a "$out/a5.txt"
exit "${PIPESTATUS[0]}"
