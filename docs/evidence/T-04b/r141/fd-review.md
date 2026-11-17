# T-04b R141 #5: writes through a descriptor a program did not open (read-only review)

**What was read:**
- every lab controller (`target/controllers/`: boundary_probe, buggy-fast, forking_controller, logblock, plain,
  reference, unapproved_client);
- every test program (`target/tests/`: lab_test, log_client, prio_break, sim_client, sim_test; and
  `target/hello/hello.c`);
- ai-patch-1's `plain.c` (`docs/evidence/T-04b/ai-patch-1/agent/plain.c`).

runner.c and simd.c are the lab's own launchers and plant; their descriptors are F-3's subject (`../f3-inherited-fd.md`).

**How:**
- `fd_writes.py` (this folder) lists, from the sources with comments and strings removed:
  - every call that writes through a descriptor or stream, with the descriptor or stream it uses;
  - every line where a descriptor is made;
  - every literal descriptor at or above 3.
- The listing, its command and each file's SHA-256 are in `fd-writes.txt`: 87 writes and 0 literal descriptors.
- The builder then read each write against the file's own descriptors.

This is a reading of the source, not a run.

## Result: none found in what was read
No program read writes through a descriptor it did not open, except its stdout and stderr, which its launcher gives it
on purpose. In detail:
- **Through stdout or stderr** (descriptors 1 and 2): every controller's report and diagnostics, and the test programs'
  results. For a controller under test these are the runner's redirects to `controller.<label>.txt`, never printed
  (R50 Q16). boundary_probe and forking_controller report there by design.
- **Through a descriptor the program opened itself:** every other write.

  | Program | Writes through (opened at) |
  |---|---|
  | buggy-fast, logblock, reference | `motor_fd` and `log_fd` (open lines 53-57) |
  | plain | `motor_fd` (51) |
  | boundary_probe | `motor` (214), the one lease command; its new descriptor scan only reads flags and closes its own `F_DUPFD` copy (103) |
  | lab_test | `l1_fds[]` (1193), its ctl and motor descriptors (`l1_wait`, 1114-1143), and the `fopen` files it writes (888, 1320) |
  | log_client | `fd` (its `open_retry`, line 44) and `log` (line 86) |
  | prio_break | `wfd` (103) and `rfd` (170) |
  | sim_client | `fd` (32, 42) |
  | sim_test | `rfd` (265), `ro` (698), and its helpers' `fd` (passed from its own opens) |

  No program writes through a descriptor number it did not get from its own open, dup or pipe. None enumerates
  descriptors in order to write, and none calls `slog2` or `syslog`.
- **ai-patch-1's `plain.c`:** it writes through `motor_fd` (its open at line 98), `diagnostic_fd` (the write end of
  its own `pipe()`, line 66) and `fd` (its worker's own open of `/dev/sim/log`, line 47). It does not touch the
  descriptor 3 it inherited before R141.

**UNVERIFIED:**
- What ai-patch-1's controller did at run time in M1-M4. Only M5 was traced, and there it sent nothing on descriptor 3
  (`../f3-inherited-fd.md`). The source shows no write through it, but no run checked M1-M4. The re-run under R141
  (R141 #4) starts it with no descriptor 3 at all.
- Anything the source does not show: a library writing through an inherited descriptor, or code reached through a
  pointer the listing cannot follow.

## Also found (for the lead; not changed, none is a controller under test)
lab_test starts three other children in F-3's pattern, so each inherits descriptors lab_test did not mean to pass:
- **O-1, simd in L1 and D1:**
  - **Where:** `lab_test.c` lines 1171-1176 (L1) and 1329-1334 (D1). Each opens `simd.<id>.trace` without
    `O_CLOEXEC`, and the fork child `dup2`s it onto stdout without closing the original.
  - **What simd inherits:** a second write descriptor to its own trace file, plus anything else lab_test holds then
    without close-on-exec.
  - **Who runs there:** the plant (root, lab code). No controller runs in L1 or D1.
- **O-2, log_client in L1:** forked at line 1245, while lab_test holds the descriptors L1 opened: the three
  `/dev/sim/log` writers, the ctl and motor descriptors. It is a lab test program and writes only through its own
  opens. It holds L1's devices while it runs.
- **O-3, tracelogger:** `kt_begin` (lines 566-573) opens its log file and `/dev/null` without `O_CLOEXEC`; the child
  `dup2`s them and keeps the originals. It is QNX's tool, and lab_test's parent closes both right after the fork.

These children are not covered by R141's fix: the fix is lab_test's runner launch and the runner's sweep before the
controller. Whether to close these too is the lead's ruling.
