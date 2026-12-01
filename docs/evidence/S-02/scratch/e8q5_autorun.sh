#!/bin/sh
# e8q5_autorun.sh: throwaway, not product code (S-02 E8, R186; R314 Q-Q4a-6: E8's policy-generation stop, Q5).
# It is docs/evidence/S-02/scratch/e8_autorun.sh (ebde21b) with two changes only: (a) the monitor starts as the scratch
# policy copy's one added type, `on -T e8mon_t` (and the e8_start section prints, as data, the pid the monitor prints
# of itself; that pid is the one signalled, as `on` may or may not keep its own pid for the command: UNVERIFIED);
# (b) after the monitor's end, when /dev/secpolgenerate/policy exists (the learning image, --secpol=open), the three
# files of /dev/secpolgenerate are printed in their own sections, as target/image/autorun.sh's secpol case prints two
# of them. In the enforcing images (--secpol=secure) branch (b) is not taken (the env line records it).
# Staged as stage/autorun.sh in stop Q5's scratch images only (docs/evidence/S-02/q5/build-q5a.sh: e8l, the learning
# image; docs/evidence/S-02/q5/build-q5b.sh: e8a and e8b, the enforcing images), so the image's
# post_startup runs it as /data/crashlab/autorun.sh, as root, once at the end of boot (target/image/post_start.custom),
# in place of the lab's target/image/autorun.sh. It is the lab's `lab` case (target/image/autorun.sh), in the same
# order and with the same markers, with E8's monitor around lab_test:
#   1. the "env" section, with three data lines more: the staged ktrace-rows, whether /dev/secpolgenerate is there,
#      and an ls of the two boot libraries libsecpolev needs;
#   2. an od dump of every file in bin/ and lib/ (the readout checks each against the build record);
#   3. e8_monitor in the background (its output to a file), and an "e8_start" section once its init line is there
#      (at most 10 s); then the lab's sshd_disable section, lab_test with the staged ktrace-rows, the trace files and
#      kernel-trace dumps lab_test left, as the lab case prints them;
#   4. SIGTERM to e8_monitor (unless its END line is there already), at most 30 s for that line (then SIGKILL,
#      recorded), its output file as it is (it prints its own complete section), and an "e8_run" section with its
#      exit status, how it ended and its stderr;
#   5. exactly one "=== CRASHLAB DONE rc=N" (lab_test's rc), then `shutdown`, which QEMU's -no-reboot turns into QEMU
#      exiting.
# The policy-generation branch of the lab case (/dev/secpolgenerate present) is kept as the lab has it (it makes
# lab_test print no TEST line, so such a run is never evidence); E8's images are built --secpol=secure, so it should
# not be taken (the env line records it).

D=/data/crashlab
O=/dev/shmem

echo "=== CRASHLAB BEGIN env"
echo "uname -a: $(uname -a)"
echo "profile: $(cat "$D/profile" 2>/dev/null) (E8 scratch image)"
echo "kernel (pid 1, from pidin -p 1 arg):"
pidin -p 1 arg
echo "procnto files in /proc/boot:"
ls /proc/boot | grep procnto
echo "pidin info:"
pidin info
echo "e8 ktrace-rows: $(cat "$D/ktrace-rows" 2>/dev/null)"
if [ -e /dev/secpolgenerate/policy ]; then echo "e8 secpolgenerate: present"; else echo "e8 secpolgenerate: absent"; fi
echo "e8 boot libraries: $(ls /proc/boot/libsecpol.so.1 /proc/boot/libgcc_s.so.1 2>&1 | tr '\n' ' ')"
echo "=== CRASHLAB END env rc=0"

for f in "$D"/bin/* "$D"/lib/*; do
    [ -f "$f" ] || continue
    n=${f##*/}
    sz=$(wc -c < "$f")
    sz=$((sz))
    echo "=== CRASHLAB DUMP BEGIN $n $sz"
    od -An -tx1 -v "$f"
    echo "=== CRASHLAB DUMP END $n"
done

# E8: the monitor, before lab_test (64 kernel event buffers of 16 KiB, flushed every 100 ms)
LD_LIBRARY_PATH=$D/lib on -T e8mon_t "$D/bin/e8_monitor" 64 100 > "$O/e8_monitor.txt" 2> "$O/e8_monitor.err" &
mpid=$!
w=0
while [ "$w" -lt 10 ] && ! grep -q '^E8MON init ' "$O/e8_monitor.txt" 2>/dev/null; do
    sleep 1
    w=$((w + 1))
done
echo "=== CRASHLAB BEGIN e8_start"
echo "e8_monitor pid=$mpid waited_s=$w"
opid=$(sed -n 's/^E8MON start pid=\([0-9][0-9]*\) .*/\1/p' "$O/e8_monitor.txt" 2>/dev/null)
echo "e8_monitor own_pid=${opid:-none} launched_as=on -T e8mon_t"
grep '^E8MON ' "$O/e8_monitor.txt" 2>/dev/null
echo "=== CRASHLAB END e8_start rc=0"

# the lab's `lab` case, as target/image/autorun.sh has it (but its policy-generation diagnostics)
echo "=== CRASHLAB BEGIN sshd_disable"
pids="$(slay -p sshd 2>/dev/null | tr '\n' ' ')"
echo "sshd pids: ${pids:-none}"
echo "=== CRASHLAB END sshd_disable rc=0"
if [ -e /dev/secpolgenerate/policy ]; then
    export LAB_POLICY_GEN=1
fi
echo "=== CRASHLAB BEGIN lab_test"
"$D/bin/lab_test" "$D/bin" "$D/fixtures" "$D/out" "$D/ktrace-rows"
rc=$?
echo "=== CRASHLAB END lab_test rc=$rc"
for f in "$D"/out/*.trace; do
    [ -f "$f" ] && cat "$f"
done
for f in /dev/shmem/crashlab.*.kev; do
    [ -f "$f" ] || continue
    n=${f##*/crashlab.}
    n=${n%.kev}
    sz=$(wc -c < "$f")
    sz=$((sz))
    echo "=== CRASHLAB KDUMP BEGIN $n $sz"
    od -An -tx1 -v "$f"
    echo "=== CRASHLAB KDUMP END $n"
done

# E8: the monitor's end. Its own END line in its output file says it has ended its section (kill -0 can't say it: an
# ended child not yet waited for still answers it). Its pid is signalled only while that line is missing, so a
# monitor that ended at init is never signalled.
end_re='^=== CRASHLAB END e8_monitor '
if grep -q "$end_re" "$O/e8_monitor.txt" 2>/dev/null; then
    how=ended_before_term
else
    kill -TERM "${opid:-$mpid}"
    how=term
    k=0
    while [ "$k" -lt 30 ] && ! grep -q "$end_re" "$O/e8_monitor.txt" 2>/dev/null; do
        sleep 1
        k=$((k + 1))
    done
    if ! grep -q "$end_re" "$O/e8_monitor.txt" 2>/dev/null; then
        kill -KILL "${opid:-$mpid}"
        how=killed_after_30s
    fi
fi
wait "$mpid"
mrc=$?
cat "$O/e8_monitor.txt"
echo "=== CRASHLAB BEGIN e8_run"
echo "e8_monitor rc=$mrc how=$how"
while IFS= read -r l; do echo "e8_monitor stderr: $l"; done < "$O/e8_monitor.err"
echo "=== CRASHLAB END e8_run rc=0"

# Q5 (b): the learning image's record of what the policy copy did not grant (open mode only)
if [ -e /dev/secpolgenerate/policy ]; then
    for g in policy errors unused; do
        echo "=== CRASHLAB BEGIN secpol_generated_$g"
        cat "/dev/secpolgenerate/$g"
        echo "=== CRASHLAB END secpol_generated_$g rc=$?"
    done
fi

echo "=== CRASHLAB DONE rc=$rc"
shutdown
