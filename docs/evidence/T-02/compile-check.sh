#!/bin/bash
# T-02 steps 3-7: compile checks inside the sandbox before any unsandboxed run. qcc can't run in the sandbox (its
# license check reads ~/.qnx), so this calls the compiler qcc drives, ntox86_64-gcc, with the Makefile's other flags.
# A pass here says the sources compile and link with -Werror under this compiler; the real build is still
# `make target` (qcc), outside the sandbox.
# Usage: docs/evidence/T-02/compile-check.sh     (from the repository root; writes only under build/compile-check/)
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
for p in sim/simd tests/sim_test tests/sim_client tests/prio_break hello/hello; do
  build "${p##*/}" "target/$p.c" target/include
done
for f in docs/evidence/T-02/mutants/m*.patch; do
  m=$(basename "$f" .patch)
  mkdir -p "$w/$m"
  cp -a target "$w/$m/target"
  # patch(1), not git apply: build/ is inside this repository, and git apply resolves paths against the repository root.
  if patch -p1 --batch --forward -d "$w/$m" < "$f" > "$w/$m.patch.log" 2>&1; then
    echo "OK    $m.patch applies to a copy of target/ ($(grep '^patching file' "$w/$m.patch.log" | cut -d' ' -f3))"
  else
    echo "FAIL  $m.patch does not apply"; sed 's/^/      /' "$w/$m.patch.log"; fail=1
  fi
  build "$m-simd" "$w/$m/target/sim/simd.c" "$w/$m/target/include"
done
echo "compile check: $([ "$fail" = 0 ] && echo PASS || echo FAIL)"
exit "$fail"
