#!/bin/sh
# t11b_autorun.sh: throwaway, not product code (T-11b step 5; docs/evidence/T-11b/plan.md section 6, "The block").
# Staged as stage/autorun.sh in T-11b's block image only (docs/evidence/T-11b/build-t11b.sh), so the image's
# post_startup runs it as /data/crashlab/autorun.sh, as root, once at the end of boot (target/image/post_start.custom),
# in place of the lab's target/image/autorun.sh. It is T-11's docs/evidence/T-11/t11_autorun.sh with T-11b's rows,
# fixtures and markers (t11b_row, t11b_mem), and without T-11's long row; it runs each row with the runner directly,
# as lab_test starts it (runner's stdout to out/runner.<L>.trace; simd's own section in out/simd.<L>.trace):
#   1. the "env" section, with secpolgenerate's presence (this image enforces the policy) and the row list;
#   2. an od dump of every file in bin/ and of each scenario the rows read (fixtures-t11b/*, fixtures/s1.scn), for
#      the readout to check against the build record and the committed files;
#   3. the lab's sshd_disable section;
#   4. the rows, each "=== CRASHLAB BEGIN t11b_row <L>" ... "=== CRASHLAB END t11b_row <L> rc=<the runner's exit>",
#      then its runner and simd sections (cat), as the lab case prints them: a-ref1 (reference, b-1d.scn), a-ref2
#      (reference, b-2d.scn), a-lb (logblock, b-1d.scn), p-5 (contract_probe, b-2d.scn), flood (reject_probe,
#      b-flood.scn), c-4 (reference, fixtures/s1.scn). A controller's own output is not printed (R50 Q16), except the
#      two probes', whose lines the readout compares with the REJECT lines (plan section 6): an od dump of
#      out/controller.<L>.txt (as T-11's contract_probe rows);
#   5. during flood (its runner started in the background, as T-11's long row; every other row's in the foreground),
#      every second while its runner runs: simd's pid from pidin's process list of the runner's family
#      (`pidin -P <the runner's pid> -F "%a %n"`, printed raw), then `pidin -p <simd's pid> mem`, raw, in the
#      "t11b_mem flood" section (plan section 6: simd's memory, information only; the REJECT buffer is full there);
#   6. exactly one "=== CRASHLAB DONE rc=N" (0 when every row's runner exited 0, else 1), then `shutdown`, which
#      QEMU's -no-reboot turns into QEMU exiting.

D=/data/crashlab
PROFILE=$(cat "$D/profile" 2>/dev/null)
[ -n "$PROFILE" ] || PROFILE=missing
ROWS="a-ref1:reference:fixtures-t11b/b-1d.scn a-ref2:reference:fixtures-t11b/b-2d.scn
a-lb:logblock:fixtures-t11b/b-1d.scn p-5:contract_probe:fixtures-t11b/b-2d.scn
flood:reject_probe:fixtures-t11b/b-flood.scn c-4:reference:fixtures/s1.scn"

echo "=== CRASHLAB BEGIN env"
echo "uname -a: $(uname -a)"
echo "profile: $PROFILE (T-11b block scratch image)"
echo "kernel (pid 1, from pidin -p 1 arg):"
pidin -p 1 arg
echo "procnto files in /proc/boot:"
ls /proc/boot | grep procnto
echo "pidin info:"
pidin info
echo "secpolgenerate: $([ -e /dev/secpolgenerate/policy ] && echo present || echo absent)"
echo "t11b rows:"
for r in $ROWS; do echo "$r"; done
echo "=== CRASHLAB END env rc=0"

for f in "$D"/bin/* "$D"/fixtures-t11b/* "$D"/fixtures/s1.scn; do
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
    SCN=${rest#*:}
    echo "=== CRASHLAB BEGIN t11b_row $L"
    echo "row=$L controller=$CTL scenario=$SCN"
    if [ "$L" != flood ]; then
        "$D/bin/runner" --simd "$D/bin/simd" --controller "$D/bin/$CTL" --scenario "$D/$SCN" --label "$L" \
            --out "$D/out" > "$D/out/runner.$L.trace"
        r_rc=$?
    else
        "$D/bin/runner" --simd "$D/bin/simd" --controller "$D/bin/$CTL" --scenario "$D/$SCN" --label "$L" \
            --out "$D/out" > "$D/out/runner.$L.trace" &
        rpid=$!
        echo "=== CRASHLAB BEGIN t11b_mem $L"
        echo "runner_pid=$rpid"
        n=0
        while kill -0 "$rpid" 2>/dev/null; do
            n=$((n + 1))
            echo "--- sample $n pidin -P $rpid -F %a %n"
            pidin -P "$rpid" -F "%a %n" > "$D/out/t11b_ps.txt" 2>&1
            cat "$D/out/t11b_ps.txt"
            spid=$(awk '$2 ~ /simd$/ {print $1; exit}' "$D/out/t11b_ps.txt")
            case "$spid" in
                '' | *[!0-9]*) echo "--- sample $n simd_pid=none" ;;
                *) echo "--- sample $n pidin -p $spid mem"; pidin -p "$spid" mem ;;
            esac
            sleep 1
        done
        echo "=== CRASHLAB END t11b_mem $L rc=0"
        wait "$rpid"
        r_rc=$?
    fi
    echo "=== CRASHLAB END t11b_row $L rc=$r_rc"
    [ "$r_rc" -eq 0 ] || rc=1
    for f in "$D/out/runner.$L.trace" "$D/out/simd.$L.trace"; do
        [ -f "$f" ] && cat "$f"
    done
    case "$CTL" in
        contract_probe | reject_probe)
            f=$D/out/controller.$L.txt
            if [ -f "$f" ]; then
                sz=$(wc -c < "$f")
                sz=$((sz))
                echo "=== CRASHLAB DUMP BEGIN out/controller.$L.txt $sz"
                od -An -tx1 -v "$f"
                echo "=== CRASHLAB DUMP END out/controller.$L.txt"
            fi
            ;;
    esac
done

echo "=== CRASHLAB DONE rc=$rc"
shutdown
