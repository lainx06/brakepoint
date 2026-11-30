#!/bin/bash
# T-01g A5 (card A5; plan.md section 5; R316 Q5): the owner's real build with the SDP loaded, in the Ubuntu terminal
# app (VS Code's terminal sets GIT_* variables, R43). Usage, from the repository root, at the evidence commit:
#   . ~/qnx800/qnxsdp-env.sh
#   unset MAKEFLAGS
#   bash docs/evidence/T-01g/a5.sh <fix commit>
# T-01f's approved a5.sh form (docs/evidence/T-01f/a5.sh) with T-01g's start commit b6fb141 and T-01g's steps. Refuses
# unless QNX_HOST, QNX_TARGET, QNX_CONFIGURATION and QNX_CONFIGURATION_EXCLUSIVE are set, no GIT_* variable is set, no
# make variable is set (MAKEFLAGS MFLAGS GNUMAKEFLAGS MAKELEVEL MAKEFILES: qnxsdp-env.sh sets MAKEFLAGS, R301), the
# tree is clean, <fix commit> names a commit, and build/t01g/a5/ does not exist. Every make runs as
# docs/evidence/S-02/q4a/build-q4a.sh runs it (R316 Q5): the SDP's make by its full path ($QNX_HOST/usr/bin/make),
# under env -i with HOME, PATH, the four QNX_ variables, LC_ALL=C and PYTHONDONTWRITEBYTECODE=1, stdin /dev/null.
# Then, every output under build/t01g/a5/ (the builder copies it into docs/evidence/T-01g/a5/):
#  1. two clean clones of this repository: start/ at the card's start commit b6fb141, green/ at <fix commit>;
#  2. in start/: make target (its programs' SHA-256 and copies, and its stamp, kept before the next step), make
#     matrix-ctl CTRL=target/controllers/reference.c NAME=reference, make image PROFILE=matrix (each step run even
#     after a failure; its stamp kept);
#  3. in green/: make target (programs and stamp kept), make image PROFILE=none (manifest kept); then build-q4a.sh's
#     three steps: make target, make matrix-ctl (the same arguments), make image PROFILE=matrix (stamp, manifest and
#     the staged program names kept);
#  4. for each program of start's make target, its .text, .rodata and .data against green's first make target's,
#     compared by docs/evidence/T-01c/a2_sections.sh with the SDP's ntox86_64-objcopy (CLAUDE.md, T-01 M4: whole files
#     differ between builds made in two folders); the whole-file SHA-256s are listed as data;
#  5. a5_check.py: one line per A5 condition and a5=PASS or a5=FAIL. The exit status is a5_check.py's (0 for PASS).
# It runs no QEMU, uses no network and writes no tracked file. The home folder is written as ~ in every record it writes
# except the byte copies, by a python3 -I step that reads HOME as data (R282 Q5). It lists the environment's names with
# bash's compgen -e, never a command that prints values (R282 condition 3).
set -u
START=b6fb1417da943136367d3ea8aaf1f818bfcb455a
CAL=(CTRL=target/controllers/reference.c NAME=reference)
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
cd "$root" || exit 2
out=build/t01g/a5
refuse() { echo "a5: refusing: $*"; exit 2; }
for v in QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE; do
  [ -n "${!v:-}" ] || refuse "$v is not set; first: . ~/qnx800/qnxsdp-env.sh"
done
names=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
[ -z "$names" ] || refuse "GIT_* variables are set ($names); run in the Ubuntu terminal app, not VS Code's terminal (R43)"
for v in MAKEFLAGS MFLAGS GNUMAKEFLAGS MAKELEVEL MAKEFILES; do
  [ -z "${!v+x}" ] || refuse "$v is set in this shell: unset it first (no make variable is passed to the build, R316 Q5)"
done
gitc() { GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null /usr/bin/git "$@"; }
[ $# -eq 1 ] || refuse "usage: bash docs/evidence/T-01g/a5.sh <fix commit>"
FIX=$(gitc rev-parse --verify -q "$1^{commit}") || refuse "no commit $1"
[ -z "$(gitc status --porcelain)" ] || refuse "the tree is not clean (git status --porcelain prints lines)"
[ ! -e "$out" ] || refuse "$out exists (an earlier run's output); move it away first"
MAKE_SDP=$QNX_HOST/usr/bin/make
[ -f "$MAKE_SDP" ] && [ -x "$MAKE_SDP" ] || refuse "no make in \$QNX_HOST/usr/bin"
objcopy=$QNX_HOST/usr/bin/ntox86_64-objcopy
[ -x "$objcopy" ] || refuse "no ntox86_64-objcopy in \$QNX_HOST/usr/bin"
sections=docs/evidence/T-01c/a2_sections.sh
[ -f "$sections" ] || refuse "missing $sections"
sdpenv=(env -i "HOME=$HOME" "PATH=$PATH" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET"
  "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C
  PYTHONDONTWRITEBYTECODE=1)
home() { python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
d = sys.stdin.read()
sys.stdout.write(d.replace(h, "~") if h and os.path.isabs(h) else d)'; }
mkdir -p "$out/work" || exit 2
sdp=${QNX_HOST%/host/linux/x86_64}
{
  echo "# T-01g A5 (plan section 5), $(date -u +%Y-%m-%dT%H:%M:%SZ): HEAD $(gitc rev-parse HEAD), start $START, fix $FIX"
  echo "## scripts (sha256): $(sha256sum docs/evidence/T-01g/a5.sh docs/evidence/T-01g/a5_check.py "$sections" | awk '{printf "%s %s  ", $2, $1}')"
  echo "## host: $(uname -srm); make: $MAKE_SDP, sha256 $(sha256sum < "$MAKE_SDP" | cut -c1-64), $("$MAKE_SDP" --version < /dev/null | head -n 1); $(bash --version | head -n 1); python3: $(command -v python3), $(python3 --version 2>&1)"
  echo "## QNX_HOST=$QNX_HOST QNX_TARGET=$QNX_TARGET"
  echo "## make_env: env -i HOME PATH QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE LC_ALL=C PYTHONDONTWRITEBYTECODE=1 (values not recorded but the QNX paths above)"
  echo "## loader variables set: $(compgen -e | grep '^LD_' | tr '\n' ' ')"
  echo "## SDP base package: $(ls -d "$sdp"/.packages/metadata/com.qnx.qnx800/*/ 2>/dev/null | head -n 1 | xargs -r basename)"
  echo "## SDP gcc package: $(grep -ho 'buildversion: [^"]*' "$sdp"/.packages/metadata/com.qnx.qnx800.host.linux.x86_64.gcc/*/ResourceDescriptor.afd 2>/dev/null | head -n 1)"
  echo "## compiler: $("${sdpenv[@]}" "$QNX_HOST/usr/bin/x86_64-pc-nto-qnx8.0.0-gcc" --version < /dev/null 2>&1 | head -n 1)"
} | home > "$out/a5.txt"

# 1. the two clones
for c in start green; do
  rev=$START; [ "$c" = green ] && rev=$FIX
  gitc clone -q --no-hardlinks -- . "$out/$c" || refuse "git clone into $out/$c failed"
  gitc -C "$out/$c" -c advice.detachedHead=false checkout -q "$rev" || refuse "checkout of $rev in $out/$c failed"
  echo "clone_${c}_head=$(gitc -C "$out/$c" rev-parse HEAD) clone_${c}_status_lines=$(gitc -C "$out/$c" status --porcelain | wc -l)" >> "$out/a5.txt"
done

run() {   # run LABEL DIR ARGS...: the SDP's make in DIR under env -i (build-q4a.sh's form), console kept, exit recorded
  local label=$1 dir=$2; shift 2
  echo "## command: (cd $dir && [env:sdp] $MAKE_SDP $*)" | home >> "$out/a5.txt"
  ( cd "$dir" && "${sdpenv[@]}" "$MAKE_SDP" "$@" ) < /dev/null > "$out/$label.raw" 2>&1
  local rc=$?
  home < "$out/$label.raw" > "$out/$label.txt"; rm -f -- "${out:?}/$label.raw"
  echo "${label//-/_}_exit=$rc" >> "$out/a5.txt"
  return $rc
}
keep_bin() {   # keep_bin CLONE NAME: the SHA-256 and a copy of every program make target made, before the next step
  ( cd "$out/$1/build/target/x86_64" 2>/dev/null && sha256sum -- * ) > "$out/$2-bin.sha256" 2>/dev/null
  mkdir -p "$out/$2-bin" && cp -p "$out/$1"/build/target/x86_64/* "$out/$2-bin/" 2>/dev/null
  cp -p "$out/$1/build/target/build-stamp.txt" "$out/$2-stamp.txt" 2>/dev/null
}

# 2. the start commit: the calibration build's three steps, each run even after a failure
run start-target "$out/start" target
keep_bin start start-target
run start-matrix-ctl "$out/start" matrix-ctl "${CAL[@]}"
run start-image-matrix "$out/start" image PROFILE=matrix
cp -p "$out/start/build/target/build-stamp.txt" "$out/start-matrix-stamp.txt" 2>/dev/null
[ -e "$out/start/build/deploy-manifest.txt" ] && echo "start_manifest=present" >> "$out/a5.txt" \
  || echo "start_manifest=absent" >> "$out/a5.txt"

# 3. the fix commit: make target and make image PROFILE=none, then the calibration build's three steps
run green-target "$out/green" target
keep_bin green green-target
run green-image-none "$out/green" image PROFILE=none && cp -p "$out/green/build/deploy-manifest.txt" "$out/green-manifest-none.txt"
run green-cal-target "$out/green" target
run green-matrix-ctl "$out/green" matrix-ctl "${CAL[@]}"
run green-image-matrix "$out/green" image PROFILE=matrix \
  && cp -p "$out/green/build/deploy-manifest.txt" "$out/green-manifest-matrix.txt"
cp -p "$out/green/build/target/build-stamp.txt" "$out/green-matrix-stamp.txt" 2>/dev/null
( cd "$out/green/build/target/x86_64" 2>/dev/null && sha256sum -- * ) > "$out/green-matrix-bin.sha256" 2>/dev/null
ls -1 "$out/green/build/image/stage/bin" > "$out/green-matrix-stage-bin.txt" 2>/dev/null

# 4. the sections of each program, start's make target against green's first
: > "$out/sections.txt"
for f in "$out"/green-target-bin/*; do
  [ -f "$f" ] || continue
  p=$(basename "$f")
  if [ -f "$out/start-target-bin/$p" ]; then
    echo "section $p:$(bash "$sections" "$objcopy" "$out/start-target-bin/$p" "$f" "$out/work")" >> "$out/sections.txt"
  else
    echo "section $p: MISSING in start" >> "$out/sections.txt"
  fi
done
rm -rf -- "${out:?}/work" "${out:?}/start-target-bin" "${out:?}/green-target-bin"

# 5. the conditions
python3 -I -B "$here/a5_check.py" "$out" | tee -a "$out/a5.txt"
exit "${PIPESTATUS[0]}"
