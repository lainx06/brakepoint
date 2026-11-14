#!/bin/bash
# T-05: compile checks inside the sandbox before any unsandboxed run (as docs/evidence/T-03a/compile-check.sh, with
# the host harness of the new header added). qcc
# can't run in the sandbox (its license check reads ~/.qnx), so this calls the compiler qcc drives, ntox86_64-gcc,
# with the Makefile's other flags. A pass says the sources compile and link with -Werror under this compiler; the
# real build is still `make target` (qcc), outside the sandbox.
# Every program of target/<group>/*.c, then every mutant (m1-m15 from docs/evidence/T-02/mutants, m16-m21 from
# docs/evidence/T-03a/mutants) applied to a copy of target/ and the program it patches compiled.
# T-05 changes one target program, target/tests/lab_test.c, and adds target/include/lab_ktrace.h; simd, the runner and
# the controllers are unchanged, and the mutant patches (all against simd or the runner) must still apply.
# Usage: docs/evidence/T-05/compile-check.sh     (from the repository root; writes only under build/compile-check/)
set -uo pipefail
cd "$(cd "${0%/*}" && pwd -P)/../../.." || exit 2
w=build/compile-check
rm -rf "${w:?}" && mkdir -p "$w"
cc=ntox86_64-gcc
flags=(-std=gnu11 -O2 -g -Wall -Wextra -Werror)
echo "compiler: $(command -v "$cc" | sed -e "s#${HOME}#~#g")"
echo "version: $("$cc" --version | head -1)"
echo "flags: ${flags[*]} (the Makefile's QCCFLAGS without qcc's -Vgcc_ntox86_64)"
fail=0
build() {   # build LABEL SOURCE INCLUDE_DIR
  if "$cc" "${flags[@]}" -I"$3" -o "$w/$1" "$2" > "$w/$1.log" 2>&1; then
    echo "OK    $1: $2 (sha256 $(sha256sum "$2" | cut -d' ' -f1))"
  else
    echo "FAIL  $1: $2"; sed 's/^/      /' "$w/$1.log"; fail=1
  fi
}
for g in hello features sim tests runner controllers; do
  for c in target/"$g"/*.c; do
    [ -e "$c" ] || continue
    build "$(basename "$c" .c)" "$c" target/include
  done
done
for f in docs/evidence/T-02/mutants/m*.patch docs/evidence/T-03a/mutants/m*.patch; do
  m=$(basename "$f" .patch)
  mkdir -p "$w/$m"
  cp -a target "$w/$m/target"
  # patch(1), not git apply: build/ is inside this repository, and git apply resolves paths against the repository root.
  if patch -p1 --batch --forward -d "$w/$m" < "$f" > "$w/$m.patch.log" 2>&1; then
    file=$(grep '^patching file' "$w/$m.patch.log" | cut -d' ' -f3)
    echo "OK    $m.patch applies to a copy of target/ ($file$(grep -q -i 'fuzz' "$w/$m.patch.log" && echo ', with fuzz'))"
  else
    echo "FAIL  $m.patch does not apply"; sed 's/^/      /' "$w/$m.patch.log"; fail=1
    continue
  fi
  case "$file" in
    target/runner/runner.c) build "$m-runner" "$w/$m/target/runner/runner.c" "$w/$m/target/include" ;;
    *)                      build "$m-simd" "$w/$m/target/sim/simd.c" "$w/$m/target/include" ;;
  esac
done
# the new header's host harness, with the host compiler and the host tests' flags
if gcc -std=c11 -O2 -Wall -Wextra -Werror -Itarget/include -o "$w/lab_ktrace_host" tests/host/lab_ktrace_host.c \
    > "$w/lab_ktrace_host.log" 2>&1; then
  echo "OK    lab_ktrace_host (gcc, host): tests/host/lab_ktrace_host.c"
else
  echo "FAIL  lab_ktrace_host (gcc, host)"; sed 's/^/      /' "$w/lab_ktrace_host.log"; fail=1
fi
# what T-05 changed under target/, against the card's base
echo "target/ files changed since 22b655b: $(git diff --name-only 22b655b -- target/ | tr '\n' ' ')"
echo "compile check: $([ "$fail" = 0 ] && echo PASS || echo FAIL)"
exit "$fail"
