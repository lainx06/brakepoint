#!/bin/sh
# t12b_c_autorun.sh: throwaway, not product code (T-12b step 14; docs/evidence/T-12b/plan.md section 7, "Block C", with
# R401 items 1 and 2). Staged as stage/autorun.sh in block C's image only (docs/evidence/T-12b/build-t12b-c.sh), so the
# image's post_startup runs it as /data/crashlab/autorun.sh, as root, once at the end of boot
# (target/image/post_start.custom), in place of the lab's target/image/autorun.sh. It is T-11b's
# docs/evidence/T-11b/t11b_autorun.sh with block C's rows, fixtures and markers (t12bc_row, t12bc_cut), without its
# memory samples and probe dumps; it runs each row with the runner directly, as lab_test starts it (runner's stdout to
# out/runner.<L>.trace; simd's own section in out/simd.<L>.trace):
#   1. the "env" section, with secpolgenerate's presence (this image enforces the policy) and the row list;
#   2. an od dump of every file in bin/ and of each scenario the rows read (fixtures-t12b/*, fixtures/f0, f1, f2, f3 and
#      f5.scn), for the readout to check against the build record and the committed files;
#   3. the lab's sshd_disable section;
#   4. the rows of plan section 4's target table, each "=== CRASHLAB BEGIN t12bc_row <L>" ... "=== CRASHLAB END
#      t12bc_row <L> rc=<the runner's exit>", then its runner and simd sections (cat), as the lab case prints them:
#      ss-f0, ss-f1, ss-f2 (standstill; f2 with F2 at tick 250), qs-f0, qs-f1, qs-f2, qs-f3, qs-2d (quit_after_speed;
#      f2 with F2 and f3 with F3 at tick 250), lb-d0, lb-d30, lb-d60, lb-d100 (logblock on the four log-delay files),
#      c7-whole (logblock, fixtures/f5.scn), c7-cut (the same, its capture interrupted) and f7-person (reference with
#      the hog, R396 item 4). A controller's own output is not printed (R50 Q16);
#   5. c7-cut (Q-C2 (a), R401 item 2: a scratch step outside the product): its runner starts in the background; 3 s
#      later, while the runner still runs, simd is killed (slay -9 -f simd: SIGKILL, so no handler runs and its section has
#      no SUMMARY; -f, never a prompt), in a "t12bc_cut c7-cut" section that prints the runner's pid, whether it still ran, and slay's exit
#      status; then the runner is waited for. Every other row's runner runs in the foreground;
#   6. exactly one "=== CRASHLAB DONE rc=N" (0 when every row's runner but c7-cut's exited 0, else 1; c7-cut's runner
#      is expected to fail, its exit printed in its row's END line), then `shutdown`, which QEMU's -no-reboot turns
#      into QEMU exiting.

D=/data/crashlab
PROFILE=$(cat "$D/profile" 2>/dev/null)
[ -n "$PROFILE" ] || PROFILE=missing
# label:controller:scenario:extra (extra: none, F2, F3 for --fault <F> --at-tick 250, or hog for --hog bin/hog)
ROWS="ss-f0:standstill:fixtures/f0.scn:none ss-f1:standstill:fixtures/f1.scn:none
ss-f2:standstill:fixtures/f2.scn:F2 qs-f0:quit_after_speed:fixtures/f0.scn:none
qs-f1:quit_after_speed:fixtures/f1.scn:none qs-f2:quit_after_speed:fixtures/f2.scn:F2
qs-f3:quit_after_speed:fixtures/f3.scn:F3 qs-2d:quit_after_speed:fixtures-t12b/qs-2d.scn:none
lb-d0:logblock:fixtures-t12b/lb-d0.scn:none lb-d30:logblock:fixtures-t12b/lb-d30.scn:none
lb-d60:logblock:fixtures-t12b/lb-d60.scn:none lb-d100:logblock:fixtures-t12b/lb-d100.scn:none
c7-whole:logblock:fixtures/f5.scn:none c7-cut:logblock:fixtures/f5.scn:none
f7-person:reference:fixtures-t12b/f7-person.scn:hog"

echo "=== CRASHLAB BEGIN env"
echo "uname -a: $(uname -a)"
echo "profile: $PROFILE (T-12b block C scratch image)"
echo "kernel (pid 1, from pidin -p 1 arg):"
pidin -p 1 arg
echo "procnto files in /proc/boot:"
ls /proc/boot | grep procnto
echo "pidin info:"
pidin info
echo "secpolgenerate: $([ -e /dev/secpolgenerate/policy ] && echo present || echo absent)"
echo "t12bc rows:"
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
        *) echo "t12bc: unknown extra $X for row $L"; set -- ;;
    esac
    echo "=== CRASHLAB BEGIN t12bc_row $L"
    echo "row=$L controller=$CTL scenario=$SCN extra=$X"
    if [ "$L" != c7-cut ]; then
        "$D/bin/runner" --simd "$D/bin/simd" --controller "$D/bin/$CTL" --scenario "$D/$SCN" --label "$L" \
            --out "$D/out" "$@" > "$D/out/runner.$L.trace"
        r_rc=$?
        [ "$r_rc" -eq 0 ] || rc=1
    else
        "$D/bin/runner" --simd "$D/bin/simd" --controller "$D/bin/$CTL" --scenario "$D/$SCN" --label "$L" \
            --out "$D/out" "$@" > "$D/out/runner.$L.trace" &
        rpid=$!
        sleep 3
        echo "=== CRASHLAB BEGIN t12bc_cut $L"
        echo "runner_pid=$rpid"
        if kill -0 "$rpid" 2>/dev/null; then
            echo "runner_running=1"
            slay -9 -f simd
            echo "slay_rc=$?"
        else
            echo "runner_running=0"
        fi
        echo "=== CRASHLAB END t12bc_cut $L rc=0"
        wait "$rpid"
        r_rc=$?
    fi
    echo "=== CRASHLAB END t12bc_row $L rc=$r_rc"
    for f in "$D/out/runner.$L.trace" "$D/out/simd.$L.trace"; do
        [ -f "$f" ] && cat "$f"
    done
done

echo "=== CRASHLAB DONE rc=$rc"
shutdown
