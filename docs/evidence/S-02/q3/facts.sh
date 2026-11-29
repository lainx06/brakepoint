#!/bin/bash --norc
# facts.sh: throwaway, not product code (S-02 E8, R186). Stop Q3, section 1: the facts found before E8's code, each
# with the command that shows it (CLAUDE.md: every claim with its command and output; T-04f: a check run inline leaves
# no record of its code). Read only: no QEMU, no network, no AI, no SDP tool that needs a licence (objdump, readelf and
# strings read the files only). Every command runs with an environment built for it (PATH and LC_ALL only), stdin from
# /dev/null; the home folder is written as ~ by sed of a fixed text. Run from the repository root:
#   bash --norc docs/evidence/S-02/q3/facts.sh > docs/evidence/S-02/q3/facts.txt
set -u
[ -f docs/evidence/S-02/q3/facts.sh ] || { echo "facts: run me from the repository root"; exit 1; }
QH=$HOME/qnx800/host/linux/x86_64
QT=$HOME/qnx800/target/qnx
HELP=$QT/usr/help/eclipse/plugins
OD=$QH/usr/bin/ntox86_64-objdump
RE=$QH/usr/bin/ntox86_64-readelf
LEV=$QT/x86_64/lib/libsecpolev.so.1
LTL=$QT/x86_64/lib/libtracelog.so.1
TL=$QT/x86_64/usr/sbin/tracelogger
HDR=$QT/usr/include/secpol/secpolev.h
h=$HOME
tl() { sed "s#$h#~#g"; }
x() {   # x COMMAND...: print the command, run it, print its output and exit status
  printf '$'; printf ' %s' "$@" | tl; echo
  env -i PATH=/usr/bin:/bin LC_ALL=C "$@" < /dev/null 2>&1 | tl | sed 's/^/  /'
  echo "  (exit ${PIPESTATUS[0]})"
}
xg() {   # xg ERE COMMAND...: as x, but only the output lines matching ERE are printed (no SDP file is copied whole)
  local re=$1
  shift
  printf '$'; printf ' %s' "$@" | tl; printf ' | grep -E %s\n' "'$re'"
  env -i PATH=/usr/bin:/bin LC_ALL=C "$@" < /dev/null 2>&1 | grep -E -- "$re" | tl | sed 's/^/  /'
  echo "  (exit ${PIPESTATUS[0]}; lines shown: those matching)"
}
echo "facts: script sha256=$(sha256sum docs/evidence/S-02/q3/facts.sh | cut -d' ' -f1); HEAD $(env -i PATH=/usr/bin:/bin /usr/bin/git rev-parse HEAD)"
x /usr/bin/sha256sum "$HDR" "$LEV" "$LTL" "$TL" "$OD" "$RE" target/tests/lab_test.c target/include/lab_ktrace.h \
  target/image/autorun.sh target/secpol/lab-policy.txt Makefile

echo "== F-Q3-1: lab_test traces only the rows row_plain() runs; row_c9() never calls kt_begin()"
x /usr/bin/grep -n -e 'kt_begin(' -e 'kt_end(' -e '^static void row_' target/tests/lab_test.c
x /usr/bin/grep -n -e 'strcmp(rw->id, "C9")' -e 'row_plain(rw' target/tests/lab_test.c
x /usr/bin/grep -n -e "ktrace_re='" Makefile
x /usr/bin/grep -n -e 'C1-C8 only' target/tests/lab_test.c

echo "== F-Q3-2: the header declares a dropped-fragment count (plan F7 read lines 95-145 only)"
x /usr/bin/grep -n -o -e 'secpolev_get_dropped_count' -e 'event fragments that have been dropped' "$HDR"
x /usr/bin/wc -l "$HDR"

echo "== F-Q3-3: no page of the local QNX 8.0 help names secpolev"
x /usr/bin/grep -r -i -l -e secpolev "$HELP"
x /usr/bin/grep -r -i -l -e secpol_check_permission "$HELP"

echo "== F-Q3-4: libsecpolev and tracelogger's libtracelog each attach the name _tracelog"
xg ' (name_attach|name_open|TraceEvent|secpolev_init|secpolev_get_dropped_count)$' "$OD" -T "$LEV"
xg ' (name_attach|name_open|TraceEvent|tracelog_acquire)$' "$OD" -T "$LTL"
xg '_tracelog' /usr/bin/strings -n 5 -t d "$LEV"
xg '_tracelog' /usr/bin/strings -n 5 -t d "$LTL"
xg '(NEEDED|SONAME)' "$RE" -d "$TL"
xg '(NEEDED|SONAME)' "$RE" -d "$LEV"
echo "-- the kernel trace's Security class (System Analysis Toolkit, events_Security_class.html): its event names"
xg '^(PERM_TEST|PERM_LOOKUP|PATH_ATTACH|ABLE|ABLE_LOOKUP|UNREG_EVENT|secpol_check_permission)$' /usr/bin/grep -o -E \
  '\b(PERM_TEST|PERM_LOOKUP|PATH_ATTACH|ABLE_LOOKUP|ABLE|UNREG_EVENT|secpol_check_permission)\b' \
  "$HELP/com.qnx.doc.sat/topic/events_Security_class.html"
x /usr/bin/sha256sum "$HELP/com.qnx.doc.sat/topic/events_Security_class.html"
echo "-- the kernel-call table's PERM_TEST entry (com.qnx.doc.sat/topic/kercall_table_Events.html), its tags removed"
x /usr/bin/python3 -I -c 'import html, re, sys
t = open(sys.argv[1], encoding="utf-8", errors="replace").read()
t = re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", t)))
m = re.search(r"Event: _NTO_TRACE_SEC_PERM_TEST .*?not emitted by procnto\.", t)
print(m.group(0) if m else "no PERM_TEST entry")' "$HELP/com.qnx.doc.sat/topic/kercall_table_Events.html"
x /usr/bin/sha256sum "$HELP/com.qnx.doc.sat/topic/kercall_table_Events.html"

echo "== F-Q3-5: who runs as what in the lab policy (the monitor's type)"
x /usr/bin/grep -n -e '^# Who runs as what' -e '^type default;' -e '^derive_type' -e '^allow default self:ability' \
  target/secpol/lab-policy.txt
x /usr/bin/grep -c -i -e secpolev target/secpol/lab-policy.txt

echo "== F-Q3-6: what a committed lab run's C9 and I1 refused (T-04d, lab-20261119T173829Z)"
S=docs/evidence/T-04d/runs/lab-20261119T173829Z/serial.log
x /usr/bin/sha256sum "$S"
env -i PATH=/usr/bin:/bin LC_ALL=C tr -d '\r' < "$S" | grep -E '^TEST (C9|I1) ' | cut -d' ' -f1-12 | sed 's/^/  /'
echo "  DENIED lines per simd section, by device:"
env -i PATH=/usr/bin:/bin LC_ALL=C tr -d '\r' < "$S" | awk '/^=== CRASHLAB BEGIN simd\./ {s=$4} /^=== CRASHLAB END simd\./ {s=""}
  s != "" && /^DENIED / {for (i = 1; i <= NF; i++) if ($i ~ /^device=/) n[s " " $i]++}
  END {for (k in n) print "  " k " " n[k]}' | sort
echo "facts: done"
