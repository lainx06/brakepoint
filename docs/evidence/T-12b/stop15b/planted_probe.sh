#!/bin/bash
# T-12b stop 15b (NEXT 132; R410 items 2-3; plan section 6, Q-V2 (a)): what checker-v8-pre gives on the two planted rows
# of verify.sh's second list, each planted in a copy of the committed run matrix-reference-20261117T223046Z
# (docs/evidence/T-04b/runs/), the run plan.md:303-304 names for the one-byte edit:
#   cut:  simd.M3's section ended before its SUMMARY (every line from its 351st TRACE line, tick 350, through its
#         SUMMARY line removed; the END marker kept), as R410 item 2 words it;
#   edit: one byte of serial.log changed: the first hex digit of lab_test's dump line's sha256 (2 to 0), the change
#         tests/host/test_t12b_pipeline.py:45-53 plants (Q-V2 (a): exit 3, every rule INCONCLUSIVE).
# Each copy is judged by checker8/check.py matrix (HEAD's; the swapped checker gives the same cells on every committed
# run: stop15b/swap-identity.txt). Prints per row its eight cells, the checker's exit and the run-gate lines. Writes
# only under build/t12b/stop15b/planted/ (removed first). Run from the repository root:
#   bash --norc docs/evidence/T-12b/stop15b/planted_probe.sh > docs/evidence/T-12b/stop15b/planted-probe.txt 2>&1
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "planted_probe: run it from the repository root" >&2; exit 1; }
SRC=docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z
P=build/t12b/stop15b/planted
python3 -I -c 'import os,shutil,sys; d=sys.argv[1]; shutil.rmtree(d) if os.path.isdir(d) else None' "$P"
echo "# planted_probe.sh sha256 $(sha256sum < docs/evidence/T-12b/stop15b/planted_probe.sh | cut -c1-64); HEAD" \
  "$(git rev-parse HEAD)"
echo "#   $(sha256sum "$SRC/serial.log" | cut -c1-64)  $SRC/serial.log"
for f in checker8/check.py checker8/evidence_in.py host/a6_forms8.py host/evidence8.py; do
  echo "#   $(sha256sum "$f" | cut -c1-64)  $f"
done
for kind in cut edit; do
  mkdir -p -- "$P/$kind/runs"
  cp -r -- "$SRC" "$P/$kind/runs/"
  log="$P/$kind/runs/${SRC##*/}/serial.log"
  python3 -I -B - "$kind" "$log" <<'EOF'
import sys
kind, path = sys.argv[1], sys.argv[2]
data = open(path, "rb").read()
if kind == "edit":
    old = b"2f2aa72667458cb6236851bd3f709894cf097d4f4294c3cd84e7b7977c772812"
    assert data.count(old) == 1, "the dump line's hash is not in the log once"
    i = data.index(old)
    data = data[:i] + b"0" + data[i + 1:]
    print("planted edit: byte %d of serial.log, 0x32 to 0x30" % i)
else:
    lines = data.split(b"\n")
    beg = [i for i, l in enumerate(lines) if l.startswith(b"=== CRASHLAB BEGIN simd.M3")]
    end = [i for i, l in enumerate(lines) if l.startswith(b"=== CRASHLAB END simd.M3")]
    assert len(beg) == 1 and len(end) == 1, "simd.M3 is not one section"
    trace = [i for i in range(beg[0], end[0]) if lines[i].startswith(b"TRACE ")]
    summ = [i for i in range(beg[0], end[0]) if lines[i].startswith(b"SUMMARY ")]
    assert len(trace) == 701 and summ == [end[0] - 1], "simd.M3 is not 701 TRACE lines then SUMMARY, END"
    cut = trace[350]
    print("planted cut: lines %d-%d of serial.log removed (simd.M3 from TRACE %s through SUMMARY; END kept)"
          % (cut + 1, end[0], lines[cut].split()[1].decode()))
    data = b"\n".join(lines[:cut] + lines[end[0]:])
open(path, "wb").write(data)
EOF
  out="$P/$kind/out"
  env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B checker8/check.py matrix \
    "$P/$kind/runs/${SRC##*/}" --rows M1,M2,M3,M4,M5 --out "$out" > "$P/$kind/stdout.txt" 2>&1 < /dev/null
  rc=$?
  echo "KIND $kind checker_exit=$rc"
  python3 -I -B - "$out/matrix.json" <<'EOF'
import json, sys
m = json.load(open(sys.argv[1]))
for r in m["rows"]:
    print("  ROW %s %s" % (r["row"], " ".join("%s=%s" % (k, c["verdict"] if c["verdict"] else "-")
                                              for k, c in sorted(r["rules"].items()))))
EOF
  pre='checker-v8-pre (working name; not a tag, not frozen): '
  sed -n "s/^$pre\(- \(a6:\|the run gate\).*\)\$/  GATE \1/p; s/^$pre\(check: .*\)\$/  \1/p" "$P/$kind/stdout.txt"
done
