## S-01 report

Four spike questions, answered from commands and their output, for the v1.0 lab cards (T-07, T-11, T-12):
1. Record/replay of our QNX image under QEMU: does it work, and what does it cost? (part 1, A1)
2. The SDP inventory (part 2, A2).
3. simd's own timing records (part 3, A3).
4. Contract v4's allowances and the controller candidates (part 4, A4).

Part 5, the 2D plant design study, is A6.

Rulings: R209 (plan), R211 (stop 1), R212-R216 (part 1). Builder: Opus 5.5 (the card names Opus 5.5 / high). No tracked
file outside `docs/evidence/S-01/` changed in any builder commit (A5).

Every QEMU run was the owner's, in the Ubuntu terminal, from scratch scripts in `~/s01-scratch/bin/`. Each owner
block began by checking the scripts' hashes against the committed copies in `scratch-copies/`, and the readout checked
F3/F4's again (`readout-1c.txt` §1). The builder ran no QEMU: the sandbox refuses the AF_UNIX monitor socket. Nothing
is pushed.

| Step | Exit code | Result |
|---|---|---|
| Plan (`078d43c`, R209) | - | OK'd with rulings |
| Stop 1: parts 2-4, reading only (`6c1235f`; `stop-1.md`) | 0 | A2, A3, A4 tables; the suite at HEAD failed on `locks/card = S-01`, resolved by R211 |
| Stop 2: part 5 (`170b15a`; `stop-2.md`) | 0 | `plant-2d.md`; prototype SAME on all 4 committed runs tried (35/35 sections); 5 of 6 seeded changes DIFF, `width0` SAME by design |
| Part 1, the owner: N, N1, R1, P1, R2, P2, decode, G (`297c4de`; `prerun-part1.md`; R213) | 0 each | boots, records, replays IDENTICAL; verdicts move at `shift=auto` (pass=2 fail=3 against pass=4 fail=1); reverse step `E14` (no snapshot) |
| Part 1b B1, the owner: N1b, N1c, baseline (`7c4a663`, `64a121d`; R215) | 0 | HEALTH-LIMITS line committed; the one-CPU STALL comes and goes |
| Part 1b chain, the owner: Rs0, Ps0, Rs1, Ps1 (stopped in Ps1) (`e2e5b22`) | 124 / 0 / 124 / - | no boot past "Unable to access /dev/hd0": **confounded by `sleep=off`** (R216) |
| Part 1b finish, the owner: Rs2p, Ssauto, Qsauto, decode, G (`part1b-finish.md`) | 124 / 1 / 1 / refused / - | Rs2p confounded (R216); Ssauto stopped by the vmdk migration blocker |
| Owner trials T1 and T2, 120 s each (`8951508`; `part1c.md` §3) | - | trial, not evidence: `sleep=off` alone stops the disk being found |
| Part 1c F3, the owner: qsetup, Snautoq, health, Qnautoq, compare, decode, G (`readout-1c.txt`) | 0 each | `qsetup=OK`; compare IDENTICAL; `result=ok`; **reverse_step=PASS**; pass=2 fail=3; health FAIL (both limit sets) |
| Part 1c F4, the owner: the sweep, shifts 0/1/2, select, B3 (`readout-1c.txt`, `part1c/sweep/summary.txt`) | 0 each, 4029 s | every record complete, every replay IDENTICAL; pass=4 fail=1 everywhere; `candidate=2`; Rn2b, Rn2c IDENTICAL, health_select PASS |
| The readout and the R212 driver (`s01-1c-readout.py` -> `readout-1c.txt`) | 0 | driver reproduced T-04d's `matrix.json` byte for byte first; fixed shifts 25/25 cells equal N1's |

Acceptance:
- **A1 PASS:** `a1-record-replay.md`, made from `readout-1c.txt`
  (`python3 -I -B docs/evidence/S-01/scratch-copies/s01-1c-readout.py`, exit 0) and part 1's records.
  - **What it holds:** the exact QEMU command lines, and a go/no-go for each row (boots, records, replays, plant
    trace identical, `.kev` identical, verdicts match normal, cost, reverse step), for each configuration:
    - `shift=auto` (part 1 and F3);
    - shifts 0, 1 and 2.
  - **In short:**
    - Every configuration without `sleep=off` boots, records, and replays with plant trace and `.kev` IDENTICAL.
    - At `shift=auto`, verdicts move (TEST pass=2 fail=3; driver 18 of 25 cells equal N1's), with or without the
      snapshot.
    - At shifts 0, 1 and 2, the verdicts equal the normal one-CPU runs: TEST pass=4 fail=1, row for row; driver 25 of
      25 cells.
    - Shift 2 is the candidate. Its two extra recordings replay IDENTICAL and pass the selection limits.
    - The reverse step passes at `shift=auto` with the qcow2 snapshot. It was not attempted at shift 2.
    - Cost against N1 (123,939 ms):
      - record 1.05-1.10x at fixed shift (1.12x at `auto`);
      - replay 5.22-5.84x at fixed shift (3.43-3.55x at `auto`);
      - recordings 242-294 MB (142 MB at `auto`).
  - **The two-CPU line:** "**`-smp 2` under record/replay: not documented, so not attempted (R214).**" The full quote,
    with the commands that looked, is in `prerun-part1b.md` §1 and is reprinted in `readout-1c.txt` §10. No `-smp 2`
    run exists (`runs/smp2` absent; `s01-rr-1c.sh` has no such step).
- **A2 PASS:** `sdp-inventory.md` (made by `bash docs/evidence/S-01/scripts/sdp_inventory.sh`, exit 0, output in
  `sdp-inventory.txt`).
  - Every scope-2 item has a path, or "absent" with the command that looked.
  - Absent:
    - HAM: no program, library, header or package;
    - an API named "process introspection" (the closest is `/proc`'s `DCMD_PROC_*`);
    - a host `libtraceparser`.
  - Present: libsecpolev (15 functions), `secpolgenerate` (target), the procmgr events, tracelogger, traceprinter 1.02, SDP 8.0 (package build 141; gcc buildversion 8.0.500; the owner's reading 8.0.5), and QEMU 8.2.2.
- **A3 PASS:** `timing-records.md` (made by `python3 -I -B docs/evidence/S-01/scripts/timing_records.py`, exit 0;
  output in `timing-records.txt`).
  - It names the fields from `docs/trace-format.md` and cites committed run `matrix-logblock-20261119T175705Z`.
  - `wall_ns` is on every TRACE line. The deadline is not recorded, but lateness against it can be rebuilt from
    `wall_ns` alone.
  - Eight gaps are listed for the spec.
- **A4 PASS:** `allowances.md`. It has 21 allowance rows covering contract v4's allowance clauses with their lines. Its
  12 controller items are each labelled "candidate". The R209 per-reply finding is stated.
- **A5 PASS:**
  - `git status --short` before this commit lists only paths under `docs/evidence/S-01/`.
  - For each of the 9 builder commits since `078d43c~1`, `git show --name-only` lists no path outside
    `docs/evidence/S-01/`. The command is `git log --invert-grep --grep='^lead:'`, then `git show --name-only` for
    each commit, filtered with `grep -v '^docs/evidence/S-01/'`; it prints nothing.
  - The lead's own commits changed `docs/tasks/S-01.md`, and the owner's R211 commit set `locks/card` back to `T-04d`.
- **A6 PASS:** `plant-2d.md` answers every scope-5 bullet; its map gives the section for each. The prototype's table is
  `plant-2d-prototype.txt`, made by `python3 -I -B <scratch>/plant2d_proto.py <four run folders>`. The command is the file's third line; the
  committed copy in `scratch-copies/` is byte-identical. It lists all four committed runs tried, each SAME: lab 15/15, sim 10/10, logblock
  5/5, reference 5/5. The mutants are in `plant-2d-prototype-mutants.txt`.
- **A7:** this file.

Tests:
- **Run 1** (with this commit's files in the tree except this line's counts; full output in
  `build/s01/1c/report-suite1-*.txt`, not committed): host-test PASS (1368 tests, 0 skipped), T-04b tools PASS (42),
  T-04d tools PASS (7), hero-test PASS (56), every exit 0.
- **Run 2** is `report-suite.txt`. It was made after this file was finished and read before the commit, which came in
  a separate step.

Tool versions and exact command lines:
- **The QNX SDP:** 8.0, base package `8.0.0.00141T202311271501L`, gcc host package buildversion 8.0.500; the owner's
  reading 8.0.5.
- **QEMU:** `/usr/bin/qemu-system-x86_64` 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18).
- **`qemu-img`:** 8.2.2, not in `locks/host-tools.lock`; a reported deviation, used for scratch only (R214 Q4).
- **traceprinter:** 1.02 (host, licensed; the owner ran it).
- **qcc:** not used; S-01 built nothing.
- **Host:** WSL2, `Linux 6.18.58.1-microsoft-standard-WSL2 x86_64`; Python 3.12.3 (`/usr/bin/python3`) for the scripts.
- **Command lines:** every QEMU line is in `a1-record-replay.md` and in each step's `command.txt`. The owner's blocks
  are in `prerun-part1.md`, `prerun-part1b.md`, `part1b-finish.md` and `part1c.md`.

Hashes (SHA-256):
- **Emulator and tools:**
  - `qemu-system-x86_64`: `8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854`
  - `qemu-img`: `634320b91165669917123e8e79cce1c4d00cee0a4aa4d662d7c0a8186479b3fb`
  - `traceprinter`: `dfbda5858d4438ef1b7bc9b9eb9edcf99ba5ce46be3a249b4887dfae74d34a0c`
  - the decode's `simd` ELF: `3fa1ffb720d425926a04fb51db08af822d04aa43296e851d896bea475f72f5e2`
- **Image copies** (equal to the T-04d logblock run's manifest before and after every run):
  - `ifs.bin`: `c1343948464ce069cd1e30244509863d66e2c3c894801df146ea3a03ee403e2b`
  - `disk-qemu.vmdk`: `75cd44cc1fd900a81f8f662e989a97f71303024fe645dcde88a97218372220e3`
  - `disk-qemu`: `cc1cca6cd7e80b412e503357df57623edd68affbd705da5448cbc9c5bff5a559`
  - the qcow2 copy: `6338a67047443edf80c331d21b9677206fad964b36afa43790b977368fac1bca`
- **Scripts** (`scratch-copies/`, each headed "throwaway, not product code"):
  - `s01-rr.sh` (part 1): `76c734f9d16ebd8573cd961b7cc37f39b927047d9351f55959cf3c07bc4627b8`
  - `s01-rr-1b.sh`: `c3278523fd77c58b8934894628ff3cda0cedde61b9e80a88b8ab3447911982c3`
  - `s01-rr-1b-probe.sh`: `a4a59236f0afe9c445b6639fc36f900f96555852697e5a867da33b2301c2570a`
  - `s01-rr-1b-q.sh`: `9402ad11b5af4c23aceb1c0158e4210ec48227c333cd9b547d3fe4bfcf774db1`
  - `s01-rr-1c.sh` (F3, F4): `d338fc19d4e4ebf1fdd55c5a2aa302e2372d356453c8f23bc746089e6fab37b4`
  - `s01-1b.py`: `2958bd0ace428350d55fce5699273a367e4b19dab226de1c15d88599cbb3b4ef`
  - `s01-verdicts.py`: `4ad28d3fec3489232df664133cbaf28972340400074411c9ca91a3bec4363b6a`
  - `s01-1c-readout.py`: `c191d24c5c4c19874553b6c7dd309c1562f085779902ba798beda786f08b5fc9` (R220, 2026-11-22: was
    `414d0a03ffaa11cdf2baf70225ba28d8e2ed25ebee69f1079aef4e5974b8f002`. Its leftover-path check now builds the home
    folder's parent from HOME at run time instead of spelling it, because A5 item 4 counted the spelled string. The
    search is the same; only the message changed. Rerun on the same scratch folders from a clone at 8951508:
    `readout-1c.txt` differs only on line 53, the message, and the rerun's `part1c/` records equal the committed
    ones. See `docs/evidence/P-01/a5-followup.md` §3.)
  - `plant2d_proto.py`: `5798153c4772a98a3a3d009504806e2810266a4622a305531336a6f8c5d52a21`
- **Run outputs:** every recording, `.kev` and serial log is hashed in its step's `summary.txt`. Every file in every
  F3/F4 scratch folder is in `part1c/listing.txt`.
- **The checker:** checker-v7 (`check.py` `250ceb19…`, `rules.py` `dbdc4784…`, `thresholds.json` `d677b9dd…`),
  listed in `readout-1c.txt` §9.

Commit: the commit that adds this file, on top of `8951508` (not pushed).

Model / effort used, and any escalation: Opus 5.5 throughout (the card: Opus 5.5 / high); no escalation.

Assumptions every verdict depends on:
- In emulation:
  - QEMU 8.2.2, TCG, one virtual CPU, `-cpu max`, 1 GiB;
  - the host is WSL2 on the owner's PC, kept idle during the runs;
  - the guest RNG is seeded from the host's `/dev/urandom`.
- The image is T-04d's `matrix-logblock-20261119T175705Z`, unchanged. The workload is the logblock matrix M1-M5.
- Health follows `prerun-part1b.md` §2: the frozen R33a limits, and R215's HEALTH-LIMITS line for the selection.
- The TEST lines are lab_test's. lab_test's C4/C8 checks have no progress check (O-S01-1, R213).
- The driver's verdicts are "checker-v7 rules, run gate not run" (R212). They only compare runs with each other and
  are never evidence of a verdict.
- No result here says anything about real hardware timing.

UNVERIFIED (not run or not checked):
- **Mechanisms:**
  - why `sleep=off` stops the image finding its disk;
  - what this binary's `sleep` default really is: the man page and the binary's strings disagree (`part1c.md` §4);
  - why the verdicts move at `shift=auto`;
  - the cause of the one-CPU STALL, and why no fixed-shift recording has one;
  - why the timed-out part-1b records ended at about 94-95 % of their cap.
- **Snapshot and speed:**
  - which of the two `init` snapshot entries loadvm used, and why there are two;
  - the virtual CPU speed at `auto` (about 125 instructions/µs only if G's two hits are consecutive 10 ms ticks).
- **Not run:**
  - the reverse step at the candidate shift 2;
  - decode and G at fixed shifts;
  - `-smp 2` under recording (not attempted, R214);
- The R212 driver's cells under the real run gate: the gate was not run, by design.

Deviations from the card and open questions:
1. **The reverse step at the candidate shift was not attempted.**
   - R213 item 2 says to use the candidate if one exists. R216 put F3 (at `auto`) before F4, which found shift 2.
   - So R213 item 3's "a shift passes items 1 and 2" is met for item 1 only. Item 2 passed at `auto`.
   - **For the lead:** is a shift-2 snapshot recording plus G (new step names) wanted?
2. **R214's condition on R213 item 3** (recorded runs meet the frozen limits):
   - At shift 2, Rn2 fails frozen H1 (lateness 14.62 ms, 10-tick window 115.2 ms, both in M3). Rn2b and Rn2c pass.
   - Rn0 fails frozen H1 too; Rn1 passes.
   - For comparison, the one-CPU normal runs N1 and N1b fail the frozen limits (one STALL each), and N1c passes.
   - **For the lead and the spec card.**
3. **Replay costs more at fixed shift than at `auto`**: 5.2-5.8x against 3.4-3.5x of N1. Recordings are 242-294 MB
   against 142 MB. Reported only.
4. **The confounded part-1b results** (Rs0, Ps0, Rs1, Ps1, Rs2p) stay in the repository as records
   (`part1b/chain-stopped/`, `part1b/f2/`, and the builder-written `part1c/chain-1b-summary.txt`). None is evidence
   about fixed shift (R216).
   - R216's lesson: a changed QEMU option, even one believed to be the default, is a variable. Part 1b should have
     kept part 1's exact `-icount` options and changed only the shift.
5. **The correction to `prerun-part1b.md` §1** is in `part1c.md` §4; the committed file is not edited (R216). Its
   "Part 1 therefore ran with sleep off" is wrong for this binary: T1 (no sleep option) boots, T2 (part 1's line plus
   `sleep=off`) does not.
6. **The trials.** T1, T2, the owner's `sleep=off` snapshot trial and the builder's sandbox trials are labelled "trial,
   not evidence" (`part1c.md` §§2-3, `part1b/qtrial/`, `trial-1b.txt`, `trial-1c.txt`).
7. **Other deviations:**
   - `qemu-img` outside the host-tools lock (scratch only, R214 Q4).
   - The read-only scripts are in `scripts/`, not `tools/` (accepted, R211).
   - **Inherited labels:** `s01-rr-1c.sh` still prints "s01-rr-1b:" and "chain step" in its console lines, and
     `stopped_by=guest` means only "QEMU had already ended" (`part1b-finish.md` §2). There is also a cosmetic "No such
     file" message (`part1c.md` §5). None changes a result.
8. **Carried to the spec (R184), already ruled:**
   - HAM absent (F8 on hold);
   - per-reply log delays and lidar age (contract v5);
   - the timing gate's measure;
   - controller candidates C1-C8;
   - O-S01-1;
   - S01-2 (checker-v7's run gate does not hold matrix sections to S5; the Codex pack for Gate A).

Mistakes this round:
- **Part 1b's `sleep=off`.** I proposed writing it out as "the default", on the man page alone. It confounded every
  part-1b fixed-shift record and cost the chain's hours.
  - Caught when T1/T2 isolated it (R216).
  - Redone as F4 with no sleep option.
- **The sandbox trial.** I proposed a sandbox QEMU trial of Ssautoq. My own notes already said the sandbox refuses
  AF_UNIX sockets; it failed at once.
  - I stopped, and the owner ran the trial.
- **The `&` suite.** I started a suite with `&` in a foreground command once more (part 1c pre-run), and it was killed.
  - Re-run in the background before the commit.
- **The readout script.** It was tried once (`build/s01/1c/readout-try1-out/`) before the recorded run, per CLAUDE.md.
  The try found no fault in the results. Two output improvements went into the recorded run: verdict lines for the
  part-1b compare/health steps, and the auto-against-auto cell count. Sections 1-7 are identical between the try and
  the recorded run.

Lessons for CLAUDE.md (owner applies):
- When a run is repeated with one variable changed, keep every other option of the earlier run byte for byte, even an
  option documented as the default. Show the word diff of the two command lines before the run (R216).
- Before proposing any sandbox trial, check the sandbox's known limits in the notes: here, AF_UNIX sockets, which
  QEMU's `-monitor unix:` needs.

The owner's first step: give `docs/evidence/S-01/report.md` and `a1-record-replay.md` to the lead for triage (nothing to
run).
