# S-01 part 1b finish: the stopped chain, the shift-2 probe and B4 at `auto` (the lead's finishing rulings)

Builder: Opus 5.5. The chain (`prerun-part1b.md`, "The chain block") was stopped by the owner with Ctrl-C during Ps1,
and the PC was shut down. The lead's rulings for finishing, as relayed by the owner on 2026-11-21:
1. Read Rs1's 838 serial bytes and the Rs0/Rs1 qemu stderr, and say how far boot got. Cause UNVERIFIED unless the logs
   show it.
2. Skip the full Rs2/Ps2. Run one probe recording at shift 2 with a 15-minute cap and no replay; report the serial bytes
   and how far boot got.
3. Then B4 at `shift=auto`: the snapshot record, its replay and compare, decode, and G.
4. Then the two-CPU "not attempted" line and the chain summary, as planned.

No change to the committed script and no folder deleted. The owner approved this plan as written, with no change to
`stopped_by`. Every output quoted here is in `part1b/finish-readout.txt` (sandbox, read only; numbered sections),
next to the command that produced it.

## 1. What the stopped chain left (ruling 1)
The small records are copied to `part1b/chain-stopped/`, with `$HOME` written as `~`. For each of Rs0, Ps0, Rs1 and
Ps1, every one of `command.txt`, `env.txt`, `summary.txt`, `time.txt`, `shift.txt`, `rng.txt`, `qemu.stderr`,
`dumps.txt` and `ktrace.txt` that exists is copied. So are the summaries of `compare-Rs0-Ps0` and `health-Rs0`, the
chain's per-step consoles and `console-chain.txt`. `chain-stopped/listing.txt` lists every file in the four step
folders with its size and SHA-256, including those not copied (`replay.bin`, raw serial logs, the deploy manifest).

| Step | exit | stopped_by | wall | serial bytes | recording | result |
|---|---|---|---|---|---|---|
| Rs0 (shift 0) | 124 (timeout) | guest (see section 2) | 3427 s | 0 | 91,647 bytes | health H0 FAIL |
| Ps0 | 0 | guest | 3432 s | 0 | — | compare INCONCLUSIVE (logs missing) |
| Rs1 (shift 1) | 124 (timeout) | guest | 3376 s | 838 | 776,756,566 bytes | `serial_dump` rc 3: no dump, no KTRACE lines |
| Ps1 | none | none | — | 0 | — | interrupted by the owner; no summary; `qemu.pid` and `mon.sock` left in its folder |

**Rs1: how far boot got.** Its 838 bytes (`finish-readout.txt` section 1, SHA-256 `4feb59dd…a6b22`):
- **Up to devb:** the kernel started and the image's startup script ran, through slogger2, PCI services, fsevmgr and
  "Starting devb".
- **The disk never appeared:** "Unable to access /dev/hd0". The /boot, /system and /data mounts then failed
  ("Invalid argument"), followed by "No system file system, giving up.", "Startup complete" and
  `Unable to start "uname" (2)`.
- **Last line:** devb-eide's own "xpt_configure:  No eide interfaces found".
- **What did not happen:** no CRASHLAB section and no end marker, so the guest never powered off. QEMU ran until the
  timeout ended it.

What the logs and the image do show:
- The image's script runs `devb-eide …` and then `waitfor /dev/hd0` (section 4, from `strings` of the run's
  `ifs.bin`).
- The installed `waitfor` page gives a default wait of 5.0 seconds (section 5).
- "Unable to access /dev/hd0" is that wait giving up.
- Part 1's R1 (`shift=auto`) printed `Path=0 - Intel 82371SB` and `QEMU HARDDISK` at the same point (section 6).

**Why devb-eide found no IDE interface at shift 1 is UNVERIFIED.** The last serial byte came about 40 minutes into
the run (file times, section 3).

**Rs0: how far boot got is not shown by the logs: UNVERIFIED.** It wrote no serial byte in 57 minutes, and its
recording is 91,647 bytes. Part 1's R1 recorded 134 MB in 149 s.

**Ps0** exited 0 by itself after 57 minutes, with no stderr and no serial byte, so the guest did not power off. Why QEMU
ended is UNVERIFIED.

**qemu stderr** (section 2): Rs0 and Rs1 each have exactly one line, `terminating on signal 15 from pid … (timeout)`.
Ps0's is empty.

## 2. The `stopped_by` field
`s01-rr-1b.sh` sets `stop_how=guest` when the QEMU job is no longer alive by the time the script stops waiting
(line 477, `if ! alive; then stop_how=guest`; section 7). That covers a guest power-off, QEMU ending by itself, and
`timeout` killing it. So `stopped_by=guest` means only "QEMU had already ended before the script's stop sequence",
never that the guest powered off. Rs0, Ps0 and Rs1 all carry it without a power-off.

The field stays as it is (owner, 2026-11-21). Every step is reported with `stopped_by` read together with `exit=` and
`end_marker_lines=`.

## 3. Wall time below the cap
Rs0 and Rs1 were ended by `timeout 3600`, yet `time` measured 3427 s and 3376 s of elapsed time. Their user + system
CPU time agrees with those (3426.8 s and 3359.0 s; section 3). The file times agree too: Rs1 ran from 00:08:28 to
01:04:44. Why `timeout` fired before 3600 s of measured time is UNVERIFIED. The 15-minute probe may also end a little
early.

## 4. The probe copy (ruling 2)
`scratch-copies/s01-rr-1b-probe.sh`, SHA-256 `a4a59236f0afe9c445b6639fc36f900f96555852697e5a867da33b2301c2570a`,
headed "THROWAWAY, NOT PRODUCT CODE" like its source. Its whole diff against `s01-rr-1b.sh` (`c3278523…`, unchanged),
section 8:
- two header lines saying what it is;
- one new step, `Rs2p) kind=record; tmo=900 ;;`;
- the shift regex accepts the suffix `p` (`[bc]?` becomes `[bcp]?`).

Dry runs (sections 9, 10):
- `Rs2p` prints `timeout_s=900`, and its QEMU line equals the copy's `Rs2` line except for the folder name. `Rs2`
  keeps 3600 s.
- The committed script refuses `Rs2p` ("unknown step").
- The six B4 steps run with the committed script, which needed no change. Each prints the expected line:
  `rrsnapshot=init`, the qcow2 overlay, and the overlay copy checked by hash.

## Owner block F0: copy the probe (about 1 minute)
In the Ubuntu terminal app, from the repository root:
```
cd ~/dev/crashlab
git log -1 --format=%h; git status --short | head
env | grep -o '^GIT_[^=]*'
pgrep -a qemu-system
cp docs/evidence/S-01/scratch-copies/s01-rr-1b-probe.sh ~/s01-scratch/bin/s01-rr-1b-probe.sh
sha256sum ~/s01-scratch/bin/s01-rr-1b-probe.sh ~/s01-scratch/bin/s01-rr-1b.sh ~/s01-scratch/bin/s01-1b.py
```
- **Expect:**
  - the commit that holds this file;
  - nothing from `git status`, the GIT_* grep or `pgrep`;
  - the hashes `a4a59236…` (probe), `c3278523…` and `2958bd0a…`.
- **Stop if** anything differs.

## Owner block F1 + F2: the probe, then B4 at `auto` (one paste)
Time is UNVERIFIED: about 15 minutes, then roughly 20-60 minutes.
```
cd ~/dev/crashlab
B=~/s01-scratch/bin/s01-rr-1b.sh; C=~/s01-scratch
bash ~/s01-scratch/bin/s01-rr-1b-probe.sh Rs2p 2>&1 | tee $C/console-Rs2p.txt
. ~/qnx800/qnxsdp-env.sh
bash $B Ssauto 2>&1 | tee $C/console-Ssauto.txt
bash $B health Ssauto 2>&1 | tee $C/console-health-Ssauto.txt
bash $B Qsauto 2>&1 | tee $C/console-Qsauto.txt
bash $B compare Ssauto Qsauto 2>&1 | tee $C/console-compare-Ssauto-Qsauto.txt
bash $B decode Ssauto 2>&1 | tee $C/console-decode-Ssauto.txt
bash $B G Ssauto 2>&1 | tee $C/console-G-Ssauto.txt
```
- **Each line runs even if the one before failed.** Each step writes its own folder and refuses to reuse one.
  `decode` refuses without a matching M5 `.kev`; `G` refuses without the decode.
- **Timeouts:** 900 s for the probe; 3600 s, 7200 s and 10800 s for the B4 steps, as committed.
- **Disk:** up to about 4 GB (three overlays plus the recordings). The script refuses below 10 GiB free.
- **Memory:** one QEMU at a time.

## After the owner's blocks (builder)
- **Read every new folder:**
  - Rs2p: the serial bytes and how far boot got, with exit, `stopped_by` and the end marker;
  - B4: health against both the frozen and the selection limits, compare, decode, and the reverse-step result.
- **R212 driver:** run on each recording with a serial log, labelled "checker-v7 rules, run gate not run".
- **Two-CPU line:** the chain's committed "not attempted" text, quoted verbatim.
- **Chain summary, written by the builder:** the script never wrote `runs/chain/summary.txt`, because the chain was
  stopped in Ps1. The summary gives one line per step, taken from the step summaries. Rs2, Ps2, select and B3 are
  marked "not run (ruling 2 / stopped chain)".
- **Then:** the A1 table and `report.md`; the suite, then the commit in a separate step.
