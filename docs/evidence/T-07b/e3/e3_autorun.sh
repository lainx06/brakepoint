#!/bin/sh
# e3_autorun.sh: throwaway, not product code (T-07b stop 1; plan sections 2.1 and 2.5). Staged as stage/autorun.sh in
# E3's scratch images only (docs/evidence/T-07b/build-e3a.sh), so the image's post_startup runs it as
# /data/crashlab/autorun.sh, as root, once at the end of boot (target/image/post_start.custom), in place of the lab's
# target/image/autorun.sh. It is T-07's docs/evidence/T-07/scratch/t07_autorun.sh in form, with E3's steps:
#   1. the "env" section, with the image's name and its row list (/data/crashlab/e3/image, /data/crashlab/e3/rows.txt);
#   2. an od dump of every file in bin/, lib/ and e3/ (the readout checks each against the build record: ham, hamctrl,
#      libham.so.2, e3_rows, e3_launch, the configuration file and the row list included; plan section 2.8);
#   3. the "e3_pidin" section: `pidin` (every process and thread with its priority, data only);
#   4. the lab's sshd_disable section;
#   5. bin/e3_rows with the staged row list and configuration file, LD_LIBRARY_PATH=/data/crashlab/lib for its libham
#      (its own section, then each row's runner, simd, launcher and HAM-state sections, HAM's log, stdio and hamctrl);
#   6. in a policy-generation image only (/dev/secpolgenerate/policy present: block A's e3l), secpolgenerate's record,
#      as the lab's own autorun prints it (sections secpol_generated_policy and secpol_generated_errors);
#   7. exactly one "=== CRASHLAB DONE rc=N" (e3_rows' rc), then `shutdown`, which QEMU's -no-reboot turns into QEMU
#      exiting.
# lab_test does not run in these images.

D=/data/crashlab
PROFILE=$(cat "$D/profile" 2>/dev/null)
[ -n "$PROFILE" ] || PROFILE=missing
IMAGE=$(cat "$D/e3/image" 2>/dev/null)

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
echo "e3 rows:"
cat "$D/e3/rows.txt" 2>/dev/null
echo "=== CRASHLAB END env rc=0"

for f in "$D"/bin/* "$D"/lib/* "$D"/e3/*; do
    [ -f "$f" ] || continue
    n=${f#"$D"/}
    sz=$(wc -c < "$f")
    sz=$((sz))
    echo "=== CRASHLAB DUMP BEGIN $n $sz"
    od -An -tx1 -v "$f"
    echo "=== CRASHLAB DUMP END $n"
done

echo "=== CRASHLAB BEGIN e3_pidin"
pidin
echo "=== CRASHLAB END e3_pidin rc=0"

echo "=== CRASHLAB BEGIN sshd_disable"
pids="$(slay -p sshd 2>/dev/null | tr '\n' ' ')"
echo "sshd pids: ${pids:-none}"
echo "=== CRASHLAB END sshd_disable rc=0"

LD_LIBRARY_PATH=$D/lib "$D/bin/e3_rows" "$D/e3/rows.txt" "$D/e3/e3-ham.conf"
rc=$?

if [ -e /dev/secpolgenerate/policy ]; then
    echo "=== CRASHLAB BEGIN secpol_generated_policy"
    cat /dev/secpolgenerate/policy
    echo "=== CRASHLAB END secpol_generated_policy rc=$?"
    echo "=== CRASHLAB BEGIN secpol_generated_errors"
    cat /dev/secpolgenerate/errors
    echo "=== CRASHLAB END secpol_generated_errors rc=$?"
fi

echo "=== CRASHLAB DONE rc=$rc"
shutdown
