# S-01 part 2: what the installed QNX SDP contains (A2)

Listing and reading headers only; nothing was built or run on the target. Every row comes from
`sdp-inventory.txt`, which is the complete output of one command, run from the repository root inside the sandbox:

```
bash docs/evidence/S-01/scripts/sdp_inventory.sh > docs/evidence/S-01/sdp-inventory.txt
```

The script (`scripts/sdp_inventory.sh`) prints each search before its output and its exit status after it. ELF
version records are read by `scripts/qnxinfo.py`, a stdlib reader of the `QNX_info` and `QNX_usage` sections. The
licensed host `traceprinter` refuses to run inside the sandbox, so that tool is read rather than run. `~` stands for
the home folder. Nothing named license and nothing under `~/.qnx` was read.

"Present" means the file is in the installed SDP tree. Whether it is in the lab's image, and whether it works on our
target, was not checked (UNVERIFIED) except where noted.

| # | Item | Result | Exact path(s) or the command that looked |
|---|---|---|---|
| 1 | libtraceparser | present (x86_64 and aarch64le) | `~/qnx800/target/qnx/x86_64/usr/lib/libtraceparser.so.1`, `libtraceparser.so`, `libtraceparser.a`, `libtraceparserS.a`, `libtraceparser.so.1.sym` |
| 1 | its header | present | `~/qnx800/target/qnx/usr/include/sys/traceparser.h`. It declares `traceparser_init`, `traceparser_destroy`, `traceparser_get_info`, `traceparser_debug`, `traceparser_sort`, `traceparser_cs`, `traceparser_cs_range`, `traceparser` (l.98-110). The library reference has a page for each, e.g. `com.qnx.doc.neutrino.lib_ref/topic/t/traceparser_init.html` |
| 1 | a host (Linux) libtraceparser | absent | `find ~/qnx800/target ~/qnx800/host -name 'libtraceparser*'` lists only target libraries. No host library is installed, so a host tool cannot link this one. Today's host decoding goes through `traceprinter`'s text (`docs/trace-format.md`) |
| 2 | `procmgr_event_notify()` | present | `~/qnx800/target/qnx/usr/include/sys/procmgr.h:74`. Also `procmgr_event_notify_add` (l.75), `procmgr_event_notify_delete` (l.76), `procmgr_event_trigger` (l.77), `procmgr_event_trigger_updateable` (l.78). Each of these except the last has a library-reference page under `lib_ref/topic/p/` |
| 2 | event types in the header | 10 types plus a mask | `sys/procmgr.h:51-61`: `PROCMGR_EVENT_SYNC` 0x1, `_PATHSPACE` 0x2, `_TOD` 0x4, `_SYSCONF` 0x10000, `_CONFSTR` 0x20000, `_DAEMON_DEATH` 0x40000 ("a process in session 1 terminated"), `_CONTIG_ALLOC_FAIL` 0x80000, `_PROCESS_DEATH` 0x100000 ("a process terminated"), `_APS_BANKRUPTCY` 0x200000, `_PROCESS_CREATE` 0x400000 ("a process was created"); `_PRIVILEGED` 0xffff0000 is a mask, not an event |
| 3 | libsecpolev | present (x86_64 and aarch64le) | `~/qnx800/target/qnx/x86_64/lib/libsecpolev.so.1`, `libsecpolev.so`, `libsecpolev.so.1.sym` |
| 3 | its header | present | `~/qnx800/target/qnx/usr/include/secpol/secpolev.h`: 15 function declarations (listed in `sdp-inventory.txt`), among them `secpolev_init` (l.112), `secpolev_wait_event` (l.145), `secpolev_get_pid` (l.160), `secpolev_get_process_type` (l.181), `secpolev_get_ability_info` (l.208), `secpolev_get_path_info` (l.226), `secpolev_get_custom_perm_info` (l.246), `secpolev_get_dropped_count` (l.261). The local help has no page named `*secpolev*` and no page that mentions `secpolev_init` (`find`/`grep -rl` in `sdp-inventory.txt`): the header is its only documentation here |
| 4 | `secpolgenerate` | present, as a target program | `~/qnx800/target/qnx/x86_64/bin/secpolgenerate` (and `.sym`; aarch64le too); utilities page `com.qnx.doc.neutrino.utilities/topic/s/secpolgenerate.html`. There is no host copy. The lab already relies on its `/dev/secpolgenerate/policy` device in open mode (`target/image/autorun.sh:75`, `:114`, `:147`, `:165`) |
| 5 | "the process introspection API" | **absent under that name** | `grep -rli 'introspect' ~/qnx800/target/qnx/usr/include ~/qnx800/target/qnx/usr/help/eclipse/plugins` finds only the C++ `type_traits` headers; `find .../help/eclipse/plugins -iname '*introspect*'` finds nothing. The name came from a reviewer (round 2, item 22, "Defer, unverified") |
| 5 | closest installed mechanism (for the lead to judge; not a match by name) | present | the `/proc` devctls in `~/qnx800/target/qnx/usr/include/sys/procfs.h` (62 `DCMD_PROC_` lines), for example `DCMD_PROC_INFO` (l.166), `DCMD_PROC_MAPINFO` (l.176), `DCMD_PROC_MAPDEBUG` (l.191), `DCMD_PROC_STATUS` (l.235), `DCMD_PROC_TIDSTATUS` (l.247), `DCMD_PROC_PAGEDATA` (l.344). Also present: `sys/dcmd_proc.h`, `sys/debug.h` |
| 6 | `ham` (High Availability Manager program) | **absent** | `find ~/qnx800/target ~/qnx800/host -name 'ham' -o -name 'libham*' -o -name 'ham.h'`: no output |
| 6 | its library and header | **absent** | the same find, plus `find ... \( -iname '*ham*' -o -name 'libha*' -o -path '*/include/ha/*' \) -not -path '*/usr/help/*'`, which finds only Python's `pycore_hamt.h`; `ls -d ~/qnx800/target/qnx/usr/include/ha` gives "No such file or directory" |
| 6 | an installed HAM package | **absent** | `ls ~/qnx800/.packages/metadata` lists 225 packages; `grep -icE 'ham|high.?avail'` over the listing counts 0 |
| 6 | HAM documentation | present, documentation only | `com.qnx.doc.ham` (58 topics, 8 of whose examples `#include <ha/ham.h>`) and 18 `ham*.html` topics in `com.qnx.doc.neutrino.sys_arch`. The documentation is installed without the program, library or header |
| 7 | tracelogger | present; version record `VERSION=QNXOS_805_B132`, `TAGID=QNXOS_805-132`, `DATE=2026/05/28-10:57:53-EDT`, package `com.qnx.qnx800.target.microkernel.tools/0.1.0.00132T202605281115L` | `~/qnx800/target/qnx/x86_64/usr/sbin/tracelogger`, SHA-256 `ed4d46d1d015e8d601ef40c0f1d48f5d2b6fc7bce3b0892402fe0ece161083e4`, the same as the guest's tracelogger in T-05 and T-04d (`docs/trace-format.md`, `sdp_tracelogger_sha256`). The record carries no separate tool version number |
| 7 | traceprinter (host) | present; prints "TRACEPRINTER version 1.02", "TRACEPARSER LIBRARY version 1.02"; version record `DATE=2026/05/28-11:02:35-EDT`, package `com.qnx.qnx800.host.linux.x86_64.misc/0.1.0.00132T202605281115L` | `~/qnx800/host/linux/x86_64/usr/bin/traceprinter`, SHA-256 `dfbda5858d4438ef1b7bc9b9eb9edcf99ba5ce46be3a249b4887dfae74d34a0c`. The "1.02" lines are what it printed in the owner's decode for T-04d (`docs/evidence/T-04d/trial/lab-20261119T153608Z/make-decode.txt`, `text_head=`); not run in this card |
| 7 | traceprinter (target) | present; `VERSION=QNXOS_805_B132` | `~/qnx800/target/qnx/x86_64/usr/bin/traceprinter` |
| 8 | SDP version | QNX SDP 8.0; base package `8.0.0.00141T202311271501L` ("8.0 Build 141 - November 27, 2023"); gcc host package buildversion `8.0.500`; the owner's reading of QNX Software Center: 8.0.5 | `~/qnx800/.packages/metadata/com.qnx.qnx800/8.0.0.00141T202311271501L/`, `.../com.qnx.qnx800.host.linux.x86_64.gcc/12.2.0.00500T202604231841L/` (`buildversion: com.qnx.qnx800.host.linux.x86_64.gcc (8.0.500)`); the owner's reading as recorded in `docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z/env.txt` (`sdp_version_owner`) |
| 9 | QEMU version | `QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)`, SHA-256 `8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854`, equal to `locks/host-tools.lock` | `/usr/bin/qemu-system-x86_64` (`type -P`). Its own docs, `/usr/share/doc/qemu-system-common/system/replay.html`, say "This documentation is for QEMU version 8.2.2" |

## What this means for the cards that depend on it (for the lead; not a ruling)
- **F8 (supervised restart with `ham`, R175, R183):** with the SDP as installed, the program, its library and its
  header are absent. F8 cannot be built from this SDP until a HAM package is found and installed, which only the
  owner can do. Whether QNX Software Center offers one for SDP 8.0 was not checked (UNVERIFIED; it needs the
  network). The installed documentation describes HAM, so its presence alone shows nothing about availability.
- **Kernel trace on the target:** `libtraceparser` exists for the target only. A host tool keeps reading
  `traceprinter`'s text, as today.
- **Process events:** `PROCMGR_EVENT_PROCESS_DEATH` and `PROCMGR_EVENT_PROCESS_CREATE` are in the installed header.
  Whether they can be delivered to a non-root process in our image was not checked (UNVERIFIED).
- **Security-policy events:** `libsecpolev` and its header are installed. Whether the lab's image can load it, and
  what its events contain, was not checked (UNVERIFIED).
- **Process introspection:** nothing in the installed SDP is named so. The `/proc` devctls are the closest
  documented mechanism we have.
