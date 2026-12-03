#!/bin/sh
# f8_autorun.sh: throwaway, not product code (T-07b stop 3b; card scope 4; stop-3-design.md section (g) with R346).
# Staged as stage/autorun.sh in stop 3b's two scratch images only (docs/evidence/T-07b/build-t07b.sh), so the image's
# post_startup runs it as /data/crashlab/autorun.sh, as root, once at the end of boot (target/image/post_start.custom),
# in place of the lab's target/image/autorun.sh. It is T-07's docs/evidence/T-07/scratch/t07_autorun.sh, in the same
# order and with the same markers, with stop 3b's rows after lab_test and E3's env line and dumps
# (docs/evidence/T-07b/e3/e3_autorun.sh):
#   1. the "env" section, with the image's name, whether secpolgenerate is there (a policy-learning image has it; these
#      images enforce the policy) and its row list (/data/crashlab/f8/image, /data/crashlab/f8/rows.txt);
#   2. an od dump of every file in bin/ and ham/, of ham.conf and of every file in f8/ (the readout checks them against
#      the build record, the manifest and the committed files; f8_rows, ham_setup, ham_launch, HAM's three files and the
#      HAM configuration included);
#   3. the "t07b_pidin" section: `pidin` (every process and thread with its priority, before HAM starts; data only);
#   4. the lab's sshd_disable section; in the normal image only (/data/crashlab/f8/run-matrix holds "yes"), lab_test
#      --matrix <the staged controller> with ktrace-rows none (M1-M5 in the new form), and its trace files, as the lab
#      case prints them; HAM is not running then (R346 Q-D1);
#   5. bin/f8_rows with the staged row list (ham_setup start, the rows, ham_setup stop, then its sections);
#   6. the kernel-trace dumps f8_rows left in /dev/shmem, as the lab case prints them;
#   7. exactly one "=== CRASHLAB DONE rc=N" (lab_test's rc or f8_rows', the larger), then `shutdown`, which QEMU's
#      -no-reboot turns into QEMU exiting.
# The policy-generation branch is kept as the lab has it (these images are built with the enforcing policy).

D=/data/crashlab
PROFILE=$(cat "$D/profile" 2>/dev/null)
[ -n "$PROFILE" ] || PROFILE=missing
IMAGE=$(cat "$D/f8/image" 2>/dev/null)

echo "=== CRASHLAB BEGIN env"
echo "uname -a: $(uname -a)"
echo "profile: $PROFILE (T-07b scratch image ${IMAGE:-missing})"
echo "kernel (pid 1, from pidin -p 1 arg):"
pidin -p 1 arg
echo "procnto files in /proc/boot:"
ls /proc/boot | grep procnto
echo "pidin info:"
pidin info
echo "secpolgenerate: $([ -e /dev/secpolgenerate/policy ] && echo present || echo absent)"
echo "f8 rows:"
cat "$D/f8/rows.txt" 2>/dev/null
echo "=== CRASHLAB END env rc=0"

for f in "$D"/bin/* "$D"/ham/* "$D"/ham.conf "$D"/f8/*; do
    [ -f "$f" ] || continue
    n=${f#"$D"/}
    sz=$(wc -c < "$f")
    sz=$((sz))
    echo "=== CRASHLAB DUMP BEGIN $n $sz"
    od -An -tx1 -v "$f"
    echo "=== CRASHLAB DUMP END $n"
done

echo "=== CRASHLAB BEGIN t07b_pidin"
pidin
echo "=== CRASHLAB END t07b_pidin rc=0"

rc=0
echo "=== CRASHLAB BEGIN sshd_disable"
pids="$(slay -p sshd 2>/dev/null | tr '\n' ' ')"
echo "sshd pids: ${pids:-none}"
echo "=== CRASHLAB END sshd_disable rc=0"
if [ -e /dev/secpolgenerate/policy ]; then
    export LAB_POLICY_GEN=1
fi
if [ "$(cat "$D/f8/run-matrix" 2>/dev/null)" = yes ]; then
    ctl=$(cat "$D/matrix-ctl" 2>/dev/null)
    echo "=== CRASHLAB BEGIN lab_test"
    "$D/bin/lab_test" "$D/bin" "$D/fixtures" "$D/out" "$D/ktrace-rows" --matrix "$ctl"
    rc=$?
    echo "=== CRASHLAB END lab_test rc=$rc"
    for f in "$D"/out/*.trace; do
        [ -f "$f" ] && cat "$f"
    done
fi

"$D/bin/f8_rows" "$D/f8/rows.txt"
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
