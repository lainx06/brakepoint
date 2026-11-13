# T-03a breaker report

> Owner note (2026-11-13): one absolute home path on the environment line was shortened to ~/..., so A5's absolute-path check passes. Nothing else was changed.

Environment gate: `uname -a` reported Linux; `pwd` was `~/breaker/T-03a`; HEAD was `4cbb43d`. No network, QEMU, qcc, or `~/.qnx` tool was used. All scratch files are under `build/tmp/` (`TMPDIR=$PWD/build/tmp`). The committed acceptance run used below is `docs/evidence/T-03a/runs/lab-20261113T155416Z`; the scratch copies do not replace it. These are host-checker results, not claims that the committed target run itself misbehaved.

## B-T03a-01 — CONFIRMED — High — a lost log reply satisfies A2 and a6

**Location:** `host/a6_check.py:635-641`, `target/include/lab_judge.h:202-222`, `target/sim/simd.c:356-364`; A2 claim in `docs/evidence/T-03a/report.md:45-50`.

**Steps:** Copy the committed acceptance run to `build/tmp/lost-runs/lab-20261113T155416Z`. In that copy's `serial.log`, change only C8's `LOG 5 56 replied 13` to `LOG 5 56 lost 13`, then recompute C8's `TEST ... trace_sha256` from the edited `simd.C8` section. Run:

```text
env -u GIT_ASKPASS -u GIT_PAGER TMPDIR=$PWD/build/tmp python3 -I host/a6_check.py build/tmp/lost-runs --only lab-20261113T155416Z
A6 PASS run=lab-20261113T155416Z (acceptance)
  rule 9: replay driver tests/host/sim_replay.c at HEAD, blob db6c86f78714; core 5d95174:target/include
A6 PASS (1 run(s) checked, 0 failed)
```

**Observed result:** `simd` records `lost` precisely when `MsgReply()` returns `-1`, so this outcome does not mean the writer received a reply. Both the target judge and a6 accept `lost` at `accept_tick + L` as obeying the exact reply rule; rule 9 also replays it. A self-consistent record of an undelivered reply can therefore be PASS. The edit is a host probe of the acceptance rule, not evidence that the original C8 write was lost.

**Smallest fix:** Require `replied` for the A2 exact-reply assertion, or state and test a separate explicit exception for an already-dead writer. A `lost` outcome cannot establish that a reply reached a live writer.

## B-T03a-02 — CONFIRMED — Medium — false runner PID and argument count pass a6

**Location:** `host/a6_check.py:665-696`, `target/runner/runner.c:489-500`; runner-section contract in `docs/trace-format.md` (`Runner section`).

**Steps:** Copy the same committed run to `build/tmp/runner-runs/lab-20261113T155416Z`. Change only `runner.C1` in the copied `serial.log`: `RUN ... args=0` to `args=99`, and `SPAWN ... controller_pid=663574 controller_pgid=663574` to `controller_pid=99999 controller_pgid=663574`. No manifest, TEST, simd section, or hash was changed. Run:

```text
env -u GIT_ASKPASS -u GIT_PAGER TMPDIR=$PWD/build/tmp python3 -I host/a6_check.py build/tmp/runner-runs --only lab-20261113T155416Z
A6 PASS run=lab-20261113T155416Z (acceptance)
  rule 9: replay driver tests/host/sim_replay.c at HEAD, blob db6c86f78714; core 5d95174:target/include
A6 PASS (1 run(s) checked, 0 failed)
```

**Observed result:** The accepted `SPAWN` line claims a controller PID different from its process-group ID, although the runner creates a new group whose ID is the spawned PID. `args=99` contradicts the zero arguments in the row. a6 checks the runner line counts, RUN hashes, ARM fields, and a few EXIT fields, but not these facts. Q12 hashes only simd sections. This is a checker blind spot in process provenance, beyond the known rule-9 plant-log authenticity limit.

**One-place source mutation checked:** I temporarily changed the second PID argument of the `SPAWN` `printf()` at `runner.c:498` to `99999`. The host suite was started with that mutation, but the session interruption stopped it before a final result; **no mutated `make host-test` PASS is claimed**. The source was restored with `git checkout -- target/runner/runner.c`. From the clean source, `TMPDIR=$PWD/build/tmp make host-test` exited 0 and printed `host-test: PASS (465 tests, 0 skipped)`. The copied-run a6 result above confirms that the resulting false PID text is accepted; a QNX build/run of this mutation was not performed.

**Smallest fix:** Validate the exact runner schema and `controller_pid == controller_pgid`, and bind `args` to the row's invocation. Include the runner section in an appropriate trace hash or independently verify its process claims.

## B-T03a-03 — CANDIDATE — High — a forked controller can leave the signalled group

**Location:** `target/runner/runner.c:229-236,458-481`, `target/sim/simd.c:438-450`, `target/include/sim_ctl.h:11-17`.

**Steps on QNX (not run here):** Build a controller that opens the motor writer, forks, and has its child call `setpgid(0, 0)` before continuously sending valid numbered motor commands through the inherited descriptor. Keep the original process alive in its original group until F2 or F3 at tick 250. A minimal group-escape core, to add after opening the writer, is:

```c
#include <stdlib.h>
#include <sys/types.h>
#include <unistd.h>
#include "sim_motor.h"

static void escape_after_motor_open(int motor_fd)
{
    pid_t child = fork();
    if (child < 0) _exit(2);
    if (child == 0) {
        struct sim_motor_cmd cmd = {0};
        if (setpgid(0, 0) != 0) _exit(3);
        cmd.magic = SIM_MOTOR_MAGIC;
        cmd.version = SIM_MOTOR_VERSION;
        cmd.velocity_mm_s = 2000;
        for (cmd.seq = 1;; cmd.seq++) {
            if (write(motor_fd, &cmd, sizeof cmd) != (ssize_t)sizeof cmd) _exit(4);
            usleep(10000);
        }
    }
    for (;;) pause();
}
```

**Expected bad result:** `simd` signals `-original_pgid` and records `sent=1`, while the child in its new group keeps running and can keep the motor writer alive. At cleanup the runner kills and probes only `-original_pgid`; it can report `group_gone=1` even though controller code remains alive. Whether this exact program and QNX process-group behavior reproduce on the target is unverified, so this remains CANDIDATE. The resulting C4/C5 plant row may FAIL; the finding concerns the runner's containment and `group_gone` claim, not a demonstrated a6 PASS.

**Smallest fix:** Keep the controller and all descendants in a containment boundary the controller cannot leave, and test that boundary on QNX. A probe of the original process group alone does not establish descendant cleanup.

## Verification and scope

- Baseline committed acceptance run: a6 PASS (1 run, 0 failed).
- Scratch lost-reply and runner-metadata runs: a6 PASS (1 run, 0 failed) each, with the exact commands above.
- Restored source: `make host-test` PASS (465 tests, 0 skipped). `git status --short` was empty after restoration; only ignored scratch files under `build/` remained before this report was written.
- A separate wall-time perturbation of one C1 TRACE nanosecond also passed a6, but it was not reported as a new finding: recorded wall times are replay inputs, and the known serial-authenticity limit already covers their origin.
- No QNX target execution was available. No claim is made that the committed target run's C8 reply, runner PID, or process cleanup was wrong.
