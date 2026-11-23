# P-01c deferred forms of the S-01 block (A2), made by `python3 -I -B docs/evidence/P-01c/scripts/deferred_table.py build/p01c-red/base/tools/loop .`

## docs/evidence/S-01/part1d/block-1d.sh (declared: docs/evidence/S-01/part1d/s01-rr-1d.sh)

| Line | Form (start of the line) | 1887d2d | After | After, blockcheck's words |
|---|---|---|---|---|
| 41 | `bash "$S" Sn2q 2>&1 \| tee "$C/console-Sn2q.txt"` | deferred | deferred | runs "$S" (a shell's option or file named by a variable or expansion): checked at run time |
| 42 | `bash "$S" health Sn2q 2>&1 \| tee "$C/console-health-Sn2q.txt"` | deferred | deferred | runs "$S" (a shell's option or file named by a variable or expansion): checked at run time |
| 43 | `bash "$S" Qn2q 2>&1 \| tee "$C/console-Qn2q.txt"` | deferred | deferred | runs "$S" (a shell's option or file named by a variable or expansion): checked at run time |
| 44 | `bash "$S" compare Sn2q Qn2q 2>&1 \| tee "$C/console-compare-Sn2q-Qn2q.` | deferred | deferred | runs "$S" (a shell's option or file named by a variable or expansion): checked at run time |
| 45 | `bash "$S" decode Sn2q 2>&1 \| tee "$C/console-decode-Sn2q.txt"` | deferred | deferred | runs "$S" (a shell's option or file named by a variable or expansion): checked at run time |
| 46 | `bash "$S" G Sn2q 2>&1 \| tee "$C/console-G-Sn2q.txt"` | deferred | deferred | runs "$S" (a shell's option or file named by a variable or expansion): checked at run time |

## docs/evidence/S-01/part1d/s01-rr-1d.sh (declared: docs/evidence/S-01/part1d/s01-rr-1d.sh, host/serial_dump.py)

| Line | Form (start of the line) | 1887d2d | After | After, blockcheck's words |
|---|---|---|---|---|
| 118 | `"$PY" -I -c '` | deferred | ok | runs "$PY" (resolved to /usr/bin/python3; R8) |
| 171 | `"$PY" -I -B "$TOOL" health --limits "$lim" "$SCR/runs/$sn" </dev/null ` | deferred | deferred | runs "$PY" (resolved to /usr/bin/python3; R8): checked at run time |
| 173 | `"$PY" -I -B "$TOOL" health "$SCR/runs/$sn" </dev/null \| scrub \| tee ` | deferred | deferred | runs "$PY" (resolved to /usr/bin/python3; R8): checked at run time |
| 184 | `"$PY" -I -B "$TOOL" baseline "$SCR/runs/N1" "$SCR/runs/N1b" "$SCR/runs` | deferred | deferred | runs "$PY" (resolved to /usr/bin/python3; R8): checked at run time |
| 203 | `timeout 300 "$tp" -f "$d/ktrace/M5.kev" -o "$out/M5.pass$pass.txt" </d` | deferred | deferred | runs "$tp" (resolved to <unknown>/traceprinter; R8): checked at run time |
| 209 | `"$PY" -I - "$out/M5.pass1.txt" "$SIMD_ELF" > "$out/simd-base.txt" <<'P` | deferred | ok | runs "$PY" (resolved to /usr/bin/python3; R8) |
| 306 | `S01_DRYRUN=1 bash "$SELF" "$@" </dev/null \|\| true` | deferred | deferred | runs "$SELF" (a shell's option or file named by a variable or expansion): checked at run time |
| 311 | `bash "$SELF" "$@" </dev/null 2>&1 \| tee "$SCR/runs/sweep/console-$nam` | deferred | deferred | runs "$SELF" (a shell's option or file named by a variable or expansion): checked at run time |
| 350 | `"$PY" -I -B "$TOOL" select "$lim" $(for s in 0 1 2; do echo "$s:$SCR/r` | deferred | deferred | runs "$PY" (resolved to /usr/bin/python3; R8): checked at run time |
| 387 | `vsize() { "$QEMU_IMG" info -f "$1" --output=json "$2" </dev/null \| "$` | deferred, deferred | ok, ok | runs "$QEMU_IMG" (resolved to /usr/bin/qemu-img; R8); runs "$PY" (resolved to /usr/bin/python3; R8) |
| 391 | `echo "qemu_img=$QEMU_IMG sha256=$QEMU_IMG_SHA version=$("$QEMU_IMG" --` | deferred | ok | runs "$QEMU_IMG" (resolved to /usr/bin/qemu-img; R8) |
| 404 | `timeout 600 "${conv[@]}" </dev/null 2>&1; rc=$?; echo "convert_rc=$rc"` | deferred | ok | runs "${conv[@]}" (resolved to /usr/bin/qemu-img; R8) |
| 406 | `out=$(timeout 600 "${cmpd[@]}" </dev/null 2>&1); rc=$?; echo "$out"; e` | deferred | ok | runs "${cmpd[@]}" (resolved to /usr/bin/qemu-img; R8) |
| 409 | `timeout 600 "${cmps[@]}" </dev/null 2>&1; echo "compare_strict_rc=$?"` | deferred | ok | runs "${cmps[@]}" (resolved to /usr/bin/qemu-img; R8) |
| 414 | `timeout 600 "${rawc[@]}" </dev/null 2>&1; rc=$?; echo "raw_convert_rc=` | deferred | ok | runs "${rawc[@]}" (resolved to /usr/bin/qemu-img; R8) |
| 517 | `timeout 60 "${img_create[@]}" </dev/null > "$D/qemu-img.txt" 2>&1 \|\|` | deferred | ok | runs "${img_create[@]}" (resolved to /usr/bin/qemu-img; R8) |
| 530 | `echo "qemu_version=$("$QEMU" --version </dev/null \| head -1)"` | deferred | ok | runs "$QEMU" (resolved to /usr/bin/qemu-system-x86_64; R8) |
| 532 | `[ -z "$snap" ] \|\| echo "qemu_img=$QEMU_IMG sha256=$QEMU_IMG_SHA vers` | deferred | ok | runs "$QEMU_IMG" (resolved to /usr/bin/qemu-img; R8) |
| 581 | `gdb_verdict=$("$PY" -I -B "$TOOL" gdb "$D/gdb.log" "$addr" </dev/null ` | deferred | deferred | runs "$PY" (resolved to /usr/bin/python3; R8): checked at run time |
| 592 | `"$PY" -I -c '` | deferred | ok | runs "$PY" (resolved to /usr/bin/python3; R8) |
| 611 | `\|\| timeout 60 "$QEMU_IMG" snapshot -l "$D/overlay.qcow2" </dev/null ` | deferred | ok | runs "$QEMU_IMG" (resolved to /usr/bin/qemu-img; R8) |
| 616 | `"$PY" -I host/serial_dump.py --raw "$D/serial.raw.log" --manifest "$D/` | deferred | ok | runs "$PY" (resolved to /usr/bin/python3; R8) |

Deferred forms at 1887d2d, counted from the two files: 29 (R242's 29).

## check() on block-1d.sh as committed

- 1887d2d: REFUSED: block line 38: sources ~/qnx800/qnxsdp-env.sh, which is not a declared uses file / run forms: 3 checked, 29 deferred to run time / blockcheck: REFUSED
- after: REFUSED: block line 38: sources ~/qnx800/qnxsdp-env.sh, which is not a declared uses file / REFUSED: docs/evidence/S-01/part1d/s01-rr-1d.sh line 616: runs "$PY" (resolved to /usr/bin/python3; R8): runs host/serial_dump.py, which is not a declared uses file / run forms: 18 checked, 14 deferred to run time / blockcheck: REFUSED

## check() on with host/serial_dump.py also declared

- 1887d2d: REFUSED: block line 39: sources ~/qnx800/qnxsdp-env.sh, which is not a declared uses file / run forms: 3 checked, 29 deferred to run time / blockcheck: REFUSED
- after: REFUSED: block line 39: sources ~/qnx800/qnxsdp-env.sh, which is not a declared uses file / run forms: 18 checked, 14 deferred to run time / blockcheck: REFUSED

**Not kept: none.** Row 616 (`"$PY" -I host/serial_dump.py`) passes only with `host/serial_dump.py` declared, as the run-time check already requires (plan 1c, row 23). Line 38 of block-1d.sh (the qnxsdp-env.sh source) stays refused, as plan 1c of P-01b said.
