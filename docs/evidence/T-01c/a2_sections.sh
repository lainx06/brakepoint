#!/bin/bash
# T-01c A2 evidence (R268 Q5; CLAUDE.md, T-01 M4): compare two builds of one program by their code and data sections,
# not by the whole file (debug info and the build ID differ between builds). Usage:
#   bash a2_sections.sh OBJCOPY OLD NEW WORKDIR
# OBJCOPY is the SDP's ntox86_64-objcopy. For each of .text, .rodata and .data it extracts the section's bytes from
# both files (objcopy -O binary --only-section=S) into WORKDIR and prints ` S=EQUAL(<old>/<new> bytes)`,
# ` S=DIFF(<old>/<new> bytes)` or ` S=ERROR`, on one line. A section neither file has prints EQUAL(0/0 bytes).
set -u
objcopy=${1:?} old=${2:?} new=${3:?} work=${4:?}
for s in .text .rodata .data; do
  a=$work/section-old.bin b=$work/section-new.bin
  if ! "$objcopy" -O binary --only-section="$s" "$old" "$a" 2>/dev/null \
     || ! "$objcopy" -O binary --only-section="$s" "$new" "$b" 2>/dev/null; then
    printf ' %s=ERROR' "$s"
    continue
  fi
  if cmp -s "$a" "$b"; then r=EQUAL; else r=DIFF; fi
  printf ' %s=%s(%s/%s bytes)' "$s" "$r" "$(stat -c %s "$a")" "$(stat -c %s "$b")"
done
rm -f -- "${work:?}/section-old.bin" "${work:?}/section-new.bin"
echo
