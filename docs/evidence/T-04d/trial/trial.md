# T-04d R199: the trial run `lab-20261119T153608Z`: trial, not evidence of any verdict

R199: one `make lab` and its decode, after the owner's checker-v7 tag (`d416d11`) and before LAB_FREEZE 3. It shows on
QNX what milestone 1 could test only on the host. Its verdicts were compared with T-04c's records, but they count for
nothing in this card's acceptance. The run folder is `docs/evidence/T-04d/runs/lab-20261119T153608Z/` (where
`make lab` puts every run of the card), and this card's acceptance will name its own runs, never this one.

## How it ran
- **The owner, outside the sandbox, as `prerun.md` set out:**
  - `make lab` -> exit 0, `qemu-run: COMPLETE (end marker seen; guest shut QEMU down; all dumps match the manifest)`
    (`make-lab.txt`);
  - `make ktrace-decode RUN=lab-20261119T153608Z` -> exit 0, `decoded rows: C6 C7`, both passes identical
    (`make-decode.txt`, `decode.txt`).
- **The build:** at `840c7ea` (the pre-run commit), `git_modified_tracked_files=0`. simd's SHA-256 is
  `3fa1ffb720d42592...`, a new binary with R166's markers.
- **The builder, inside the sandbox:** `python3 -I -B docs/evidence/T-04d/trial/trial_report.py
  docs/evidence/T-04d/runs/lab-20261119T153608Z build/ktrace/lab-20261119T153608Z
  docs/evidence/T-04d/trial/lab-20261119T153608Z` -> exit 0, 2 CHECK FAIL (`trial-report.txt`). The script was
  committed before the run.

## R199's questions, answered from the trial
| Question | Answer |
|---|---|
| Does tracelogger record the User class? | **Yes.** The lab's own `tracelogger -d1 -E -w -c -k 64 -b 256 -F 2` records it: C6 holds 702 USREVENT lines, C7 703, all with event 1000 or 1001 |
| How does traceprinter print a user event (pid and tid)? | **No pid or tid on the line.** `t:<cycles> CPU:<n> USREVENT        :EVENT:<event>` then `        , d0:0x<8 hex> d1:0x<8 hex>` (604 of each row's events), or, when d0's bytes up to its first NUL byte are all printable, `         STR:"<those bytes>", d0:0x<8 hex> d1:0x<8 hex>`. C6 has 98 of those: cycles 32 to 126, one character each, `"` and `\` included, and `STR:""` for d0 = 0, 256 and 512. C7 has the same 98, plus its F5 fault mark (d0 = 0), so 99. The thread is the one last seen running on that CPU: simd's thread 1 for every marker |
| Markers per cycle | **Exactly one cycle mark per cycle**, 0 .. 700, in both rows ("1: 701"). The fault marks equal simd's FAULT lines: C6 `[(300, F1)]`, C7 `[(0, F5), (300, F1)]` |
| Dropped buffers, with tracing on | **None.** Every CPU's CONTROL BUFFER numbers run from 1 with no gap: C6 197 and 181, C7 183 and 188. Both captures `state=ok`, `usable=yes`, `overall=OK` |

## R199's stop conditions: not hit
- **No dropped buffer** (above).
- **No verdict differs from T-04c's records:**
  - checker-v7's 55 cells (rows C1-C9, I1, I2) equal the owner's checker-v7 baseline and T-04c's lab run record
    (`docs/evidence/T-04c/verdicts/lab-20261118T222336Z/matrix.json`);
  - every TEST line's verdict equals T-04c's lab run's;
  - `TESTS total=15 pass=15 fail=0 inconclusive=0`;
  - a6 PASS (acceptance), rule 9 included.
- (Information) R198's B1 on the trial run: SAME, every one of its 15 sections through its own core and `1eb4440`'s.

## The finding: the decoder refuses traceprinter's real form (the 2 CHECK FAILs)
- **What happened:** `host/ktrace.py filter` exits 2 on both rows: "a USREVENT line in no form this program reads".
  So `check` never ran on them, and the marker check (M1-M4) and the cross-check have no result from the lab's
  decoder. This is the fail-closed refusal milestone 1 built in.
- **Why:** the decoder's `USREVENT_RE` expects the SAT guide's form, `USREVENT:EVENT:111, d0:...`, with an optional
  comma right after the event number. traceprinter 1.02 prints the padding before the comma, and sometimes the
  `STR:"..."` field. The trial shows these forms, and nothing else, on all 1 405 user events.
- **What it needs:** a change to `host/ktrace.py`, a lab file, so it must come before the freeze, which is for the lead
  to rule (`prerun.md`).
- **What I would propose:**
  - read exactly the two forms the trial shows: the event number, then either `, d0:` or `STR:"...", d0:`, then
    `d0:0x<8 hex> d1:0x<8 hex>` at the end of the line;
  - stricter, and optional: a `STR` text must equal d0's own bytes up to the first NUL;
  - tests from the trial's real lines;
  - the stricter refusal of any other form stays.
- **Preview, information only** (`preview/`; not the lab's decoder; nothing under `host/` changed): a scratch copy of
  `host/ktrace.py` with only `USREVENT_RE` widened to those two forms (`preview/parser.diff`), run on the trial's two
  texts.
  - C6: `trace: COMPLETE`, `markers: AGREE` (701 cycle marks, 1 fault mark), `crosscheck: AGREE`, A2 PASS, A4 PASS
    no_block.
  - C7: `trace: COMPLETE`, `markers: AGREE` (701 cycle marks, 2 fault marks), `crosscheck: AGREE`, A2 PASS, A4 PASS
    block_covers_break: the control thread's 53-byte write waits from cycle 507 to 515 in the kernel trace (simd: 507
    to 515), covering the checker's K2 first break at 511.
  - The C6 thread-state refusal seen on T-03c's run (`try-t03c-lab.txt`, stated in `prerun.md`) did not happen in this
    run.

## Information (not required by R199)
- **The markers' cost, in emulation:** the median time from a cycle's timer pulse to simd's TimerSettime entry is
  21 532 ns (C6) and 22 359 ns (C7) in the preview. Four earlier traced rows measured 16 268 to 18 287 ns: T-05's C6
  and C7, T-03c's C7, and logblock's M5. The cycle mark's kernel call lies in that interval. This is one run, not a
  controlled comparison.
- **The trace sizes** are like the earlier runs': `.kev` C6 6 091 943 bytes and C7 5 976 135, against T-04c's 6 116 615
  and 5 983 623.

## What this trial does not show
It is one run, in emulation (QEMU 8.2.2, TCG, on this laptop), under the scenarios' assumptions: one control cycle is
10 ms of simulated time; lidar latency 2 cycles; log latency 8 cycles in f5.scn; braking limit 2000 mm/s^2; lease 10
cycles; the thresholds in `checker/thresholds.json`. A PASS says only that no rule broke in that run. The preview is a
scratch decoder's reading, not the lab's. Whether the C6 thread-state refusal returns in later runs is not known. As a
trial, it is evidence of no verdict of this card.
