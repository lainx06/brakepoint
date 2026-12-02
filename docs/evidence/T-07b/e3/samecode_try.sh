#!/bin/bash --norc
# samecode_try.sh: throwaway, not product code (T-07b NEXT 74 step 2, R340 B2: "the launcher's code and its checks are
# unchanged"). A compile-only try in the builder's sandbox, never a record of the QNX build (the owner's build links with
# qcc). It compiles three versions of e3_launch.c, each copied to the same path (build/t07b/samecode/src/e3_launch.c,
# so the path in the object is the same), with the SDP's ntox86_64-gcc under env -i and docs/evidence/T-07/compile-try.sh's
# flags (-std=gnu11 -O2 -g -Wall -Wextra -Werror -c): HEAD's file (old), the working tree's (new: B2's comment fixes),
# and a seed (the working tree's with one code change: the tag "ctl" made "ctm"). For each object it extracts every
# allocated section that holds code or data (ntox86_64-readelf's section list: flag A, type PROGBITS, so .text, .rodata*,
# .data and the like; debug sections are not allocated) with ntox86_64-objcopy and hashes it; old and new must have the
# same list with the same hashes, and the seed must differ from new in at least one of them (the check sees a change).
# The whole objects' hashes are printed as data (debug information holds line numbers; B2 kept every line's number).
# Usage (repository root): bash --norc docs/evidence/T-07b/e3/samecode_try.sh > docs/evidence/T-07b/stop1b/samecode-try.txt 2>&1
set -u
[ -f docs/tasks/T-07b.md ] && [ -d .git ] || { echo "samecode_try: run me from the repository root"; exit 1; }
F=docs/evidence/T-07b/e3/e3_launch.c
SDP=$HOME/qnx800
QH=$SDP/host/linux/x86_64
QT=$SDP/target/qnx
CC=$QH/usr/bin/ntox86_64-gcc
OBJCOPY=$QH/usr/bin/ntox86_64-objcopy
READELF=$QH/usr/bin/ntox86_64-readelf
for t in "$CC" "$OBJCOPY" "$READELF"; do [ -x "$t" ] || { echo "samecode_try: no ${t/#$HOME/~}"; exit 1; }; done
T=build/t07b/samecode
rm -rf -- "${T:?}"
mkdir -p -- "$T/src"
sdp() { env -i QNX_HOST="$QH" QNX_TARGET="$QT" PATH="$QH/usr/bin:/usr/bin:/bin" LC_ALL=C "$@" < /dev/null; }
echo "samecode_try: script sha256 $(sha256sum docs/evidence/T-07b/e3/samecode_try.sh | cut -d' ' -f1); HEAD $(git rev-parse HEAD)"
echo "samecode_try: $(sdp "$CC" --version | head -n 1)"
git show "HEAD:$F" > "$T/old.c" || { echo "samecode_try: no $F at HEAD"; exit 1; }
cp -- "$F" "$T/new.c"
python3 -I -B -c 'import sys
s = open(sys.argv[1], encoding="utf-8").read()
old = "#define E3_TAG \"ctl\"\n"
if s.count(old) != 1:
    sys.exit("the seed text is not in the file once")
open(sys.argv[2], "w", encoding="utf-8").write(s.replace(old, "#define E3_TAG \"ctm\"\n"))' "$T/new.c" "$T/seed.c" < /dev/null \
  || { echo "samecode_try: the seed could not be made"; exit 1; }
for v in old new seed; do
  echo "samecode_try: $v source sha256 $(sha256sum "$T/$v.c" | cut -d' ' -f1) lines $(wc -l < "$T/$v.c")"
done
echo "samecode_try: diff -U0 old new (B2), lines that are not comment lines:"
diff -U0 "$T/old.c" "$T/new.c" | grep -E '^[-+][^-+]' | grep -v -E '^[-+][[:space:]]*(\*|/\*)' | sed 's/^/   /'
echo "samecode_try: (end of that list)"
sections() {   # sections OBJ: "<name> <sha256>" of each allocated PROGBITS section, in the object's order
  sdp "$READELF" -W -S "$1" | python3 -I -B -c 'import re, sys
for l in sys.stdin:
    m = re.match(r"\s*\[\s*\d+\]\s+(\S+)\s+(\S+)\s+[0-9a-f]+\s+[0-9a-f]+\s+[0-9a-f]+\s+[0-9a-f]+\s+(\S*)\s", l)
    if m and m.group(2) == "PROGBITS" and "A" in m.group(3):
        print(m.group(1))' | while read -r s; do
    sdp "$OBJCOPY" -O binary --only-section="$s" "$1" "$1.sec"
    echo "$s $(sha256sum "$1.sec" | cut -d' ' -f1)"
    rm -f -- "$1.sec"
  done
}
for v in old new seed; do
  cp -- "$T/$v.c" "$T/src/e3_launch.c"
  ( cd "$T" && sdp "$CC" -std=gnu11 -O2 -g -Wall -Wextra -Werror -I ../../../target/include -c -o "$v.o" src/e3_launch.c )
  rc=$?
  echo "samecode_try: $v compile exit=$rc, object sha256 $(sha256sum "$T/$v.o" 2>/dev/null | cut -d' ' -f1)"
  [ "$rc" = 0 ] || { echo "samecode_try: overall=FAILED (compile)"; exit 1; }
  sections "$T/$v.o" > "$T/$v.sections"
  sed 's/^/   /' "$T/$v.sections"
done
n=$(wc -l < "$T/new.sections")
[ "$n" -ge 1 ] && [ -s "$T/old.sections" ] || { echo "samecode_try: overall=FAILED (no section list)"; exit 1; }
grep -q '^\.text ' "$T/new.sections" || { echo "samecode_try: overall=FAILED (no .text in the list)"; exit 1; }
if cmp -s -- "$T/old.sections" "$T/new.sections"; then same=yes; else same=no; fi
if cmp -s -- "$T/new.sections" "$T/seed.sections"; then seen=no; else seen=yes; fi
echo "samecode_try: old_vs_new_sections_same=$same ($n sections) seed_differs_from_new=$seen"
if [ "$same" = yes ] && [ "$seen" = yes ]; then echo "samecode_try: overall=OK"; exit 0; fi
echo "samecode_try: overall=FAILED"
exit 1
