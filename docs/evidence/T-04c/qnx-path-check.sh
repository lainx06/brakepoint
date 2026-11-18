#!/bin/bash
# T-04c R147 F-4 (plan.md section 1.4): "the QNX path is unchanged". The one target file that includes lab_fd.h,
# target/runner/runner.c, is preprocessed and compiled for QNX with each side's own target/include (git objects of
# OLD and NEW), and the two results are compared:
#   1. the preprocessed text (ntox86_64-gcc -E -P: no line markers, no comments) is byte-identical;
#   2. the compiled object with its debug sections stripped (compiled without -g, from a folder of its own under the
#      same file name, so no path or line number is in it; the T-01 M4 lesson) is byte-identical.
# Then one change is seeded into OLD's lab_fd.h QNX branch (`fd = 0;` -> `fd = 1;`, its first occurrence, inside
# `#ifdef __QNX__`), and both comparisons must see it (the T-04b "same code" lesson).
# ntox86_64-gcc, not qcc: qcc's license check fails inside the sandbox; the compiler qcc drives does not check it.
# Usage (repository root, QNX environment sourced): docs/evidence/T-04c/qnx-path-check.sh NEW_COMMIT [OLD_COMMIT]
# Writes only under build/qnx-path-check/. Exit 0 only if every CHECK passes.
set -uo pipefail
cd "$(cd "${0%/*}" && pwd -P)/../../.." || exit 2
command -v ntox86_64-gcc > /dev/null || { echo "ntox86_64-gcc not on PATH: source qnxsdp-env.sh first"; exit 2; }
for v in $(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done
new=$(git rev-parse --verify "${1:?NEW_COMMIT}^{commit}") || exit 2
old=$(git rev-parse --verify "${2:-835ae8d}^{commit}") || exit 2
w=build/qnx-path-check
rm -rf -- "${w:?}"
mkdir -p "$w"
cc=ntox86_64-gcc
flags=(-std=gnu11 -O2 -Wall -Wextra -Werror)
echo "compiler: $(command -v "$cc" | sed -e "s#${HOME}#~#g"); $("$cc" --version | head -1)"
echo "flags: ${flags[*]} (the Makefile's QCCFLAGS without -g and qcc's -Vgcc_ntox86_64); old $old; new $new"
fail=0
check() { if [ "$1" = 0 ]; then echo "CHECK PASS $2"; else echo "CHECK FAIL $2"; fail=1; fi; }
side() {   # side NAME COMMIT [seed]: the preprocessed text and the stripped object of runner.c at COMMIT
    local d=$w/$1 f
    mkdir -p "$d/include"
    for f in $(git ls-tree --name-only "$2" target/include/); do git show "$2:$f" > "$d/include/${f##*/}"; done
    git show "$2:target/runner/runner.c" > "$d/runner.c"
    if [ "${3:-}" = seed ]; then
        python3 -I -c '
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
q = s.index("#ifdef __QNX__\n    struct _server_info info;")
i = s.index("        fd = 0;", q)
assert i < s.index("#else", q), "the seed must land in the QNX branch"
open(p, "w", encoding="utf-8").write(s[:i] + "        fd = 1;" + s[i + len("        fd = 0;"):])
' "$d/include/lab_fd.h" || return 1
    fi
    (cd "$d" && "$cc" "${flags[@]}" -E -P -Iinclude runner.c > runner.i && "$cc" "${flags[@]}" -c -Iinclude runner.c \
        -o runner.o && ntox86_64-strip --strip-debug -o runner.stripped.o runner.o) || return 1
    echo "$1: lab_fd.h sha256 $(sha256sum "$d/include/lab_fd.h" | cut -d' ' -f1); runner.c sha256 $(sha256sum \
"$d/runner.c" | cut -d' ' -f1); runner.i $(wc -c < "$d/runner.i") bytes sha256 $(sha256sum "$d/runner.i" | \
cut -d' ' -f1); stripped object $(wc -c < "$d/runner.stripped.o") bytes sha256 $(sha256sum "$d/runner.stripped.o" | \
cut -d' ' -f1)"
}
side old "$old"; check $? "runner.c builds for QNX at old"
side new "$new"; check $? "runner.c builds for QNX at new"
side seeded "$old" seed; check $? "runner.c builds for QNX at old with the seeded QNX-branch change"
same() { [ -s "$w/$1/$3" ] && [ -s "$w/$2/$3" ] && cmp -s "$w/$1/$3" "$w/$2/$3"; }
cmp -s "$w/old/include/lab_fd.h" "$w/new/include/lab_fd.h"; check $(( $? == 0 )) "lab_fd.h itself differs between old and new (the Linux branch changed)"
same old new runner.i; check $? "the preprocessed QNX translation unit is byte-identical at old and new"
same old new runner.stripped.o; check $? "the QNX object, debug sections stripped, is byte-identical at old and new"
same old seeded runner.i; check $(( $? == 0 )) "the preprocessed comparison sees the seeded QNX-branch change"
same old seeded runner.stripped.o; check $(( $? == 0 )) "the object comparison sees the seeded QNX-branch change"
echo "qnx-path-check: $([ "$fail" = 0 ] && echo "every CHECK passed" || echo "a CHECK failed")"
exit "$fail"
