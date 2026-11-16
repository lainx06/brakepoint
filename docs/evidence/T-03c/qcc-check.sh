#!/bin/bash
# T-03c milestone 2: the qcc -Werror compile check, outside the sandbox (card sequencing: "compile checks (qcc -Werror)";
# R128: one approved command). It compiles and links, with qcc and the Makefile's QCCFLAGS, every target program T-03c
# changed, from the committed tree, into build/qcc-check/ only (build/ is ignored by git): no image, no QEMU, no run.
#   . ~/qnx800/qnxsdp-env.sh; docs/evidence/T-03c/qcc-check.sh > build/console/t03c-qcc-check.txt 2>&1
# A pass says these sources compile and link with -Werror under the SDP's qcc; nothing has run on QNX.
set -uo pipefail
cd "$(cd "${0%/*}" && pwd -P)/../../.." || exit 2
command -v qcc > /dev/null || { echo "qcc is not on PATH: source the SDP environment first"; exit 2; }
w=build/qcc-check
rm -rf "${w:?}" && mkdir -p "$w"
flags=(-Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror)
echo "qcc: $(command -v qcc | sed -e "s#${HOME}#~#g")"
echo "qcc -V: $(qcc -V 2>&1 | head -3 | tr '\n' ' ')"
echo "flags: ${flags[*]} (the Makefile's QCCFLAGS)"
echo "HEAD: $(git rev-parse HEAD); tracked files changed in the working copy: $(git status --porcelain --untracked-files=no | wc -l)"
fail=0
for c in target/sim/simd.c target/runner/runner.c target/tests/lab_test.c target/controllers/forking_controller.c \
         target/controllers/unapproved_client.c target/controllers/boundary_probe.c; do
  b=$(basename "$c" .c)
  if qcc "${flags[@]}" -Itarget/include -o "$w/$b" "$c" > "$w/$b.log" 2>&1; then
    echo "OK    $c (source sha256 $(sha256sum "$c" | cut -d' ' -f1); binary $(wc -c < "$w/$b") bytes)"
  else
    echo "FAIL  $c"; sed -e "s#${HOME}#~#g" -e 's/^/      /' "$w/$b.log"; fail=1
  fi
done
echo "target/ files changed since 7f0e136: $(git diff --name-only 7f0e136 -- target/ | tr '\n' ' ')"
echo "qcc check: $([ "$fail" = 0 ] && echo PASS || echo FAIL)"
exit "$fail"
