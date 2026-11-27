# S-02 stop H: host experiments E4, E6, E2h and E7's join script

Builder: Opus 5.5 / xhigh. Card `docs/tasks/S-02.md` with R299 (plan ruling, `1ae93cd`). Instruction: NEXT.md number 40
(2026-11-27). A fresh session started from the resume note; compaction: none. Stop H of the plan (section 4, item 1).
No QEMU, no owner build, no network. Every file of this stop is under `docs/evidence/S-02/`; `locks/card` stays `T-04f`
(R299 Q1). E6's files were written by a fork of this session (same model), read here before the commit.

## 1. Commits and record runs
- `d2e41d9` (scripts, before any record run): `scratch/` e4_records.py, e2h_rows.py, e6_scn.py, e6_ddmin.py,
  e6_readout.py, e6_redgreen.py, e6_hunt.scn, e6_min.scn, e7_join.py, and `tools/test_e6_scn.py`, with the suite on
  that tree (`suite-h1.txt`, `suite-h1-host.txt`, `suite-h1-hero.txt`; the files' SHA-256 in `h1-files.sha256`,
  `sha256sum -c` OK after both suite runs).
- Record runs, each the committed script at `d2e41d9` reading committed records from git's blobs at `--rev d2e41d9`
  (each file's first line holds its command, HEAD and UTC time; its last line the exit status):

  | Record | Command | SHA-256 (first 16) | Bytes |
  |---|---|---|---|
  | `e4/records.txt` | `python3 -I -B docs/evidence/S-02/scratch/e4_records.py --rev d2e41d9` | `bee9aa8eb4ad87ed` | 11583 |
  | `e2/e2h.txt` | `python3 -I -B docs/evidence/S-02/scratch/e2h_rows.py --rev d2e41d9` | `7d9d7ce118ba470d` | 93517 |
  | `e6/readout.txt` | `python3 -I -B docs/evidence/S-02/scratch/e6_readout.py --rev d2e41d9` | `53832713ac9767a4` | 6517 |
  | `e6/redgreen.txt` | `python3 -I -B docs/evidence/S-02/scratch/e6_redgreen.py --rev d2e41d9` | `806dd8f07fdd3c4f` | 1597 |

  E4's and E2h's records print `script_at_rev=same`; E6's two scripts refuse to give a verdict unless their own file is
  the blob at `--rev` (`readout_not_at_rev`). E4's and E2h's records equal their last tries (section 3) past the rev
  line (`diff` of the two outputs with the rev masked, this session).
- This note's commit holds the records above, `e6/trial-changes.txt`, `e7/precommit-run.txt`,
  `e7/precommit-decode.txt`, and the suite on that tree (`suite-h2*.txt`).

## 2. Verdicts so far (pass conditions as approved by R299, none changed)
- **E4=FAIL** (`e4/records.txt`). Items: client FAIL (1 mismatch, in a run with `mutant=none`: F-H1); fault FAIL (4
  mismatches, all in mutation runs); log FAIL (131461 mismatches, all in mutation runs); denied, witness, trace and i1
  INCONCLUSIVE (unreadable sections, F-H3; no mismatch); spawn, exit, manifest, reject and counts PASS. The recount:
  48 lab and matrix folders, 35 not descending from `d5aceed`, 16 of those also not from `e61bfbd`, 13 from `d5aceed`,
  as `docs/spec-v1.md:1140-1141` says; no REJECT line in the 132 committed serial logs (the 133rd folder,
  `T-01/runs/boot-test-20261110T002106Z`, has no serial.log).
- **E6=INCONCLUSIVE** (`e6/readout.txt`): every case PASS (hunt, min, the five refusals, ddmin at granularity 2 and 4
  over the C7 row's 8 accepted log writes), and five parse rules the spec leaves open are needed by the two files
  (OR1-OR5, F-H4). Red first (`e6/redgreen.txt`): with the F2/F3 refusal planted out (one exact match), the tools tests
  fail on `E6T-F2F3`; unplanted, 39 tests pass: `E6-redgreen=PASS`.
- **E2.h=FAIL** (`e2/e2h.txt`; E2's own line comes at stop Q2 with E2q): rows in runs with `mutant=none`: PASS 297,
  FAIL 0, INCONCLUSIVE 2; rows in mutation runs: PASS 153, FAIL 17, INCONCLUSIVE 11.
- **E7: no verdict yet.** The record is the committed `e7_join.py` run on the owner's decode (section 5). A run before
  the commit exists and is not a record (section 3).

## 3. Runs before the commit (A1: please read this first)
R299 and NEXT 40 put each readout's commit before the run it judges. Before `d2e41d9` each readout was tried on the
committed records to find its own faults (CLAUDE.md, T-05: "Try an acceptance script once before committing it").
Those tries are not records. Every change made after a try:
- **E4** (tries at `--rev 1ae93cd`, outputs under `build/s02/`, each overwritten by the next): after the first try,
  (1) the unreadable sections are listed once rather than under every item, (2) each item's mismatches are split into
  runs with `mutant=none` and mutation runs, with `mutant` and `status` columns per run, (3) run folders with no
  serial.log are named. Output only; no item's rule changed. Before the first try, one branch was rewritten (a section
  with no single SCENARIO line is UNREADABLE for every item, not a FAIL of one item).
- **E2h**: after the first try, a row with one of its two sections missing (a `runner.<X>` with no `simd.<X>`, or a
  runner row's `simd.<X>` with no `runner.<X>`) is INCONCLUSIVE; before, it was skipped. The try showed the case:
  `T-03b/lab-20261115T170509Z` has `simd.I1` (never ended) and no `runner.I1`. Stricter: two rows moved to
  INCONCLUSIVE (one in a run with `mutant=none`); E2.h's line was FAIL before and after.
- **E6** (the fork's list, `e6/trial-changes.txt`): one change, the trial mark added to the `E6.open_rule` lines (text
  only). Its tries used `--trial` (inputs from the working tree; every line marked TRIAL).
- **E7: a full join ran before its commit (my slip).** I meant to try the script's "decode has not run" branch, but
  `build/ktrace/lab-20261119T173829Z/` still held T-04d's decode (files dated 2026-11-19 13:50 local time; its
  decode.txt names the C7 trace `d0e9b4ee...c7d1d7`, two identical passes, text `b28c0a89...1c37`), so the whole join
  ran at `--rev 1ae93cd`. Its output is `e7/precommit-run.txt` (one header line marks it NOT A RECORD; the rest is the
  run's output byte for byte), and that decode.txt is `e7/precommit-decode.txt`. It printed `E7.inputs=PASS`,
  `E7.join=PASS` and `E7=PASS`: the chosen line `LOG 312 34 replied 320`, the send and the receive in cycle 312, the
  reply in cycle 320. It decides nothing. `e7_join.py` was not edited after it: the committed file has the SHA-256 that
  run printed (`64797be5a2d72cb22e1e1d7fb7f0bbe69606c57abe3b9277911b8bd11c859288`). Whether the record run on the
  owner's new decode may stand as E7's A1 evidence after this is the lead's ruling (Q-H3).

## 4. Findings and questions for the lead
- **F-H1 (E4.client) A CLIENT line outside the documented form, in a run with `mutant=none`.**
  `T-03c/lab-20261116T212748Z` `simd.I1`: `CLIENT 4 device=log access=? pid=1126422 uid=1000 gid=1000 type=default__ctl`.
  It is the first T-03c lab run, which `docs/trace-format.md` (CLIENT row) names as the one that met a stat connect
  (R131 #1); the documented values are `r|w|rw|none`. The spec's "From T-03c simd records a CLIENT line ... for every
  granted open" (`docs/spec-v1.md:782-784`) and D5.1's "Closed from T-03c's CLIENT form" (`docs/spec-v1.md:1160`) then
  hold for this run's pid, uid, gid and type, with its access field outside the form. Touches D3 and D5.1's wording.
- **F-H2 (E4, E2.h) Every other FAIL comes from the 16 mutation runs** (manifest `mutant=m1` .. `m24`, deliberately
  altered lab builds: no F2/F3 FAULT line where RUN arms one, LOG lines off the documented relation, a controller left
  running, a lease that never expires after F3, an incomplete section). **Q-H1:** are mutation runs inside these
  statements? The approved wording says "every committed lab and matrix run" and the spec's own counts (48, 35, 16)
  include them, so the verdicts above count them. If the lead rules them out, no rerun is needed: the records split
  each item's mismatches and mark each unreadable section of a mutation run. E4 would still be FAIL (F-H1), with six
  items INCONCLUSIVE (denied, witness, fault, log, trace and i1, from F-H3's sections), and E2.h INCONCLUSIVE (two
  rows).
- **F-H3 Unreadable sections in runs with `mutant=none`:** `T-03b/lab-20261115T170509Z` (`simd.I1` never ended, no
  `runner.I1`, `simd.I2` begins inside it) and `T-03b/lab-20261116T021919Z` (`boundary_probe.I1` begins inside
  `lab_test`'s section: R102's close run, which `docs/trace-format.md` says the evidence check refused). By the pass
  condition they make E4's denied, witness, trace and i1 items INCONCLUSIVE, and two E2h rows. The 12 other unreadable
  sections are in mutation runs (`e4/records.txt`, "unreadable sections").
- **F-H4 (E6) Five open rules the two files need** (`e6/readout.txt`, the `E6.open_rule` lines with the parser's
  choice): OR1 F2/F3 have no scenario key and the row's campaign file has no grammar (`docs/spec-v1.md:1662`); OR2 how
  F5 is declared in a v5 file and how `log_latency_ticks` combines with the `log_delay` keys (`:1337`); OR3
  `lidar_latency_ticks` (one fixed L, required today) beside D6.3's per-tick ages (`:1364`); OR4 no ranges for the F6
  keys (`:1660`); OR5 none for the F7 keys (`:1661`). Nine more rules the parser had to choose are listed with
  `needed_by=none`. **Q-H2:** the fork's doubt, which I share: OR2 and OR3 may be "a file has two readings under the
  spec's text", which the pass condition makes FAIL, not INCONCLUSIVE; the readout says INCONCLUSIVE, and the reading
  is the lead's. A note the readout prints and does not judge: a per-tick `lidar_age` ddmin over C7's 701 ticks would
  need up to 351 override lines at granularity 2 and up to 526 for a complement at 4, over D7.4's 256 per kind
  (`docs/spec-v1.md:1641`); the pass condition names the log write count (8), so it is data for D7.4.
- **F-H5 (E2h data) The plan's F5 was wrong about logblock.** No logblock C7 or M5 row ends with a write waiting:
  all 37 have `log_end=0`, and the 22 in runs with `mutant=none` have their last ACCEPT at tick 699 (an `awk` count
  over `e2/e2h.txt`'s rows, this session); in the T-04d C7 row its 8 writes are at ticks 5, 112, 212, 312, 412, 507,
  520 and 620, the last replied at 628 of 700. The committed rows with a write still waiting at the end are the 32 L2 rows (log_client) and
  one M5 row of `T-04b/matrix-ai-patch-2-20261117T225154Z` (`693:end`). So D6.9's "a controller left REPLY-blocked"
  (`docs/spec-v1.md:1509-1510`) is shown in committed rows only by those; E2q (stop Q2) makes its own.
- **F-H6 (E2h data for T-12, not `a_max`)** The latest first ACCEPT tick plus `lease_ticks`, per run with
  `mutant=none`: 13 (1 run), 14 (4), 15 (5), 22 (4), 23 (2), 26 (6), 27 (10) (`e2/e2h.txt`, "data for T-12").
- **Q-H3 (A1 for E7)** section 3's last item.

## 5. The owner's step: E7's decode (no QEMU)
In the Ubuntu terminal app (not VS Code's terminal: R43), with the SDP loaded, at the repository root, after this
note's commit, one command at a time:
1. `git cat-file blob HEAD:docs/evidence/T-04d/runs/lab-20261119T173829Z/ktrace/C7.kev | sha256sum`
   must print `d0e9b4eebb7ca7078a6e02ad409890d2d20b26353bd2687e27fd8e0498c7c1d7  -` (the hash
   `docs/evidence/T-04d/system-profiler.md:85` and the run's `ktrace.txt` give).
2. `sha256sum docs/evidence/T-04d/runs/lab-20261119T173829Z/ktrace/C7.kev` must print the same hash.
3. `make ktrace-decode RUN_DIR=docs/evidence/T-04d/runs/lab-20261119T173829Z`
   It writes only `build/ktrace/lab-20261119T173829Z/` (it first removes that folder, so T-04d's decode there is
   replaced; its decode.txt is kept as `e7/precommit-decode.txt`), decodes C6 and C7 twice each and prints decode.txt.
Then the builder runs, in the sandbox, `python3 -I -B docs/evidence/S-02/scratch/e7_join.py --rev d2e41d9` into
`e7/join.txt`, and compares the new decode's C7 `text_sha256` with T-04d's (`b28c0a89...1c37`).
UNVERIFIED: today's `ktrace-decode` recipe with `RUN_DIR` (the Makefile changed in T-01d to T-01f after the
2026-11-19 decode) was not tried in this session: the sandbox has no SDP and no licence (T-04f lesson).

## 6. Suite
- Before `d2e41d9`: `make host-test` 1560 tests PASS plus the tools folders P-01 56, P-01b 35, P-01c 31, S-02 39,
  SP-01 62, T-01f 3, T-04b 42, T-04d 7, T-04f 4, 0 skipped, exit 0; then `make hero-test` 56 PASS, exit 0
  (`suite-h1.txt`).
- Before this note's commit: `suite-h2.txt` (its lines are in the commit message).

## 7. Not done at this stop
- E7's record run (after the owner's decode). E1, E2q, E8, E5 and E3 come at their stops (plan section 4).
- `results.md` and `report.md` come at the close.
