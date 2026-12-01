#!/bin/sh
# t07_autorun.sh: throwaway, not product code (T-07 stop 1; card scope 7; plan section 3 with R329). Staged as
# stage/autorun.sh in T-07's three scratch images only (docs/evidence/T-07/build-t07.sh), so the image's post_startup
# runs it as /data/crashlab/autorun.sh, as root, once at the end of boot (target/image/post_start.custom), in place of
# the lab's target/image/autorun.sh. It is the lab's `matrix` case, in the same order and with the same markers, with
# T-07's rows after lab_test:
#   1. the "env" section, with the image's name and its row list (/data/crashlab/t07/image, /data/crashlab/t07/rows.txt);
#   2. an od dump of every file in bin/ (the readout checks each against the build record; hog and t07_rows included);
#   3. the "t07_pidin" section: `pidin` (every process and thread with its priority, plan Q-P5, data only);
#   4. the lab's sshd_disable section; in the normal image only (/data/crashlab/t07/run-matrix holds "yes"), lab_test
#      --matrix <the staged controller> with ktrace-rows none (M1-M5 in the new form), and its trace files, as the lab
#      case prints them;
#   5. bin/t07_rows with the staged row list (its own section, then each row's runner, simd and hog sections and its
#      t07_dumptime section);
#   6. the kernel-trace dumps t07_rows left in /dev/shmem, as the lab case prints them;
#   7. exactly one "=== CRASHLAB DONE rc=N" (lab_test's rc or t07_rows', the larger), then `shutdown`, which QEMU's
#      -no-reboot turns into QEMU exiting.
# The policy-generation branch is kept as the lab has it (these images are built with the enforcing policy).

D=/data/crashlab
PROFILE=$(cat "$D/profile" 2>/dev/null)
[ -n "$PROFILE" ] || PROFILE=missing
IMAGE=$(cat "$D/t07/image" 2>/dev/null)

echo "=== CRASHLAB BEGIN env"
echo "uname -a: $(uname -a)"
echo "profile: $PROFILE (T-07 scratch image ${IMAGE:-missing})"
echo "kernel (pid 1, from pidin -p 1 arg):"
pidin -p 1 arg
echo "procnto files in /proc/boot:"
ls /proc/boot | grep procnto
echo "pidin info:"
pidin info
echo "t07 rows:"
cat "$D/t07/rows.txt" 2>/dev/null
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

echo "=== CRASHLAB BEGIN t07_pidin"
pidin
echo "=== CRASHLAB END t07_pidin rc=0"

rc=0
echo "=== CRASHLAB BEGIN sshd_disable"
pids="$(slay -p sshd 2>/dev/null | tr '\n' ' ')"
echo "sshd pids: ${pids:-none}"
echo "=== CRASHLAB END sshd_disable rc=0"
if [ -e /dev/secpolgenerate/policy ]; then
    export LAB_POLICY_GEN=1
fi
if [ "$(cat "$D/t07/run-matrix" 2>/dev/null)" = yes ]; then
    ctl=$(cat "$D/matrix-ctl" 2>/dev/null)
    echo "=== CRASHLAB BEGIN lab_test"
    "$D/bin/lab_test" "$D/bin" "$D/fixtures" "$D/out" "$D/ktrace-rows" --matrix "$ctl"
    rc=$?
    echo "=== CRASHLAB END lab_test rc=$rc"
    for f in "$D"/out/*.trace; do
        [ -f "$f" ] && cat "$f"
    done
fi

"$D/bin/t07_rows" "$D/t07/rows.txt"
rr=$?
[ "$rr" -gt "$rc" ] && rc=$rr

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
