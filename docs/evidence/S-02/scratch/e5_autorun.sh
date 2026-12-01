#!/bin/sh
# e5_autorun.sh: throwaway, not product code (S-02 E5, R186; docs/evidence/S-02/plan.md section 3, "E5"; R255; R299
# Q7 and Q8). Staged as stage/autorun.sh in stop Q4b's four scratch images only (docs/evidence/S-02/q4b/build-q4b.sh),
# so the image's post_startup runs it as /data/crashlab/autorun.sh, as root, once at the end of boot
# (target/image/post_start.custom), in place of the lab's target/image/autorun.sh. It is the lab's `matrix` case
# (target/image/autorun.sh), in the same order and with the same markers, with E5's hog around lab_test:
#   1. the "env" section, with one data line more: the staged hog arguments (/data/crashlab/e5-hog);
#   2. an od dump of every file in bin/ (the readout checks each against the build record; e5_hog is one of them);
#   3. the lab's sshd_disable section; then e5_hog in the background with the staged arguments (its output to a file),
#      and an "e5_hog_start" section once its READY line is there (at most 10 s, else "ready: no");
#   4. lab_test --matrix <the staged controller> with the staged ktrace-rows (`none` in these images), as the lab
#      case runs it;
#   5. SIGTERM to e5_hog, at most 10 s for its END line (then SIGKILL, recorded), its output file as it is between
#      "e5_hog" markers, and an "e5_hog_stop" section with how it ended and its exit status;
#   6. the trace files and kernel-trace dumps lab_test left, as the lab case prints them;
#   7. exactly one "=== CRASHLAB DONE rc=N" (lab_test's rc), then `shutdown`, which QEMU's -no-reboot turns into QEMU
#      exiting.
# The policy-generation branch of the lab case (/dev/secpolgenerate present) is kept as the lab has it (it makes
# lab_test print no TEST line, so such a run is never evidence); these images are built --secpol=secure.

D=/data/crashlab
O=/dev/shmem
PROFILE=$(cat "$D/profile" 2>/dev/null)
[ -n "$PROFILE" ] || PROFILE=missing
HOGARGS=$(cat "$D/e5-hog" 2>/dev/null)

echo "=== CRASHLAB BEGIN env"
echo "uname -a: $(uname -a)"
echo "profile: $PROFILE (E5 scratch image, hog)"
echo "e5-hog: ${HOGARGS:-missing}"
echo "kernel (pid 1, from pidin -p 1 arg):"
pidin -p 1 arg
echo "procnto files in /proc/boot:"
ls /proc/boot | grep procnto
echo "pidin info:"
pidin info
echo "=== CRASHLAB END env rc=0"

for f in "$D"/bin/*; do
    [ -f "$f" ] || continue
    n=${f##*/}
    sz=$(wc -c < "$f")
    sz=$((sz))
    echo "=== CRASHLAB DUMP BEGIN $n $sz"
    od -An -tx1 -v "$f"
    echo "=== CRASHLAB DUMP END $n"
done

rc=0
echo "=== CRASHLAB BEGIN sshd_disable"
pids="$(slay -p sshd 2>/dev/null | tr '\n' ' ')"
echo "sshd pids: ${pids:-none}"
echo "=== CRASHLAB END sshd_disable rc=0"
if [ -e /dev/secpolgenerate/policy ]; then
    export LAB_POLICY_GEN=1
fi

# 3. the hog (word splitting of HOGARGS is meant: the staged line holds options and values without spaces)
echo "=== CRASHLAB BEGIN e5_hog_start"
"$D/bin/e5_hog" $HOGARGS > "$O/e5_hog.txt" 2>&1 &
hogpid=$!
ready=no
i=0
while [ $i -lt 10 ]; do
    if grep -q '^E5HOG READY ' "$O/e5_hog.txt" 2>/dev/null; then
        ready=yes
        break
    fi
    sleep 1
    i=$((i + 1))
done
echo "hog pid: $hogpid"
echo "ready: $ready (after ${i} s)"
echo "=== CRASHLAB END e5_hog_start rc=0"

# 4. lab_test, as the lab's matrix case runs it
ctl=$(cat "$D/matrix-ctl" 2>/dev/null)
echo "=== CRASHLAB BEGIN lab_test"
"$D/bin/lab_test" "$D/bin" "$D/fixtures" "$D/out" "$D/ktrace-rows" --matrix "$ctl"
rc=$?
echo "=== CRASHLAB END lab_test rc=$rc"

# 5. stop the hog and print its output
kill -TERM "$hogpid" 2>/dev/null
how=term
i=0
while [ $i -lt 10 ]; do
    if grep -q '^E5HOG END ' "$O/e5_hog.txt" 2>/dev/null; then
        break
    fi
    sleep 1
    i=$((i + 1))
done
if ! grep -q '^E5HOG END ' "$O/e5_hog.txt" 2>/dev/null; then
    kill -KILL "$hogpid" 2>/dev/null
    how=kill
fi
wait "$hogpid"
hogrc=$?
echo "=== CRASHLAB BEGIN e5_hog"
cat "$O/e5_hog.txt"
echo "=== CRASHLAB END e5_hog rc=0"
echo "=== CRASHLAB BEGIN e5_hog_stop"
echo "stopped by: $how (END line waited ${i} s)"
echo "exit status: $hogrc"
echo "=== CRASHLAB END e5_hog_stop rc=0"

# 6. the records lab_test left, as the lab case prints them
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

echo "=== CRASHLAB DONE rc=$rc"
shutdown
