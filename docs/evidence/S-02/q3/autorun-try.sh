#!/bin/bash --norc
# autorun-try.sh: throwaway, not product code (S-02 E8, R186). Stop Q3: a TRY of scratch/e8_autorun.sh's monitor start
# and end (its lines from "# E8: the monitor, before lab_test" to the e8_start END line, and from "# E8: the monitor's
# end" to the e8_run END line, cut from the file itself, not copied) on the HOST's POSIX shells (dash, then bash in
# POSIX mode), with a fake e8_monitor (a shell script under build/) in three behaviours:
#   normal  prints its init and ready lines, waits for SIGTERM, then its END line, exit 0  -> want how=term rc=0
#   init    prints its init line and its END line at once, exit 1                          -> want how=ended_before_term rc=1
#   stuck   prints its init and ready lines and ignores SIGTERM                             -> want how=killed_after_30s
# QNX's sh is not the host's: this tries the logic, not the image (UNVERIFIED there). Writes only under
# build/s02/q3/autorun-try/ (made new each time); every shell runs under env -i. Prints autorun_try=PASS or FAIL last.
# Usage (repository root): bash --norc docs/evidence/S-02/q3/autorun-try.sh
set -u
A=docs/evidence/S-02/scratch/e8_autorun.sh
[ -f docs/evidence/S-02/q3/autorun-try.sh ] && [ -f "$A" ] || { echo "autorun-try: run me from the repository root"; exit 1; }
W=build/s02/q3/autorun-try
rm -rf -- "${W:?}"
mkdir -p -- "$W"
echo "autorun-try: script sha256=$(sha256sum docs/evidence/S-02/q3/autorun-try.sh | cut -d' ' -f1); $A sha256=$(sha256sum "$A" | cut -d' ' -f1)"
start=$(awk '/^# E8: the monitor, before lab_test/ {p=1} p {print} p && /^echo "=== CRASHLAB END e8_start rc=0"$/ {exit}' "$A")
stopb=$(awk "/^# E8: the monitor's end/ {p=1} p {print} p && /^echo \"=== CRASHLAB END e8_run rc=0\"\$/ {exit}" "$A")
[ "$(printf '%s\n' "$start" | wc -l)" -ge 5 ] && [ "$(printf '%s\n' "$stopb" | wc -l)" -ge 10 ] || { echo "autorun-try: STOPPED: the two blocks were not found"; exit 1; }
echo "autorun-try: start block $(printf '%s\n' "$start" | wc -l) lines sha256=$(printf '%s\n' "$start" | sha256sum | cut -d' ' -f1); end block $(printf '%s\n' "$stopb" | wc -l) lines sha256=$(printf '%s\n' "$stopb" | sha256sum | cut -d' ' -f1)"
fail=0
for sh in /usr/bin/dash /bin/bash; do
  [ -x "$sh" ] || { echo "autorun-try: $sh missing"; fail=1; continue; }
  for kind in normal init stuck; do
    d=$PWD/$W/${sh##*/}-$kind
    mkdir -p -- "$d/bin" "$d/lib" "$d/shm"
    cat > "$d/bin/e8_monitor" <<EOF
#!/bin/sh
echo "=== CRASHLAB BEGIN e8_monitor"
echo "E8MON start pid=\$\$ prio=10 sched=2 buffers=\$1 flush_ms=\$2 cycles_per_sec=1"
case $kind in
  init) echo "E8MON init rc=-1 errno=16(EBUSY)"; echo "=== CRASHLAB END e8_monitor rc=1"; exit 1 ;;
  normal) trap 'echo "E8MON stop signal=15 flush_rc=0 shutdown_rc=0 shutdown_errno=0(0)"; echo "=== CRASHLAB END e8_monitor rc=0"; exit 0' TERM ;;
  stuck) trap '' TERM ;;
esac
echo "E8MON init rc=0 errno=0(0)"
echo "E8MON ready"
while :; do sleep 1; done
EOF
    chmod 755 "$d/bin/e8_monitor"
    prog=$(printf 'D=%s\nO=%s\n%s\nsleep 2\n%s\n' "$d" "$d/shm" "$start" "$stopb")
    t0=$(date +%s)
    if [ "$sh" = /bin/bash ]; then
      out=$(env -i PATH=/usr/bin:/bin "$sh" --norc --posix -c "$prog" < /dev/null 2>&1)
    else
      out=$(env -i PATH=/usr/bin:/bin "$sh" -c "$prog" < /dev/null 2>&1)
    fi
    rc=$?
    secs=$(( $(date +%s) - t0 ))
    line=$(printf '%s\n' "$out" | grep '^e8_monitor rc=')
    case $kind in
      normal) want='e8_monitor rc=0 how=term' ;;
      init) want='e8_monitor rc=1 how=ended_before_term' ;;
      stuck) want='e8_monitor rc=137 how=killed_after_30s' ;;
    esac
    ok=no
    [ "$line" = "$want" ] && [ "$rc" = 0 ] && ok=yes
    if [ "$kind" = stuck ] && [ "$ok" = no ] && [[ "$line" =~ ^e8_monitor\ rc=[0-9]+\ how=killed_after_30s$ ]] && [ "$rc" = 0 ]; then
      ok=yes   # the exit status of a SIGKILLed child is the shell's own number (137 in bash and dash)
    fi
    [ "$ok" = yes ] || fail=1
    echo "try ${sh##*/} $kind: $([ "$ok" = yes ] && echo ok || echo WRONG) ($secs s): got '$line', want '$want'; shell exit $rc"
    printf '%s\n' "$out" | grep -E '^(e8_monitor pid=|E8MON |=== CRASHLAB (BEGIN|END) e8_)' | sed 's/pid=[0-9]*/pid=N/' | sed 's/^/    /'
  done
done
echo "autorun_try=$([ "$fail" = 0 ] && echo PASS || echo FAIL) (the host's dash and bash --posix only; not QNX's sh, not the image)"
