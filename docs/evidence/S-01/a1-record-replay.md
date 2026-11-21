# S-01 A1: the record/replay table (R181, R209, R213, R214, R216)

In emulation, under the assumptions listed at the end. Every number comes from `readout-1c.txt`, made by
`python3 -I -B docs/evidence/S-01/scratch-copies/s01-1c-readout.py` at HEAD `8951508`, or from part 1's committed
records (`part1/`, R213). All QEMU runs were the owner's, in the Ubuntu terminal, from
`~/s01-scratch/bin/s01-rr*.sh`. Their scripts equal the committed copies (`readout-1c.txt` §1).

The workload is the logblock matrix (M1-M5) from the image of the committed T-04d run
`matrix-logblock-20261119T175705Z`. The image copies were unchanged after every run (`readout-1c.txt` §2).

## Which runs count
- **Evidence:**
  - part 1 (`R1`/`P1`, `R2`/`P2` at `shift=auto`; normal runs `N` and `N1`);
  - B1 (`N1b`, `N1c`);
  - F3 (`Snautoq`, `Qnautoq`, `G-Snautoq` at `shift=auto` with the qcow2 snapshot);
  - F4 (`Rn0`/`Pn0`, `Rn1`/`Pn1`, `Rn2`/`Pn2`, then B3's `Rn2b`/`Pn2b` and `Rn2c`/`Pn2c`).
- **Not evidence:**
  - **The part-1b chain and the probe** (`Rs0`, `Ps0`, `Rs1`, `Ps1`, `Rs2p`) are confounded by `sleep=off` (R216).
    Their summary is in `part1c/chain-1b-summary.txt`.
  - **The vmdk snapshot attempt** (`Ssauto`, `Qsauto`, `G-Ssauto`) failed on the vmdk migration blocker
    (`part1c.md` §1).
  - **The three 120 s trials** are labelled "trial, not evidence" (`part1c.md` §3).

## The table
Go / no-go is the builder's reading of each row; the lead rules (R213 item 3, R214). "N1" means the one-CPU normal
runs N1, N1b and N1c, unless one is named.

| A1 row | `shift=auto`, part 1 (vmdk, `snapshot=on`) | `shift=auto`, F3 (qcow2 overlay, `rrsnapshot=init`) | `shift=0` (Rn0) | `shift=1` (Rn1) | `shift=2` (Rn2, Rn2b, Rn2c) |
|---|---|---|---|---|---|
| Boots | yes: R1, R2 exit=0, end marker 1 | yes: exit=0, end marker 1 | yes, exit=0, end marker 1 | yes, exit=0, end marker 1 | yes, all three: exit=0, end marker 1 |
| Records | yes; recording 134-139 MB | yes; `replay.bin` 141,775,381 bytes; snapshot `init` listed twice (13 MiB, 0 B) | yes; 294,316,831 bytes | yes; 258,431,300 bytes | yes; 241,937,701 / 242,044,503 / 242,098,461 bytes |
| Replays (completes) | yes: P1, P2 exit=0 | yes: Qnautoq exit=0, no loadvm error | yes: Pn0 exit=0 | yes: Pn1 exit=0 | yes: Pn2, Pn2b, Pn2c exit=0 |
| Plant trace identical | IDENTICAL, 13 sections + raw serial | IDENTICAL, 13 sections + raw serial | IDENTICAL | IDENTICAL | IDENTICAL, all three |
| `.kev` identical | IDENTICAL | IDENTICAL (2,244,406 bytes) | IDENTICAL | IDENTICAL | IDENTICAL, all three |
| Verdicts match normal (TEST lines) | **no**: pass=2 fail=3 (M1, M2, M4 to FAIL; M5 to PASS) | **no**: pass=2 fail=3, the same rows as R1 and R2 | yes: pass=4 fail=1, every row as N1 | yes | yes, all three |
| Verdicts match normal (R212 driver, "checker-v7 rules, run gate not run") | R1, R2: 18 of 25 cells equal N1's | 18 of 25 equal N1's; 25 of 25 equal R1's and R2's | 25 of 25 | 25 of 25 | 25 of 25, all three, and each replay too |
| Lab health, selection limits (R214, R215) | not judged in part 1 | **FAIL**: H1 window 147.5 ms > 140.1 ms (M5); H3 +57/+63/+15 ticks | PASS | PASS | PASS, all three |
| Lab health, frozen limits | not judged in part 1 | FAIL (H1, H3) | **FAIL** H1: lateness 10.44 ms, window 111.1 ms (M3) | PASS | Rn2 **FAIL** H1: lateness 14.62 ms, window 115.2 ms (M3); Rn2b PASS; Rn2c PASS |
| Cost: record / N1 (123,939 ms) | 1.20 (148.7 s) | 1.12 (138.8 s) | 1.05 (130.5 s) | 1.09 (135.5 s) | 1.07 / 1.10 / 1.07 (132.9-135.8 s) |
| Cost: replay / N1 | 3.43, 3.55 (425 s, 440 s) | 3.52 (436.1 s) | 5.84 (724.3 s) | 5.41 (670.5 s) | 5.28 / 5.22 / 5.24 (646.5-654.3 s) |
| Kernel-trace decode | `result=ok`, `on_tick` 0x5b8947d880 | `result=ok`, `on_tick` 0x5972ec0880, first 8 bytes 0x56415741e5894855 | not run (not in R216's F4) | not run | not run |
| Forward breakpoints in replay | hit 1 at 2,903,530,747; hit 2 at 2,904,780,626 | hit 1 at 2,903,569,841; hit 2 at 2,904,819,329 | not run | not run | not run |
| Reverse step (reverse-continue to hit 1) | **NO-GO**: `Remote failure reply: E14`, rip stayed at hit 2 (no snapshot) | **PASS**: rip = `on_tick`, icount 2,903,569,841 = hit 1's | not run | not run | **not run** (see below) |
| Go / no-go | NO-GO (verdicts move) | NO-GO for published verdicts (verdicts move, health FAIL); GO for the reverse step | candidate rule: eligible, not the largest | eligible, not the largest | **the candidate** (R213 item 1): GO on health (selection limits), replay and verdicts; reverse step UNVERIFIED; frozen limits 2 of 3 |

### Readings that go with the table
- **TEST field values at fixed shift differ slightly from normal runs; the verdicts do not.**
  - Normal one-CPU runs: `cruise_tick` 203-204, M2 `stop_tick` 597-598, M5 `contact_at` 594-595.
  - Fixed shifts: 202, 596, and 600 (shifts 0 and 1) or 593 (all three shift-2 recordings).
  - `readout-1c.txt` §5 lists every TEST line.
- **Controller loop rate.**
  - At fixed shift, M1 accepts 398-399 commands; N1, N1b and N1c accept 396 each.
  - At `auto`, Snautoq's M1 accepts 55, and in every row the last accepted command comes between ticks 50 and 68. This
    is the same pattern R213 described for R1.
  - Shown by the `result M1: accepts=` lines in `part1c/health-*/summary.txt` and `part1b/health-N1*/summary.txt`.
- **STALL lines.** All five fixed-shift recordings have 0 STALL lines. One-CPU normal runs N1 and N1b had one each
  (R215). The cause of either is UNVERIFIED.
- **Virtual CPU speed.**
  - The man page (`-icount`): "The virtual cpu will execute one instruction every 2^N ns of virtual time." So shift 2
    is 250 instructions per microsecond of virtual time; shift 1 is 500; shift 0 is 1000.
  - At `auto`, hits 1 and 2 are 1,249,488 instructions apart. That is about 125 per microsecond only if they are
    consecutive 10 ms ticks, as in R213's estimate. UNVERIFIED.
- **The two `init` snapshot entries.** Replay and reverse-continue both worked with them. Which entry loadvm used is
  UNVERIFIED.
- **The reverse step at the candidate shift was not attempted.** R213 item 2 says to use the candidate shift if one
  exists. R216 ran F3 (the snapshot, at `auto`) before F4 found the candidate. A reverse step at `shift=2` would need
  a new snapshot recording at `shift=2` on the qcow2 copy. That is for the lead to decide.

## The exact QEMU command lines (from the committed `command.txt` files; `~` is the owner's home)
- **Normal, one CPU** (`part1/N1/command.txt`; N1b and N1c have the same line):
  `/usr/bin/qemu-system-x86_64 -smp 1 -m 1G -accel tcg -cpu max -drive file=~/s01-scratch/image/disk-qemu.vmdk\,format=vmdk\,if=ide\,id=drv0\,snapshot=on -kernel ~/s01-scratch/image/ifs.bin -nic none -no-reboot -pidfile ~/s01-scratch/runs/N1/qemu.pid -object rng-random\,filename=/dev/urandom\,id=rng0 -device virtio-rng-pci\,rng=rng0 -display none -serial file:~/s01-scratch/runs/N1/serial.raw.log -monitor unix:~/s01-scratch/runs/N1/mon.sock\,server\,nowait`
- **Fixed-shift record** (`part1c/Rn2/command.txt`):
  - Rn0 and Rn1 differ only in `shift=` and the folder.
  - Rn2b and Rn2c differ only in the folder.
  - Part 1's R1 line differs only in `shift=auto` (`trial-1c.txt` §6).

  `/usr/bin/qemu-system-x86_64 -smp 1 -m 1G -accel tcg -cpu max -icount shift=2\,rr=record\,rrfile=~/s01-scratch/runs/Rn2/replay.bin -drive file=~/s01-scratch/image/disk-qemu.vmdk\,format=vmdk\,if=none\,snapshot=on\,id=img-direct -drive driver=blkreplay\,if=none\,image=img-direct\,id=img-blkreplay -device ide-hd\,drive=img-blkreplay -kernel ~/s01-scratch/image/ifs.bin -nic none -no-reboot -pidfile ~/s01-scratch/runs/Rn2/qemu.pid -object rng-random\,filename=/dev/urandom\,id=rng0 -device virtio-rng-pci\,rng=rng0 -display none -serial file:~/s01-scratch/runs/Rn2/serial.raw.log -monitor unix:~/s01-scratch/runs/Rn2/mon.sock\,server\,nowait`
- **Fixed-shift replay** (`part1c/Pn2/command.txt`): the same line with `rr=replay`, `rrfile=` pointing to
  `runs/Rn2/replay.bin`, and the Pn2 folder.
- **Snapshot record at `auto`** (`part1c/Snautoq/command.txt`):

  `/usr/bin/qemu-system-x86_64 -smp 1 -m 1G -accel tcg -cpu max -icount shift=auto\,rr=record\,rrfile=~/s01-scratch/runs/Snautoq/replay.bin\,rrsnapshot=init -drive file=~/s01-scratch/runs/Snautoq/overlay.qcow2\,format=qcow2\,if=none\,id=img-direct -drive driver=blkreplay\,if=none\,image=img-direct\,id=img-blkreplay -device ide-hd\,drive=img-blkreplay -kernel ~/s01-scratch/image/ifs.bin -nic none -no-reboot -pidfile ~/s01-scratch/runs/Snautoq/qemu.pid -object rng-random\,filename=/dev/urandom\,id=rng0 -device virtio-rng-pci\,rng=rng0 -display none -serial file:~/s01-scratch/runs/Snautoq/serial.raw.log -monitor unix:~/s01-scratch/runs/Snautoq/mon.sock\,server\,nowait`

  The overlay was made by `part1c/Snautoq/qemu-img-command.txt` over `~/s01-scratch/image-q/disk-qemu.qcow2`. That
  qcow2 was made by `qsetup` from the vmdk (`part1c/console/console-qsetup.txt`: "Images are identical.", contents
  SHA-256 equal to `disk-qemu`'s, `qsetup=OK`).
- **Snapshot replay** (`part1c/Qnautoq/command.txt`): the same line with `rr=replay`, `rrfile=` pointing to
  `runs/Snautoq/replay.bin`, and its own overlay, copied from the recording's and checked
  (`part1c/Qnautoq/overlay-source.txt`).
- **The gdb step** (`part1c/G-Snautoq/cmds.gdb.txt`): `target remote | exec env TMPDIR=... <the replay line with
  -monitor none -gdb stdio -S>`, then:
  - `break *0x5972ec0880 if *(unsigned long long *)$pc == 0x56415741e5894855`;
  - `continue` twice, then `reverse-continue`;
  - `monitor info replay` after each stop.

  The output is in `part1c/G-Snautoq/summary.txt` and `gdb.log`.

## Assumptions
- **The emulator:** QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), SHA-256 `8a35ccba…0854`. TCG, one virtual CPU
  (`-smp 1`), `-cpu max`, 1 GiB.
- **The host:** WSL2 (`Linux 6.18.58.1-microsoft-standard-WSL2 x86_64`), with the PC idle during the runs (the owner).
- **The guest:** the image of T-04d `matrix-logblock-20261119T175705Z`; the guest RNG seeded from the host's
  `/dev/urandom` (`rng=random`).
- **Health:** H0-H3 as pre-registered in `prerun-part1b.md` §2, with R215's HEALTH-LIMITS line for the selection.
- **The driver's verdicts:** checker-v7 rules, run gate not run (R212). They serve only to compare runs with each
  other.
- **Not covered:** two virtual CPUs under recording, which was not attempted (see `report.md`), and real hardware.
