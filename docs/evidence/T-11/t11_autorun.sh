#!/bin/sh
# t11_autorun.sh: throwaway, not product code (T-11 step 4; docs/evidence/T-11/plan.md Q-P7, R366 items 7 and 12,
# R369 item 1). Staged as stage/autorun.sh in the 2D block's scratch image only (docs/evidence/T-11/build-t11.sh), so
# the image's post_startup runs it as /data/crashlab/autorun.sh, as root, once at the end of boot
# (target/image/post_start.custom), in place of the lab's target/image/autorun.sh. It keeps the lab autorun's order
# and markers (T-07b's docs/evidence/T-07b/stop3/f8_autorun.sh did the same) and runs the 2D block's rows with the
# runner directly, as lab_test starts it (runner's stdout to out/runner.<L>.trace; simd's own section in
# out/simd.<L>.trace):
#   1. the "env" section, with secpolgenerate's presence (this image enforces the policy) and the row list;
#   2. an od dump of every file in bin/ and of each scenario the rows read (fixtures2d/*, fixtures-t11/*,
#      fixtures/s1.scn), for the readout to check against the build record and the committed files;
#   3. the lab's sshd_disable section;
#   4. the rows, each "=== CRASHLAB BEGIN t11_row <L>" ... "=== CRASHLAB END t11_row <L> rc=<the runner's exit>",
#      then its runner and simd sections (cat), as the lab case prints them: a-ref, a-stp, c-ref, c-stp, t-ref, t-stp
#      (fixtures2d's d-aisle, d-contact and d-turn with reference and with steer_probe), p-2d, p-1d5, p-4
#      (contract_probe on fixtures2d/d-aisle.scn, fixtures-t11/v5-1d.scn and fixtures/s1.scn), then long
#      (fixtures-t11/d-long.scn with reference). A controller's own output is not printed (R50 Q16), except
#      contract_probe's, whose lines are R366 item 7's evidence: an od dump of out/controller.<L>.txt (as the
#      boundary_probe's report is the documented exception, docs/trace-format.md);
#   5. during long, every 5 s while its runner runs (plan.md, "The measurement"): simd's pid from the runner's
#      background start ($!) and pidin's process list (`pidin -P <the runner's pid> -F "%a %n"`, the runner's family,
#      printed raw), then `pidin -p <simd's pid> mem`, raw, in the "t11_mem long" section (R366 item 12: the figure is
#      read from this output after the run, or reported as not measured);
#   6. long's simd section printed between two mono_ns lines (bin/mono_ns: the guest's CLOCK_MONOTONIC in ns), with
#      the trace file's size before them: the guest's dump time, in emulation;
#   7. exactly one "=== CRASHLAB DONE rc=N" (0 when every row's runner exited 0, else 1), then `shutdown`, which
#      QEMU's -no-reboot turns into QEMU exiting.

D=/data/crashlab
PROFILE=$(cat "$D/profile" 2>/dev/null)
[ -n "$PROFILE" ] || PROFILE=missing
ROWS="a-ref:reference:fixtures2d/d-aisle.scn a-stp:steer_probe:fixtures2d/d-aisle.scn
c-ref:reference:fixtures2d/d-contact.scn c-stp:steer_probe:fixtures2d/d-contact.scn
t-ref:reference:fixtures2d/d-turn.scn t-stp:steer_probe:fixtures2d/d-turn.scn
p-2d:contract_probe:fixtures2d/d-aisle.scn p-1d5:contract_probe:fixtures-t11/v5-1d.scn
p-4:contract_probe:fixtures/s1.scn"

echo "=== CRASHLAB BEGIN env"
echo "uname -a: $(uname -a)"
echo "profile: $PROFILE (T-11 2D block scratch image)"
echo "kernel (pid 1, from pidin -p 1 arg):"
pidin -p 1 arg
echo "procnto files in /proc/boot:"
ls /proc/boot | grep procnto
echo "pidin info:"
pidin info
echo "secpolgenerate: $([ -e /dev/secpolgenerate/policy ] && echo present || echo absent)"
echo "t11 rows:"
for r in $ROWS; do echo "$r"; done
echo "long:reference:fixtures-t11/d-long.scn"
echo "=== CRASHLAB END env rc=0"

for f in "$D"/bin/* "$D"/fixtures2d/* "$D"/fixtures-t11/* "$D"/fixtures/s1.scn; do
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
    echo "=== CRASHLAB BEGIN t11_row $L"
    echo "row=$L controller=$CTL scenario=$SCN"
    "$D/bin/runner" --simd "$D/bin/simd" --controller "$D/bin/$CTL" --scenario "$D/$SCN" --label "$L" \
        --out "$D/out" > "$D/out/runner.$L.trace"
    r_rc=$?
    echo "=== CRASHLAB END t11_row $L rc=$r_rc"
    [ "$r_rc" -eq 0 ] || rc=1
    for f in "$D/out/runner.$L.trace" "$D/out/simd.$L.trace"; do
        [ -f "$f" ] && cat "$f"
    done
    if [ "$CTL" = contract_probe ] && [ -f "$D/out/controller.$L.txt" ]; then
        f=$D/out/controller.$L.txt
        sz=$(wc -c < "$f")
        sz=$((sz))
        echo "=== CRASHLAB DUMP BEGIN out/controller.$L.txt $sz"
        od -An -tx1 -v "$f"
        echo "=== CRASHLAB DUMP END out/controller.$L.txt"
    fi
done

L=long
echo "=== CRASHLAB BEGIN t11_row $L"
echo "row=$L controller=reference scenario=fixtures-t11/d-long.scn"
"$D/bin/runner" --simd "$D/bin/simd" --controller "$D/bin/reference" --scenario "$D/fixtures-t11/d-long.scn" \
    --label "$L" --out "$D/out" > "$D/out/runner.$L.trace" &
rpid=$!
echo "=== CRASHLAB BEGIN t11_mem $L"
echo "runner_pid=$rpid"
n=0
while kill -0 "$rpid" 2>/dev/null; do
    n=$((n + 1))
    echo "--- sample $n pidin -P $rpid -F %a %n"
    pidin -P "$rpid" -F "%a %n" > "$D/out/t11_ps.txt" 2>&1
    cat "$D/out/t11_ps.txt"
    spid=$(awk '$2 ~ /simd$/ {print $1; exit}' "$D/out/t11_ps.txt")
    case "$spid" in
        '' | *[!0-9]*) echo "--- sample $n simd_pid=none" ;;
        *) echo "--- sample $n pidin -p $spid mem"; pidin -p "$spid" mem ;;
    esac
    sleep 5
done
echo "=== CRASHLAB END t11_mem $L rc=0"
wait "$rpid"
r_rc=$?
echo "=== CRASHLAB END t11_row $L rc=$r_rc"
[ "$r_rc" -eq 0 ] || rc=1
[ -f "$D/out/runner.$L.trace" ] && cat "$D/out/runner.$L.trace"
f=$D/out/simd.$L.trace
if [ -f "$f" ]; then
    sz=$(wc -c < "$f")
    echo "t11_dump trace=simd.$L.trace bytes=$((sz))"
    "$D/bin/mono_ns"
    cat "$f"
    "$D/bin/mono_ns"
fi

echo "=== CRASHLAB DONE rc=$rc"
shutdown
