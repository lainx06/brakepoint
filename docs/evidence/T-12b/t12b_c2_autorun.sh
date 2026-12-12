#!/bin/sh
# t12b_c2_autorun.sh: throwaway, not product code (T-12b, NEXT 127 item 2; R403 item 2, Q-14c-2 (a)). Staged as
# stage/autorun.sh in block C2's image only (docs/evidence/T-12b/build-t12b-c2.sh), so the image's post_startup runs it
# as /data/crashlab/autorun.sh, as root, once at the end of boot (target/image/post_start.custom), in place of the lab's
# target/image/autorun.sh. It is block C's docs/evidence/T-12b/t12b_c_autorun.sh with block C2's three rows, without
# its cut row (no t12bc_cut section), and with each F7 row's hog record printed (R403 item 2): after a row's runner and
# simd sections, for a row whose extra is hog, "=== CRASHLAB BEGIN hog.<L>", the file out/hog.<L>.txt the runner
# writes (target/runner/runner.c: the hog's stdout on DIR/hog.L.txt), "=== CRASHLAB END hog.<L> rc=0", T-07's form
# (docs/evidence/T-07/scratch/t07_rows.c:342-348). It runs each row with the runner directly, as lab_test starts it
# (runner's stdout to out/runner.<L>.trace; simd's own section in out/simd.<L>.trace):
#   1. the "env" section, with secpolgenerate's presence (this image enforces the policy) and the row list;
#   2. an od dump of every file in bin/ and of each scenario the rows read (fixtures-t12b/*, fixtures/f0, f1, f2, f3 and
#      f5.scn, as block C's image stages them), for the readout to check against the build record and the committed
#      files;
#   3. the lab's sshd_disable section;
#   4. the rows, each "=== CRASHLAB BEGIN t12bc2_row <L>" ... "=== CRASHLAB END t12bc2_row <L> rc=<the runner's
#      exit>", then its runner and simd sections (cat), as the lab case prints them, then its hog section (F7 rows):
#      f7-person (reference with the F7 hog, fixtures-t12b/f7-person.scn; R396 item 4), qs-f0f2 and qs-f1f2
#      (quit_after_speed on fixtures/f0.scn and fixtures/f1.scn with F2 at tick 250: R403 item 1 (c)). A controller's
#      own output is not printed (R50 Q16);
#   5. exactly one "=== CRASHLAB DONE rc=N" (0 when every row's runner exited 0, else 1), then `shutdown`, which
#      QEMU's -no-reboot turns into QEMU exiting.

D=/data/crashlab
PROFILE=$(cat "$D/profile" 2>/dev/null)
[ -n "$PROFILE" ] || PROFILE=missing
# label:controller:scenario:extra (extra: none, F2, F3 for --fault <F> --at-tick 250, or hog for --hog bin/hog)
ROWS="f7-person:reference:fixtures-t12b/f7-person.scn:hog qs-f0f2:quit_after_speed:fixtures/f0.scn:F2
qs-f1f2:quit_after_speed:fixtures/f1.scn:F2"

echo "=== CRASHLAB BEGIN env"
echo "uname -a: $(uname -a)"
echo "profile: $PROFILE (T-12b block C2 scratch image)"
echo "kernel (pid 1, from pidin -p 1 arg):"
pidin -p 1 arg
echo "procnto files in /proc/boot:"
ls /proc/boot | grep procnto
echo "pidin info:"
pidin info
echo "secpolgenerate: $([ -e /dev/secpolgenerate/policy ] && echo present || echo absent)"
echo "t12bc2 rows:"
for r in $ROWS; do echo "$r"; done
echo "=== CRASHLAB END env rc=0"

for f in "$D"/bin/* "$D"/fixtures-t12b/* "$D"/fixtures/f0.scn "$D"/fixtures/f1.scn "$D"/fixtures/f2.scn \
         "$D"/fixtures/f3.scn "$D"/fixtures/f5.scn; do
    [ -f "$f" ] || continue
    n=${f#"$D"/}
    sz=$(wc -c < "$f")
    sz=$((sz))
    echo "=== CRASHLAB DUMP BEGIN $n $sz"
    od -An -tx1 -v "$f"
    echo "=== CRASHLAB DUMP END $n"
done

echo "=== CRASHLAB BEGIN sshd_disable"
pids="$(slay -p sshd 2>/dev/null | tr '\n' ' ')"
echo "sshd pids: ${pids:-none}"
echo "=== CRASHLAB END sshd_disable rc=0"

rc=0
for r in $ROWS; do
    L=${r%%:*}
    rest=${r#*:}
    CTL=${rest%%:*}
    rest=${rest#*:}
    SCN=${rest%%:*}
    X=${rest#*:}
    case "$X" in
        none) set -- ;;
        F2 | F3) set -- --fault "$X" --at-tick 250 ;;
        hog) set -- --hog "$D/bin/hog" ;;
        *) echo "t12bc2: unknown extra $X for row $L"; set -- ;;
    esac
    echo "=== CRASHLAB BEGIN t12bc2_row $L"
    echo "row=$L controller=$CTL scenario=$SCN extra=$X"
    "$D/bin/runner" --simd "$D/bin/simd" --controller "$D/bin/$CTL" --scenario "$D/$SCN" --label "$L" \
        --out "$D/out" "$@" > "$D/out/runner.$L.trace"
    r_rc=$?
    [ "$r_rc" -eq 0 ] || rc=1
    echo "=== CRASHLAB END t12bc2_row $L rc=$r_rc"
    for f in "$D/out/runner.$L.trace" "$D/out/simd.$L.trace"; do
        [ -f "$f" ] && cat "$f"
    done
    if [ "$X" = hog ]; then
        echo "=== CRASHLAB BEGIN hog.$L"
        [ -f "$D/out/hog.$L.txt" ] && cat "$D/out/hog.$L.txt"
        echo "=== CRASHLAB END hog.$L rc=0"
    fi
done

echo "=== CRASHLAB DONE rc=$rc"
shutdown
