#!/bin/bash
# T-01b scope 6: compile checks inside the sandbox before any unsandboxed run. qcc can't run in the sandbox (its
# license check reads ~/.qnx), so this calls the compiler qcc drives, ntox86_64-gcc, with the Makefile's other flags.
# A pass here says the sources compile with -Werror under this compiler; the real build is still `make target` (qcc).
# Usage: docs/evidence/T-01b/compile-check.sh     (from the repository root; writes only under build/compile-check/)
set -uo pipefail
cd "$(cd "${0%/*}" && pwd -P)/../../.." || exit 2
w=build/compile-check
rm -rf "$w" && mkdir -p "$w"
cc=ntox86_64-gcc
flags=(-std=gnu11 -O2 -g -Wall -Wextra -Werror)
echo "compiler: $(command -v "$cc" | sed -e "s#${HOME}#~#g")"
echo "version: $("$cc" --version | head -1)"
echo "flags: ${flags[*]} (the Makefile's QCCFLAGS without qcc's -Vgcc_ntox86_64)"
fail=0
compile() {   # compile LABEL SOURCE INCLUDE_DIR
  if "$cc" "${flags[@]}" -I"$3" -o "$w/$1.o" -c "$2" > "$w/$1.log" 2>&1; then
    echo "OK    $1: $2 (sha256 $(sha256sum "$2" | cut -d' ' -f1))"
  else
    echo "FAIL  $1: $2"; sed 's/^/      /' "$w/$1.log"; fail=1
  fi
}
compile baseline-sim_motor target/motor/sim_motor.c target/include
compile baseline-motor_test target/tests/motor_test.c target/include
for m in m6 m7; do
  mkdir -p "$w/$m"
  cp -a target "$w/$m/target"
  if patch -p1 --batch --forward -d "$w/$m" < "docs/evidence/T-01b/mutants/$m.patch" > "$w/$m.patch.log" 2>&1; then
    echo "OK    $m.patch applies to a copy of target/ ($(grep -c '^patching file' "$w/$m.patch.log") file)"
  else
    echo "FAIL  $m.patch does not apply"; sed 's/^/      /' "$w/$m.patch.log"; fail=1
  fi
  compile "$m-sim_motor" "$w/$m/target/motor/sim_motor.c" "$w/$m/target/include"
done
mkdir -p "$w/suite"
cp -a target "$w/suite/target"
# patch(1), not git apply: build/ is inside this repository, and git apply resolves paths against the repository root.
if patch -p1 --batch --forward -d "$w/suite" < docs/evidence/T-01b/motor_test-T06-T08.patch > "$w/suite.patch.log" 2>&1; then
  echo "OK    motor_test-T06-T08.patch applies to a copy of target/"
else
  echo "FAIL  motor_test-T06-T08.patch does not apply"; fail=1
fi
compile new-motor_test "$w/suite/target/tests/motor_test.c" "$w/suite/target/include"
echo "compile check: $([ "$fail" = 0 ] && echo PASS || echo FAIL)"
exit "$fail"
