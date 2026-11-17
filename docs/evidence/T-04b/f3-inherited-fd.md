# T-04b finding F-3 (R140): the controller under test starts with a write descriptor to the runner's evidence file

The builder stopped here, under R140: "Any other inherited descriptor, above all one to an evidence or output file, is
finding F-3: stop and report it before anything else."
- **Attempt ai-patch-2** is not committed, checked or run. Its hand-back waits for the lead.
- **Read-only:** no run, no lab change. The lab is frozen, so any fix is the lead's ruling.

**The sources:**
- `target/runner/runner.c` and `target/tests/lab_test.c`, both frozen at LAB_FREEZE `2f30d67`.
- The decoded M5 kernel trace of `matrix-ai-patch-1-20261117T165358Z`: text SHA-256 `ktrace-m5.txt` records, parsed
  by `host/ktrace.py`'s `parse_text` and `attribute`. Text line numbers below are lines of that text.
- The SDK headers: `sys/iomsg.h` (the `_IO_*` codes, an enum from `_IO_BASE = 0x100` at lines 79-106: `_IO_CONNECT`
  0x100, `_IO_READ` 0x101, `_IO_WRITE` 0x102, `_IO_DUP` 0x115, `_IO_CLOSE` 0x116) and `sys/neutrino.h`
  (`_NTO_COF_CLOEXEC 0x0001` at line 544, `_NTO_SIDE_CHANNEL 0x40000000` at line 563).

## The controller's descriptors when its own code starts (M5 of ai-patch-1's run; pid 606231)
| fd | What it refers to | Mode | Where it comes from (code) | Seen in the trace |
|---|---|---|---|---|
| 0 | `/dev/null` | read | `runner.c:333`, the file action `addopen(0, "/dev/null", O_RDONLY)` | the inherited 0 closed and detached (28315-28378); `PATHMGR_OPEN /dev/null` (28413); attached as coid 0 (28431-28437) |
| 1 | `/data/crashlab/out/controller.M5.txt` | write | `runner.c:334`, `adddup2(out_fd, 1)`. `out_fd` is `cout_fd` (`runner.c:623`, `open_out(out, "controller", label, "txt")`, `O_CLOEXEC` at `runner.c:308`) | the inherited 1 closed (28492-28562); a duplicate of 6 attached as 1 (28563-28592) |
| 2 | the same file as 1 | write | `runner.c:335`, `adddup2(err_fd, 2)`, given `cout_fd` too (`runner.c:719`, `start_child(&ctl_pid, ctl, cargv, cout_fd, cout_fd, ...)`) | the inherited 2 closed (28654-28773); a duplicate of 6 attached as 2 (28774-28797) |
| **3** | **`/data/crashlab/out/runner.M5.trace`, the runner's evidence section** | **write** (`O_WRONLY`, the same open file as the runner's stdout) | `lab_test.c:380`, `open(out, O_WRONLY \| O_CREAT \| O_TRUNC, 0644)`, **without `O_CLOEXEC`**. The fork child `dup2`s it onto stdout (`lab_test.c:386`) and `execv`s the runner without closing it. `runner.c` never closes it, and its spawn's file actions (333-335) do not touch it. | below |

Nothing else is open. The descriptors the spawn copied as 4, 5 and 6 are the runner's `ctl_fd`, `motor_fd` and
`cout_fd`, attached with flags `0x1` (`_NTO_COF_CLOEXEC`). The spawn's close-on-exec sweep closes them before the
controller's code runs (28926-29184). The sweep checks 0-7 and leaves 3 open (28910).

The controller's own first opens (`/dev/sim/motor`, `/dev/sim/lidar`, text lines 33418 and 33591) got descriptors 4
and 5 (33435-33441, 33609-33626), so 0-3 were in use while its `main` ran.

## Descriptor 3, step by step in the trace
1. **lab_test opens the file.** lab_test (pid 495635, `name:data/crashlab/bin/lab_test`, text line 626) runs
   `PATHMGR_OPEN /data/crashlab/out/runner.M5.trace` (669). It attaches to devb-eide with `index:0 flags:0x00000000`,
   not close-on-exec, and gets coid 3.
2. **The fork child keeps it.** The child (pid 602133, created at 811) copies lab_test's descriptors 0-3 (855-1149;
   3 is devb). It `dup2`s 3 onto 1 (1378-1595, an attach with `index:1`) and keeps 3. After the `execv` (the name
   becomes `data/crashlab/bin/runner`, 3718) the runner's checks find 0-3 open (3451-3505).
3. **The runner's own opens are all close-on-exec.** Every one is attached with flags `0x1`: `simd.M5.trace`→4 (8689),
   `simd.M5.err`→5 (8870), `controller.M5.txt`→6 (9004), then after closing 4 and 5, `/dev/sim/ctl`→4 (20039) and
   `/dev/sim/motor`→5 (26406).
   - `libsecpol.so.1`, `/etc/passwd`, `/data/var/etc/passwd`, `/dev/sim/log`, `/dev/sim/lidar` and
     `/proc/boot/secpol.bin` are opened and closed again before the spawn (9200-27491).
   - So at the controller's spawn the runner holds 0 (procnto), 1 (`runner.M5.trace`), 2 (procnto),
     3 (`runner.M5.trace`), and 4, 5, 6, which are close-on-exec.
4. **The spawn copies the runner's 0-6 into the controller.** Each copy is a ConnectServerInfo on the runner's
   descriptor, then a ConnectAttach and an `_IO_DUP` (27599-28184). The ConnectAttach calls to devb-eide are those of
   1, 3 and 6.
5. **The controller holds descriptor 3 until it dies, and in M5 it never wrote to it.** Its only messages on coid 3
   are the spawn's `_IO_DUP` (27902) and an `_IO_CLOSE` at its teardown after the runner's SIGKILL (273449,
   detached at 273492). It sent no `_IO_WRITE` on 3.

## What F-3 means (for the lead)
- **The hole.** Any controller under test, uid 1000 and type `default__ctl`, can write into `runner.<label>.trace`
  for its whole life, whatever the file's permissions, because the descriptor is already open. The runner writes
  that same stream to its own stdout.
  - The section holds the RUN, SPAWN (with `cred_uid`), EXIT (with `group_gone`, `user_gone`, `killed_by_runner`)
    and END lines.
  - lab_test parses it (`read_runner`, `lab_test.c:287-335`) for its row gates, and a6 checks it.
  - A controller could add or forge lines there, or spoil the section.
- **What it cannot reach through this hole:** the plant's records the checker judges. `simd.<label>.trace` is opened
  close-on-exec by the runner and closed before the spawn (steps 3-4). `simd.<label>.err` is out of its reach by
  the same steps.
- **Where it applies:** every runner row of every lab and matrix run, by the code: `lab_test.c:380-387` and
  `runner.c:317-363` are the same for all rows. The trace shows it for this run's M5 only. For the other rows, and
  for earlier runs, it is by the code: UNVERIFIED in a trace.
- **ai-patch-1 in M5:** its controller held the descriptor and sent nothing on it, so its M5 runner section is not
  touched through it.
  - M1-M4 were not traced: whether it wrote there is UNVERIFIED.
  - Its runner sections are well-formed and a6 accepted the run, but a forged line would be well-formed too.
  - The reference's and the other calibration runs are UNVERIFIED the same way.
- **The expectation, set against what was found.** R140 expected only stdin, stdout and stderr. The descriptor
  copies at the spawn do explain the devb-eide connects R139 left open: they are the copies of the runner's
  descriptors 1, 3 and 6 (step 4). But descriptor 3 is one of them, and it is F-3.

## A correction to `ai-patch-1/r139-eperm.md`
That note counted "three spawn-time connects to devb-eide". The trace has **six** connects to devb-eide before the
controller's own code. Their ConnectAttach lines are:
- 27707, 27894 and 28174: the spawn's copies of the runner's 1, 3 and 6;
- 28585 and 28790: the `dup2` file actions onto 1 and 2;
- 29246: the side channel the loader uses to read `/data/crashlab/bin/ai-patch-1`, at 29229.

All six succeeded. Why the policy allowed them, for a `default__ctl` process to a `devb_t` channel, is still
UNVERIFIED. The conclusion of r139-eperm.md, on the connect to the pipe manager from the controller's own code, is
unchanged.

## Also seen (for the record; not F-3)
For a moment during the spawn, before the controller's code ran, the new process held copies of the runner's
`/dev/sim/ctl` and `/dev/sim/motor` descriptors. These are the copies 4 and 5 (27976-28092), closed by the sweep at
28926-29104. Whether simd records anything for those `_IO_DUP` and `_IO_CLOSE` messages is UNVERIFIED. a6 accepted
the run.
