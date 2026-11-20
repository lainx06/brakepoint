#!/bin/bash
# S-01 part 2: the SDP inventory, read only. Every search the table in sdp-inventory.md relies on, with its output.
# Usage: bash docs/evidence/S-01/scripts/sdp_inventory.sh > docs/evidence/S-01/sdp-inventory.txt
# Reads ~/qnx800 (target and host trees, the package metadata, the local QNX help) and the installed QEMU. Reads no
# licence file and nothing under ~/.qnx; writes nothing; reads no stdin. $HOME is printed as ~.
set -u
Q=$HOME/qnx800
T=$Q/target/qnx
H=$T/usr/include
D=$T/usr/help/eclipse/plugins
scrub() { sed -e "s#${HOME}#~#g"; }
run() { printf '\n$ %s\n' "$*" | scrub; eval "$@" 2>&1 | scrub; printf '(exit %s)\n' "${PIPESTATUS[0]}"; }

echo "S-01 SDP inventory; date -u: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "## 1 libtraceparser and its header"
run "find $Q/target $Q/host -name 'libtraceparser*'"
run "find $Q/target $Q/host -name 'traceparser.h'"
run "grep -nE 'traceparser[a-z_]* *\\(' $H/sys/traceparser.h"
echo "## 2 procmgr_event_notify() and the event types"
run "find $Q/target $Q/host -name 'procmgr.h'"
run "grep -n 'procmgr_event' $H/sys/procmgr.h"
run "grep -n 'PROCMGR_EVENT_' $H/sys/procmgr.h"
run "find $D -path '*lib_ref*' -iname 'procmgr_event*'"
echo "## 3 libsecpolev and its header"
run "find $Q/target $Q/host -name 'libsecpolev*'"
run "find $Q/target $Q/host -name 'secpolev*.h'"
run "grep -nE '^[^ /*].*secpolev_[a-z_]+ *\\(' $H/secpol/secpolev.h"
run "find $D -iname '*secpolev*'"
run "grep -rl 'secpolev_init' $D | head -5"
echo "## 4 secpolgenerate"
run "find $Q/target $Q/host -name 'secpolgenerate*'"
echo "## 5 the process introspection API"
run "grep -rli 'introspect' $H $D"
run "find $D -iname '*introspect*'"
run "ls $H/sys | grep -iE 'proc|debug'"
run "grep -c 'DCMD_PROC_' $H/sys/procfs.h"
run "grep -nE '#define DCMD_PROC_(SYSINFO|INFO|MAPINFO|MAPDEBUG|TIDSTATUS|STATUS|PAGEDATA)\\b' $H/sys/procfs.h"
echo "## 6 the High Availability Manager"
run "find $Q/target $Q/host -name 'ham' -o -name 'libham*' -o -name 'ham.h'"
run "find $Q/target $Q/host \\( -iname '*ham*' -o -name 'libha*' -o -path '*/include/ha/*' \\) -not -path '*/usr/help/*'"
run "ls $Q/.packages/metadata | wc -l"
run "ls $Q/.packages/metadata | grep -icE 'ham|high.?avail'"
run "ls $D | grep -i ham"
run "ls $D/com.qnx.doc.neutrino.sys_arch/topic | grep -i '^ham'"
run "ls $D/com.qnx.doc.ham/topic | wc -l"
run "grep -l 'ha/ham.h' $D/com.qnx.doc.ham/topic/*.html | wc -l"
run "ls -d $H/ha"
echo "## 7 tracelogger and traceprinter versions"
run "find $Q/target $Q/host -name tracelogger -o -name traceprinter"
run "sha256sum $T/x86_64/usr/sbin/tracelogger $Q/host/linux/x86_64/usr/bin/traceprinter"
run "python3 -I -B $(dirname "$0")/qnxinfo.py $T/x86_64/usr/sbin/tracelogger $Q/host/linux/x86_64/usr/bin/traceprinter"
run "grep -h 'text_head=' docs/evidence/T-04d/trial/lab-20261119T153608Z/make-decode.txt"
echo "## 8 the SDP version"
run "ls -d $Q/.packages/metadata/com.qnx.qnx800/*/ $Q/.packages/metadata/com.qnx.qnx800.host.linux.x86_64.gcc/*/ $Q/.packages/metadata/com.qnx.qnx800.target.microkernel.tools/*/"
run "grep -o 'buildversion: [^\"]*' $Q/.packages/metadata/com.qnx.qnx800.host.linux.x86_64.gcc/*/ResourceDescriptor.afd | head -1"
run "grep -oE '\"com.qnx.marketingVersion\"[^,}]*' $Q/.packages/metadata/com.qnx.qnx800/*/ResourceDescriptor.afd | head -1"
run "grep -h '^sdp_version' docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z/env.txt"
echo "## 9 the QEMU version"
run "type -P qemu-system-x86_64"
run "qemu-system-x86_64 --version | head -1"
run "sha256sum \$(type -P qemu-system-x86_64)"
run "grep '^qemu-system-x86_64 ' locks/host-tools.lock"
