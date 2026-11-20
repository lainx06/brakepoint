# S-01 part 1: QEMU record/replay, pre-run record for the owner (R181, R209)

The builder wrote this and the script; the owner runs the blocks below (R209 Q5). Every block is its own sitting.
**Before each block, the PC is idle:** no browser video, no build, no other VM, nothing else heavy.
- **Terminal:** the Ubuntu terminal app, not VS Code's terminal (R43).
- **Folder:** run from the repository root (`cd ~/dev/crashlab`).
- **Repository:** nothing in the repository changes. Everything goes to `~/s01-scratch/`, outside the repository.
- **Git:** the repository stays at the commit that holds this file, with no change on top. The script reads
  `build/image/`, `host/serial_dump.py`, `host/vmdk_extents.py`, `locks/` and the committed run
  `docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z/`.

**The script:** `docs/evidence/S-01/scratch-copies/s01-rr.sh`, headed "THROWAWAY, NOT PRODUCT CODE", SHA-256
`76c734f9d16ebd8573cd961b7cc37f39b927047d9351f55959cf3c07bc4627b8`. Block 0 copies it to `~/s01-scratch/bin/` and
checks the hash.

**The image:** `build/image/output/` as it is now. Its three files must equal the manifest of the committed run
`matrix-logblock-20261119T175705Z` (profile matrix, controller `logblock`, kernel trace of row M5). The script
refuses otherwise. The builder checked the manifest lines; `setup` checks the files themselves.

**What each run step does** (the exact QEMU line of every step is written to its `command.txt`):

| Step | QEMU | Disk | Timeout |
|---|---|---|---|
| N | the run script's line, `-smp 2`, no icount | `if=ide,snapshot=on` | 1500 s |
| N1 | as N with `-smp 1` | as N | 1500 s |
| R1, R2 | `-smp 1 -icount shift=auto,rr=record,rrfile=<step>/replay.bin` | `if=none,snapshot=on,id=img-direct` + `driver=blkreplay,image=img-direct` + `-device ide-hd` (the QEMU 8.2.2 docs' form) | 3600 s |
| P1, P2 | the same with `rr=replay,rrfile=R1|R2/replay.bin` | as R | 3600 s |
| G | P1's line with `-monitor none -gdb stdio -S`, started by gdb over a pipe (no TCP port) | as R | 10800 s |

Common to every step:
- `-m 1G -accel tcg -cpu max -kernel ifs.bin -nic none -no-reboot -pidfile`;
- the run script's `rng-random` + `virtio-rng-pci`;
- `-display none -serial file:`;
- a monitor on a unix socket, so the script can ask QEMU to `quit`.

QEMU is stopped by the guest's power-off, then the monitor's `quit`, then `kill` of the pid in its own pidfile (never
`pkill`). Every QEMU and gdb runs under `timeout --kill-after=30`. No step reads the terminal (`</dev/null`).

**Expected times.** These are estimates. The committed normal run took about 5 minutes: its run id is 17:57:05 UTC
and its folder was written at 18:02:27 UTC. The record and replay times are what this card measures, so they are
unknown, and the timeouts are generous. A step that hits its timeout ends by itself and says so.

## Block 0: setup (about 1 minute)
```
cd ~/dev/crashlab
git log -1 --format=%h; git status --short | head
mkdir -p ~/s01-scratch/bin
cp docs/evidence/S-01/scratch-copies/s01-rr.sh ~/s01-scratch/bin/s01-rr.sh
sha256sum ~/s01-scratch/bin/s01-rr.sh
bash ~/s01-scratch/bin/s01-rr.sh setup 2>&1 | tee ~/s01-scratch/console-setup.txt
```
- **Expect:** the commit of this file, nothing from `git status`, and the hash above.
- **Then:** three image lines and the QEMU line in `~/s01-scratch/setup.txt`.
- **Stop if:** setup prints `s01-rr:` with a refusal.

## Block 1: N and N1, the normal runs (about 10-15 minutes)
```
cd ~/dev/crashlab
bash ~/s01-scratch/bin/s01-rr.sh N 2>&1 | tee ~/s01-scratch/console-N.txt
bash ~/s01-scratch/bin/s01-rr.sh N1 2>&1 | tee ~/s01-scratch/console-N1.txt
```
- **Expect, each:** a last block from `summary.txt` reading:
  - `exit=0 stopped_by=guest`;
  - `end_marker_lines=1 serial_dump_rc=0 image_after=OK`;
  - a `tests=TESTS total=5 ...` line;
  - a `file ktrace/M5.kev ...` line.
- **N1 is new (one CPU).** If N1 does not end like N, finish the block anyway and report it.

## Block 2: R1 then P1 (estimate 20-90 minutes)
```
cd ~/dev/crashlab
bash ~/s01-scratch/bin/s01-rr.sh R1 2>&1 | tee ~/s01-scratch/console-R1.txt
bash ~/s01-scratch/bin/s01-rr.sh P1 2>&1 | tee ~/s01-scratch/console-P1.txt
bash ~/s01-scratch/bin/s01-rr.sh compare R1 P1 2>&1 | tee ~/s01-scratch/console-compare-R1-P1.txt
```
- **Expect:**
  - R1: `exit=0`, `stopped_by=guest`, and a `file replay.bin` line;
  - P1: the same form;
  - compare: `IDENTICAL` for `serial.raw.log`, `serial.log` and `ktrace/M5.kev`, and "every section IDENTICAL".
- **Stop after this block (do not go on to block 3) if:**
  - R1 or P1 does not boot or does not end with `exit=0`;
  - or compare says DIFFERENT.

  Then return the outputs. The builder reads them and says whether the RNG fallback applies (R209 Q1). If it does,
  the owner runs block 2b with the variant the builder names, after renaming the failed folders:
  ```
  mv ~/s01-scratch/runs/R1 ~/s01-scratch/runs/R1-random; mv ~/s01-scratch/runs/P1 ~/s01-scratch/runs/P1-random
  S01_RNG=builtin bash ~/s01-scratch/bin/s01-rr.sh R1 2>&1 | tee ~/s01-scratch/console-R1-builtin.txt
  bash ~/s01-scratch/bin/s01-rr.sh P1 2>&1 | tee ~/s01-scratch/console-P1-builtin.txt
  bash ~/s01-scratch/bin/s01-rr.sh compare R1 P1 2>&1 | tee ~/s01-scratch/console-compare-R1-P1-builtin.txt
  ```
  The second fallback is the same with `S01_RNG=none` and suffix `-builtin` on the renamed folders. A replay always
  uses its recording's variant (`rng.txt`); blocks 3 and 4 then use the same one.

## Block 3: R2 then P2 (about the same as block 2)
```
cd ~/dev/crashlab
bash ~/s01-scratch/bin/s01-rr.sh R2 2>&1 | tee ~/s01-scratch/console-R2.txt
bash ~/s01-scratch/bin/s01-rr.sh P2 2>&1 | tee ~/s01-scratch/console-P2.txt
bash ~/s01-scratch/bin/s01-rr.sh compare R2 P2 2>&1 | tee ~/s01-scratch/console-compare-R2-P2.txt
```
If block 2 needed a fallback, prefix R2 with the same `S01_RNG=...`. **Expect:** the same as block 2.

## Block 4: the traceprinter decode, then G (estimate 1-3 hours, mostly G)
Only if P1 replayed and compare said IDENTICAL.
```
cd ~/dev/crashlab
. ~/qnx800/qnxsdp-env.sh
bash ~/s01-scratch/bin/s01-rr.sh decode 2>&1 | tee ~/s01-scratch/console-decode.txt
bash ~/s01-scratch/bin/s01-rr.sh G 2>&1 | tee ~/s01-scratch/console-G.txt
```
**decode:**
- It runs the licensed host traceprinter twice on R1's `M5.kev` (R209 Q6), checks that the two texts are identical,
  and finds the one SYSTEM MMAP event that maps simd's code (offset 0, executable).
- From that it computes `on_tick`'s address and its first 8 bytes from simd's ELF.
- **Expect:** a line `result=ok simd_pid=... text_vaddr=0x... on_tick_vaddr=0x... first8_le=0x56415741e5894855`.
  The last value is fixed by the binary: the builder ran the same parser on the committed run's decode and got
  `text_vaddr=0x3284a82000`, `on_tick_vaddr=0x3284a89880`. R1's addresses will differ, since the guest places
  programs at random addresses.
- **Stop if:** decode prints `result=refused`; G can't run then.

**G:**
- **What it does:**
  - gdb (`gdb -batch -nx -x cmds.gdb`) starts the replay of R1 through `target remote | exec qemu-system-x86_64 ...
    -gdb stdio -S`;
  - it sets a breakpoint at `on_tick` that stops only where the 8 bytes at `$pc` are simd's;
  - it continues to hit 1, then hit 2, then runs `reverse-continue`;
  - it prints `rip`, the bytes and QEMU's `info replay` (the instruction count) at each point;
  - then `monitor quit`.
- **Expect:** after `reverse-continue`, `rip` equal to `on_tick_vaddr` and an instruction count equal to hit 1's.
  The QEMU docs say a reverse continue replays from a snapshot made when gdb connects (`start_debugging`), so it is
  the slowest step. Whatever happens is the result; the card asks for it "as it happened".
- **If** gdb prints a snapshot error (the blkreplay/snapshot combination the card warns about), it stops there. That
  is a result too: return it. A version with the docs' `rrsnapshot` and a qcow2 overlay needs a new recording, and
  the lead decides on it after this.

## What to return after each block
Nothing needs pasting. Tell the builder which blocks ran and anything that looked wrong. The builder reads
`~/s01-scratch/runs/<step>/summary.txt` and the console files, which the sandbox can read. If you prefer, paste the
`summary.txt` lines (the last lines each step printed).

## Resources
- **Memory:** one QEMU at a time, 1 GiB guest; the script refuses if another QEMU runs or less than 4 GiB is free.
- **Disk:** the script refuses with less than 10 GiB free under `~/s01-scratch`. The image copy is about 160 MB. Each
  run folder holds a raw serial log (a few tens of MB, it carries the hex dumps) and the `.kev` (about 6 MB). Each
  recording's size is a result of this card. Expected total well under the 20 GB limit.
- **Folders:** nothing is deleted; a step's folder is never reused (to repeat a step, rename its folder with `mv`).
  The owner may remove `~/s01-scratch` after the card closes.

## After the owner's blocks (the builder, in the sandbox)
1. **Read every summary.** Check:
   - the image hashes after each run;
   - the record and replay comparisons;
   - the wall times and RSS, and the cost ratios against N and N1.
2. **Copy into `docs/evidence/S-01/part1/`:**
   - each step's `command.txt`, `env.txt`, `summary.txt`, `time.txt`, `dumps.txt`, `ktrace.txt`;
   - the compare and decode outputs, and the gdb log;
   - with `$HOME` written as `~`.
   No image, `.kev`, recording or raw serial log is committed (R209 Q4); their sizes and hashes are in the summaries.
3. **The verdicts (needs a lead ruling first, below).**
4. **The record/replay table (A1), then `report.md` (A7).**

## Question for the lead, before the verdict step (it doesn't block blocks 0-4)
`checker/check.py matrix` first runs the run gate: a6 on the run folder (`checker/evidence_in.py:253-276`). a6
accepts only a complete lab run folder, the one `host/qemu-run.sh` writes under `docs/evidence/<card>/runs/`. It
requires `env.txt` with the qcc block, `commands.txt` with the `make` line, `result.txt` and `dumps.txt`, the locks,
and the clean-tree stamp. A scratch run folder outside the repository can't meet that without imitating those
records, which the builder won't do. So the checker as shipped gives every row of N, N1, R and P INCONCLUSIVE ("the
run gate did not accept run ...") for a reason that has nothing to do with the plant.

**Proposal:**
- A throwaway driver in `scratch-copies/`, run in the sandbox, over an unchanged `git archive checker-v7` copy. It
  calls the checker's own `evidence_in.read_run`, `read_row` and rules, exactly as `judge_run` does
  (`checker/check.py:61-110`), with the run gate not run.
- It is first run on the committed run `matrix-logblock-20261119T175705Z` (whose gate passes), and must reproduce
  `docs/evidence/T-04d/verdicts/matrix-logblock-20261119T175705Z/matrix.json` cell for cell before it judges any
  scratch run.
- Every verdict it gives is labelled "checker-v7 rules, run gate not run".

**Alternatives:** (b) report only the plant-trace comparison and no verdicts; (c) the lead names another way.
