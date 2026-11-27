#!/bin/sh
# e1_autorun.sh: throwaway, not product code (S-02 E1, R186; docs/evidence/S-02/plan.md section 3, "E1"; R299).
# Staged as stage/autorun.sh in E1's scratch image only (docs/evidence/S-02/q1/build-q1.sh), so the image's
# post_startup runs it as /data/crashlab/autorun.sh, as root, once at the end of boot
# (target/image/post_start.custom), in place of the lab's target/image/autorun.sh, whose markers it follows:
#   1. the "env" section; 2. an od dump of e1_srv and e1_cli (the host checks each against the build record);
#   3. e1_srv in the background, its output to a file; e1_cli in the foreground, its output to a file; then, once
#      both ended, each file as it is (each program prints its own complete section), and an "e1_run" section with
#      both exit statuses; 4. exactly one "=== CRASHLAB DONE rc=N", then `shutdown`, which QEMU's -no-reboot turns
#      into QEMU exiting.
# e1_srv always ends (DCMD_E1_END from e1_cli, or its own tick limit, 60 s); e1_cli bounds every wait.

D=/data/crashlab
O=/dev/shmem

echo "=== CRASHLAB BEGIN env"
echo "uname -a: $(uname -a)"
echo "profile: $(cat "$D/profile" 2>/dev/null) (E1 scratch image)"
echo "kernel (pid 1, from pidin -p 1 arg):"
pidin -p 1 arg
echo "pidin info:"
pidin info
echo "=== CRASHLAB END env rc=0"

for n in e1_srv e1_cli; do
    f="$D/bin/$n"
    [ -f "$f" ] || continue
    sz=$(wc -c < "$f")
    sz=$((sz))
    echo "=== CRASHLAB DUMP BEGIN $n $sz"
    od -An -tx1 -v "$f"
    echo "=== CRASHLAB DUMP END $n"
done

"$D/bin/e1_srv" > "$O/e1_srv.txt" 2> "$O/e1_srv.err" &
spid=$!
"$D/bin/e1_cli" > "$O/e1_cli.txt" 2> "$O/e1_cli.err"
crc=$?
wait "$spid"
src=$?

cat "$O/e1_srv.txt"
cat "$O/e1_cli.txt"
echo "=== CRASHLAB BEGIN e1_run"
echo "e1_srv rc=$src"
echo "e1_cli rc=$crc"
while IFS= read -r l; do echo "e1_srv stderr: $l"; done < "$O/e1_srv.err"
while IFS= read -r l; do echo "e1_cli stderr: $l"; done < "$O/e1_cli.err"
echo "=== CRASHLAB END e1_run rc=0"

rc=0
[ "$src" -eq 0 ] && [ "$crc" -eq 0 ] || rc=1
echo "=== CRASHLAB DONE rc=$rc"
shutdown
