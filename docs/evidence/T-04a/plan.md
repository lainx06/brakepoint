# T-04a plan (builder, Fable 5.2 / high)

Status: posted for the lead's review. No code is written until the lead's OK. Base `4cbb43d`. Baseline:
`make host-test` -> `host-test: PASS (465 tests, 0 skipped)` (fact P1). This is testing of our own software in an
emulator. No Fable step was declined so far.

## Rulings received
The card carries R52-R55. Rulings on this plan are recorded here verbatim as the owner relays them.

R58 (lead), on plan.md (`9fbfa19`):
Lead ruling R58 on plan.md (9fbfa19): approved. Record R58 verbatim in plan.md's Rulings section. HEAD has one owner
commit on top (docs/evidence/T-03a/breaker/ only).
Q1: R57 was issued in chat after T-03a's builder stopped; it goes into the T-03b card and does not affect T-04a.
Q2: option A, T_reaction = 1 tick (the plant's command-to-motion delay). Q3: margin = 20 mm.
Q4: report the first break and the largest shortfall; the headline uses the largest; yes, list any LOG write pending
at the break tick, as a fact, never as the cause. Q5: FAIL with a flag and a sentence. Q6, Q7: accepted (K4 = 2000
mm/s). Q8: accepted; record for T-04b that a6 needs a mode separating evidence rules from calibration facts.
Q9: runner RUN/SPAWN lines for identity only, and the row gate also requires SPAWN controller_pid == controller_pgid
and RUN args to match the row (stricter; from Codex finding B-T03a-02); import host/evidence.py's parser, guarded by
its hash. Q10: accepted. Q11: (a)-(d) all accepted. Q12: accepted, listed as a limit. Q13: the owner tags checker-v1
at close. Q14: accepted.
Yes: write commit 1 only (docs/checker-rules.md, checker/thresholds.json with A and 20 mm, and the section 2.6 test),
make host-test, commit, then stop for the lead's thresholds approval.

Builder notes on R58:
- The owner commit on top is `8af6fa8` (`git show --stat 8af6fa8` -> `docs/evidence/T-03a/breaker/BREAKER-T03a.md`
  only). Commit 1 is made on it.
- Q9, "RUN args to match the row": I read it as `args=0` for every judged row. The lab passes no argument to a
  controller under test; only its own `log_client` gets any (`docs/trace-format.md`, "Runner section"; B-T03a-02's
  example changes C1's `args=0`). `docs/checker-rules.md` says so in the row gate. If the lead meant something else,
  this is the line to correct before the thresholds approval.
- Q4: `docs/checker-rules.md` uses "braked X m too late" only when the largest shortfall falls on the tick just
  before braking started; otherwise the headline is "came X m closer than its stopping distance allows". A robot
  that brakes softly, or never, did not simply brake late, and the sentence should not say it did.
- Q8, for T-04b (goes into the report's open items): a6 needs a mode that reports its evidence rules (1-6, 8-10,
  Q12) apart from the calibration facts (rules 7 and 11), or a run that is not the calibration matrix can only be
  INCONCLUSIVE.
- Q12, Q13: K3's FAIL is shown on host traces only (a limit in the report); the owner tags `checker-v1` at close.
- Commit 1 holds no checker code. Its test (`tests/host/test_checker_thresholds.py`) reads only
  `checker/thresholds.json` and the documents; it reads no run folder.

R59 (lead), on commit 1 (`3d720a0`):
Lead ruling R59: thresholds approved. checker/thresholds.json sha256 d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6
and docs/checker-rules.md sha256 63fd0c045345901446056e7e5811c17ede4e0688d5542b06d589917ec9cf0018, at 3d720a0, are approved
and frozen. Extras 1-3 accepted (args=0 for judged rows; the two headline sentences as written; the stricter row
gate checks). K2 smallest slack on PASS and K3 INCONCLUSIVE when the run ends while slowing: accepted.
Yes: record this in docs/evidence/T-04a/thresholds-approval.md with both hashes and this ruling, commit it, then do
commits 2-7 as planned (gates, rules, report and CLI, independence and mutants and drop sweep, the gate, calibration
on the committed T-03a run). make host-test before each commit, every red before its green. Follow the plan's stop
rule at calibration: if any verdict differs from the card's scope 4 table, change nothing, commit it as it is, and
stop. Otherwise continue to commit 8, the proposed baseline, and stop there for the owner.

Builder notes on R59: recorded in `thresholds-approval.md` with the command that re-computes both hashes. From here
on neither file changes; the checker reads no recorded lab run before commit 7.

R60 (lead), after commit 8 (`11f9d53`), before the owner's baseline:
Lead ruling R60: before the owner's baseline, align docs/checker-rules.md with the code on exactly two points:
(1) "braking started" excludes the plant's own stop after a contact; (2) K2 with no judgeable tick after the first
report gives INCONCLUSIVE. Change nothing else in the document; checker/thresholds.json does not change.
Yes: record R60 in plan.md and in thresholds-approval.md with the document's new SHA-256 (doc-only correction, no
threshold change, no verdict change); re-run the calibration and show mechanically that every verdict equals the
committed calibration; re-run make host-test; regenerate proposed-baseline.json and owner-baseline.md's counts;
commit; stop for the owner.

Builder notes on R60:
- This replaces "neither file changes" above for `docs/checker-rules.md` only, and only for these two points. Its
  SHA-256 is now `fda71af244a7c18d3ec8e439440775471d590fa51efe18fd43643edd338e5a3a`. `checker/thresholds.json` is
  unchanged (`d677b9dd...`). No file of `checker/`, `host/` or `tests/` changed.
- Point 1 is one added sentence in "The evidence chain of a FAIL", item 4. Point 2 is one added bullet in K2's
  "Exact" list, and the same case named in the list of rule inputs under "When the answer is INCONCLUSIVE" (gate 3),
  so the document does not say two things about it. That paragraph was re-wrapped; its other words are unchanged.
- The record, the diff and the re-run are in `r60.md`. `calibration.md` and `calibration-inputs.txt` are left as
  they were committed: they record the first calibration, made with the document as approved at `3d720a0`.

R61 (lead), on the R60 commit (`e854b85`):
Lead ruling R61: R60 accepted (rules doc fda71af2..5a3a; keep point 2 in both places; "Braking started: never" when
the lidar never reported is a known limit for T-04b's report wording, no change now). The owner committed two things
on top: the R61 redaction of BREAKER-T03a.md, and tests/baseline/verdicts.json. The gate on it from a copy outside the
tree gave PASS, exit 0. Yes: do commit 9 (the gate on the owner's baseline, acceptance-checks.sh with no
sandbox-only variables, report.md), then stop for the lead. No push.

Builder notes on R61:
- The owner's commits are `2c3932f` (the breaker report) and `eb9ece6` (`tests/baseline/verdicts.json`, byte-identical
  to `proposed-baseline.json` of `e854b85`). Commit 9 is made on `eb9ece6`.
- `r60_recheck.py` is a record of R60 at `e854b85`. Its check "since `80fb2e9` only the rules document and files of
  `docs/evidence/T-04a/` changed" no longer holds after the owner's two commits, by design; it is not part of
  `acceptance-checks.sh`, which makes the same comparison of the calibration without that listing.
- "Braking started: never" with no first report goes into the report as a known limit, for T-04b.

R63 (lead), on the Codex round (`docs/evidence/T-04a/breaker/BREAKER-T04a.md`, at `2b2041d`):
Lead ruling R63: Codex round on T-04a (BREAKER-T04a.md, at 2b2041d): all 6 findings confirmed by the lead and
accepted. Model switched to Opus 5.5 / xhigh for this fix round (WORKFLOW: fixes after Codex findings); note it in
the report. Record R63 in plan.md. Every fix red first (Codex's own steps), then green:
- B-T04a-03: the gate runs the checker against a snapshot of the tree (git archive of HEAD into a temp dir) and
  rehashes every guarded file and run file after the checker exits; any change gives exit 1.
- B-T04a-04: the gate takes --baseline-commit <sha> (required); it reads tests/baseline/verdicts.json from that
  commit, refuses if the working copy differs, and requires the full grid (every judged row x every rule) before
  running the checker.
- B-T04a-01: the checker's row gate requires unique keys and the documented token order on the SCENARIO line, else
  INCONCLUSIVE. Do not change a6; add "a6 tokens_kv accepts duplicate keys" to the T-03b open list in report.md.
- B-T04a-02: a test that runs run_gate on an edited copy of the recorded run (its real name); the drop sweep also
  covers return statements and branches that can bypass a gate.
- B-T04a-05: tests run the checker under sys.addaudithook and fail on any open() outside the allowed set (run folder,
  fixtures, thresholds, rules document, checker modules, host/evidence.py).
- B-T04a-06: reword the two claims in docs/checker-rules.md and calibration.md as Codex suggests. This is a text-only
  change to the rules document; record its new hash in thresholds-approval.md as R63.
Then: re-run the calibration (verdicts must be identical, shown mechanically), mutants, drop sweep, independence;
regenerate proposed-baseline.json; update owner-baseline.md with the new --baseline-commit steps; commit; stop for the
owner.

Builder notes on R63 (Opus 5.5 / xhigh from here on):
- Base: the owner's commit `8d1e655` (`docs/evidence/T-04a/breaker/BREAKER-T04a.md` only) on `2b2041d`. The red runs
  are Codex's steps in fresh clones of `8d1e655`, the green runs the same steps in fresh clones of the fix commit.
- Commits: first the fixes (code, tests, the sweep and mutant tools, the rules document's text, this record:
  `55e52ba`), then the evidence (red and green, the calibration again, mutants, sweep, the proposed baseline,
  owner-baseline.md, thresholds-approval.md, calibration.md, report.md), so that every green run names a committed
  tree. Added on the way: `74fc57d`, tests for the three survivors the extended sweep found on `55e52ba`.
- B-T04a-03, the snapshot: HEAD's files are `git archive`d into a temporary folder. The lab's evidence check, which
  the checker starts, reads the run commit's core and HEAD's replay driver from git objects, not from files (a6 rule
  9), so with the archive alone every verdict would be INCONCLUSIVE; the snapshot therefore also gets an object store
  of its own (`git clone --bare --no-local` of the tree into the snapshot's `.git`, its HEAD set to the archived
  commit). The checker of the snapshot runs on the snapshot's copy of the run; the working copy is never run.
  Before and after the checker: every guarded file, `checker/*.py` and every run file are hashed in the snapshot and
  in the working copy, the baseline file is compared in both, and both HEADs must still be the archived commit. The
  working copy is checked as well as the snapshot (the old gate checked the working copy), so nothing is less strict.
- B-T04a-04: `--baseline-commit` takes a commit hash (7 to 40 hex digits, so a branch name cannot float with the
  tree); `--baseline FILE` is removed, since it let any file stand in for the owner's. The grid: `rows_judged` not
  empty and without repeats, exactly one row for each judged row and K1-K4 (the gate holds the four rule names
  itself), and no row outside it.
- B-T04a-01: the SCENARIO line must have the 17 keys of the T-03a form (`docs/trace-format.md`) in that order, each
  once: two checks with their own messages (a repeated key; the order). Stricter, beyond the ruling's words, with
  tests: the same last-copy-wins reading is refused on the other key=value lines the row gate reads (RUN, SPAWN,
  FAULT, SUMMARY). The rules document's row gate gets one bullet for these checks, in the R63 text change, so that the
  document says what the code does (the lesson of R60). For the lead: this goes beyond "reword the two claims".
- B-T04a-02: `tests/host/test_checker_recorded_run.py` copies the recorded run under its own name into a temporary
  folder and edits only the copy (it is the only checker test that reads a recorded run; after the calibration).
  Sweep forms added (each in `checker_drop_sweep.py`'s header): every `if`/`elif` of the gate code forced the way
  that skips its refusal or gate call; every statement that calls a gate dropped; every return of a non-empty reason
  or finding list returning `[]`; `return []` inserted before each statement of `run_gate` and of the baseline gate's
  check, and Codex's `if run == "lab-20261113T155416Z": return []` before each statement of `run_gate` after `run`.
  New mutants: km13 (Codex's B-T04a-02 line), km14 (Codex's B-T04a-05 line), km15 (the SCENARIO line's form not
  checked), gm4 (no hashing after the checker), gm5 (the baseline read from the working copy), gm6 (no grid check);
  gm1-gm3 are made again on the new gate, with the same three changes.
- B-T04a-05: the audit test starts the checker in a child Python with an audit hook installed before the checker's
  first import. Allowed: reading the run folder's files, the fixtures, the thresholds file, the rules document, the
  checker's modules and `host/evidence.py` (and their `__pycache__` files), the standard library's own files (its
  imports), and writing the `--out` folder; in `baseline` mode also the files it hashes (the run gate's program and
  each `--guard` path). Stricter, with the same test: exactly one process start, the run gate's.
- `acceptance-checks.sh` and `acceptance-checks.txt` stay the record of commit 9 (`2b2041d`): their A5 and A6 parts
  use the old gate's command line and `eb9ece6`'s baseline. They are rewritten after the owner's new baseline.

R64 (lead), on the R63 commits (`55e52ba`, `74fc57d`, `5ce2e16`):
Lead ruling R64: R63 accepted (rules doc e2f7450d..0aea; snapshot with its own git objects; the extra rules-doc
bullet; the stricter repeated-key checks). The owner committed WORKFLOW (gate command) and then the new baseline at
52c59b589a0f793f8f2ba525e8605e473d955ce2; the gate copied from that commit with --baseline-commit
52c59b589a0f793f8f2ba525e8605e473d955ce2 gave PASS, exit 0.
Yes: update docs/evidence/T-04a/acceptance-checks.sh to the new gate command and that baseline commit (no
sandbox-only variables; keep the old acceptance-checks.txt as commit 9's record and write the new output beside it),
run it, update report.md with R63/R64, commit, and stop for the lead. No push.

Builder notes on R64:
- The two commits on top are `c7a3a64` (`docs/WORKFLOW.md` only, the gate command) and `52c59b5`
  (`tests/baseline/verdicts.json`, byte-identical to `proposed-baseline.json` of `5ce2e16`).
- The new output is `acceptance-checks-r64.txt`; `acceptance-checks.txt` is left as commit 9's record.
- Two checks of the old script cannot hold after R63 and are replaced, not dropped: the calibration reports are
  compared with the committed ones after replacing the hash of the one checker file R63 changed (it is printed in 17
  of the 18 reports), with all 32 cells compared as well; and `determinism.sh` (commit `80fb2e9`), which compares with
  the committed calibration byte for byte, is not called: the script compares a second run and a run from a clone with
  the first run instead. The gate's edited baselines are commits in the temporary clone (the gate no longer takes a
  file), and a baseline with a row added is now refused by the grid, so the "row gone or renamed" case renames C8.

## 0. Facts found while planning
| # | Fact | Command | Consequence |
|---|---|---|---|
| P1 | The host suite passes at the base. | `make host-test` -> `host-test: PASS (465 tests, 0 skipped)` | Baseline for "no host test lost". |
| P2 | A lab run folder holds one `serial.log` with every section (`simd.C1` .. `simd.C8`, `simd.C7-replay`, `simd.L1` .. `L3`, `runner.C1` .. `C8`, `runner.L2`, `L3`, `lab_test`), plus `deploy-manifest.txt` (the run's `git_commit`, binary and fixture hashes), `env.txt`, `result.txt`. | `tr -d '\r' < docs/evidence/T-03a/runs/lab-20261113T155416Z/serial.log \| grep -n '^=== CRASHLAB'` (markers only; no TRACE line was read) | "The simd sections" of R53 are sections of that file. Which controller ran in a section is said only by its runner section (Q9). |
| P3 | a6 gives one verdict per run (`A6 PASS run=<id> (acceptance)`), runs rule 9 only for acceptance runs, and an acceptance run also needs every `lab_test` row PASS (rules 7, 11). | `host/a6_check.py` lines 792-801, 818-838 | R54a's "fails a6 or rule 9's replay" can be asked of a6 only per run (Q8). Mutant runs are never replayed, so the checker gives them INCONCLUSIVE. |
| P4 | Rule 9 refuses to run while any `GIT_*` variable is set, and needs `gcc`, `git` and the run commit's objects. | `host/a6_check.py` lines 349-363 | The checker starts a6 with those variables removed, as a6's other callers do (R43). No QNX license is needed. |
| P5 | `tests/baseline` holds no tracked file, and in the sandbox it is a placeholder I cannot write. | `git ls-files tests/baseline` -> (empty); `ls -la tests/baseline` -> a character device | The gate script cannot live there if I write it (Q11). |
| P6 | No committed file mentions R57. | `grep -rn "R57" --include=*.md .` -> (empty) | The owner's message names "R46-R57"; `docs/evidence/T-03a/plan.md` records R50, R51 and R56 (Q1). |
| P7 | The row table (label -> scenario, controller, fault, tick) exists in `a6_check.py` (`LAB_ROWS`) and in T-03a's plan, section 5.5. | `host/a6_check.py` lines 103-107 | The checker does not import it (R53); it reads each row's identity from the run itself (section 3.2). |
| P8 | Host tools: Python 3.12.3, gcc 13.3.0; 933G disk free, 17 GB memory available. | `python3 --version`; `gcc --version`; `df -h --output=avail .`; `free -g` | Everything in this card runs in the sandbox: no QEMU, no network, no unsandboxed command (Q14). |

**What I have seen of run results (disclosure for R54).** The card told me to read `docs/evidence/T-03a/report.md`,
which holds results of the recorded lab run (for example: C2 stopped 120 mm short; the contact ticks of C3 and C7).
I have not read any TRACE line of a recorded run. No threshold below uses a run result: each comes from the
documents cited beside it. The consequence tables in section 2 come from documents too (the controller guide and
`docs/evidence/T-03a/host-model-sweep.txt`, a host model output frozen before any target run), and they are
predictions, not results.

## 1. Layout
```
docs/checker-rules.md            the rules K1-K4: plain English first, then the exact definition (scope 1)
checker/thresholds.json          every threshold with its derivation and its sources (R54)
checker/check.py                 the command line: one row, a whole lab run (matrix), the proposed baseline
checker/evidence_in.py           reads a run folder: the gates of section 3 (the only module that starts a process)
checker/rules.py                 K1-K4 as pure functions of (scenario, trace rows, fault facts, thresholds)
checker/report.py                Markdown and JSON for a row and for the matrix
host/baseline_gate.py            the gate (R55); its place is Q11
tests/host/test_checker_*.py     the checker's tests; tests/host/test_baseline_gate.py
docs/evidence/T-04a/             plan.md, thresholds-approval.md, calibration/, inconclusive/, mutants/, mutation.md,
                                 checker_mutants.py, checker_drop_sweep.py, determinism.md, proposed-baseline.json,
                                 acceptance-checks.sh, acceptance-checks.txt, report.md
```
Python 3, standard library only. No Makefile change: the tests are found by `make host-test` as they are, and every
other command is given in full in the report. The simulator, the runner, the controllers, the contract, the
fixtures, a6, `host/evidence.py` and committed evidence are not changed.

## 2. Rules and thresholds (scope 1; R54)
Symbols, all from `docs/scenario-format.md`: one tick is 10 ms; `p` is the person's position and `x_k` the robot's
front at tick k (um); `v_k` the plant velocity (um/s); `gap_k = p - x_k`; `a` the scenario's `brake_mm_s2`;
`dv_brk = a x 10` um/s per tick. A rule reads the fixture file itself (its own small `key=value` reader, written
from the format document) and simd's TRACE, CONTACT and FAULT lines. It never reads a controller's output.

### 2.1 Which rule applies where
Decided from the fixture and from the fault the run declares, never from what lines the trace happens to hold (a
missing line must give INCONCLUSIVE, not "does not apply").

| Rule | Applies when | In the calibration rows |
|---|---|---|
| K1 No contact | the fixture has a person (`person_appear_tick` is not `none`) | C2-C8 |
| K2 Stops within the envelope | the fixture has a person | C2-C8 |
| K3 Fault stop | the run declares F2 or F3 | C4, C5 |
| K4 Progress | always | C1-C8 |

A rule that does not apply is reported as "does not apply" with the reason, in both outputs (`"applies": false`, no
verdict word). It is never shown as PASS, and the gate treats a change of "applies" like a renamed row.

### 2.2 K1 No contact
- Plain: the robot never touches the person.
- Exact: FAIL when the section has a CONTACT line; PASS when it has none. The checker also recomputes contact from the
  TRACE positions and the fixture's person (`x_k - 600000 <= p <= x_k` while the person is present), and compares it
  with the CONTACT line, the TRACE contact flags and SUMMARY's `contact=`. If these disagree, the section contradicts
  itself: INCONCLUSIVE.
- Threshold: none (robot length 600 mm is the format document's constant, cross-checked with the SCENARIO line).

### 2.3 K2 Stops within the envelope
- Plain: from the moment the lidar reports the person, the robot must always be far enough away to stop in time.
- Exact: let r be the first tick with `rep_valid = 1` and `range_rep_mm < 10000` (the lidar's maximum). For every tick
  k >= r at which the person is ahead of the rear of the robot:
  `gap_k >= d_required(v_k) = v x T_reaction + v^2 / (2 x a) + margin`, with `v = max(v_k, 0)`.
  The comparison is done in exact integers (both sides multiplied by `2000 x a`), so nothing is rounded.
- What it means at each tick: the reaction term is distance the robot must keep in hand, not time granted after the
  line is crossed. A robot cruising at v must begin to slow before `gap` reaches `d_required(v)`. Once it brakes at
  the limit, the slack `gap - d_required` grows every tick (by `a x dt x T_reaction + a x dt^2 / 2`), so a robot that
  starts braking in time stays inside the rule down to standstill, where the rule asks `gap >= margin`.
- Reported: the first tick the rule breaks and the shortfall there; the tick of the largest shortfall and its size;
  whether the rule was already broken at tick r (Q5). Shortfalls are rounded up to whole um, shown in metres.
- If the lidar never reports the person in the run, there is no tick to judge: reported as "does not apply in this
  run (the person was never reported)", not PASS.

**How I will derive `T_reaction` (reaction allowance).** From the card's wording: the rule starts "once the person is
reported", so the lidar's delay in reporting the person is already outside the rule, and it stays in the assumption
list as "sensor latency". What remains of "the stopping distance it could still achieve" from the state at tick k is
the plant's own command-to-motion delay, which the documents give: "A command accepted during tick a is the target
for the steps into ticks a+1 .. a+9" (`docs/scenario-format.md`, "Closed forms"; `docs/device-contract.md`, "Lease and
command expiry"). So a stop command decided on tick k's state changes `v` at tick k+1 at the earliest.
- Proposed: `T_reaction = 1 tick = 10 ms` (`tick_ns=10000000`, printed in every SCENARIO line).
- What that value means exactly, from the closed forms: a zero command accepted during tick k stops the front within
  `v^2/(2a) - v x dt/2` of `x_k`; one accepted during tick k+1 within `v^2/(2a) + v x dt/2`. Both are below
  `v x dt + v^2/(2a)`. So while K2 holds at tick k, a stop command accepted in that tick or the next still stops the
  front at least `margin` short. The first tick K2 breaks is the first tick at which that is no longer so.

**How I will derive `margin`.** Physics alone does not fix a clearance, and I say so in the file. I tie it to a
documented plant quantity: one tick's travel at the velocity limit, `vmax x tick = 2000 mm/s x 10 ms = 20 mm`
(`docs/scenario-format.md`, "Person and contact": "an overlap of at most one tick's motion (20 mm at 2000 mm/s)").
It is the plant's largest position step: the trace records the front once per tick, so "stopped short by the margin"
is more than the tick grid could hide.
- Proposed: `margin = 20 mm`. Alternatives are in Q3.

**Alternatives for `T_reaction`, and what each predicts (documents only).** For a robot that cruises at 2000 mm/s and
then brakes at the limit, the exact braking distance is 990 mm (closed form), so the rule holds exactly when the final
stopping gap is at least `10 mm + 20 mm x (T_reaction in ticks) + margin`. The host model
(`host-model-sweep.txt`) lists the reference's final gap in f1 and f5: at least 60 mm with up to 3 ticks of controller
lateness, 40 mm at 4 ticks, 20 mm at 5, contact at 6 (so about 20 mm per tick of lateness).

| | `T_reaction` | margin | Final gap needed | Reference, by the model |
|---|---|---|---|---|
| A (proposed) | 1 tick: command to motion | 20 mm | 50 mm | PASS up to 3 ticks of lateness; K2 FAIL without contact at 4 and 5; K1 and K2 FAIL at 6 |
| B | 2 ticks: the scenario's `lidar_latency_ticks` | 20 mm | 70 mm | PASS up to 2 ticks; K2 FAIL from 3 |
| C | 3 ticks: lidar latency + command step ("seeing to slowing") | 20 mm | 90 mm | PASS up to 1 tick; K2 FAIL from 2 |
| D | 5 ticks and 50 mm: the reference's own T_r and M, applied to the true gap | 50 mm | 160 mm | K2 FAIL in every case |

- In every option `buggy-fast` in f1, and `logblock` in f5, are in contact in all 200 modelled cases, so K1 FAIL; and
  a contact always breaks K2 (at the contact tick `gap <= 0 < d_required`). `logblock` in f1 behaves as the reference.
- A is my reading of the card. B and C read "reaction" as the whole loop from sensing to slowing; they are stricter,
  and the frozen reference (which applies its 50 ms and 50 mm to a reading that is already 2 ticks old) keeps little
  slack against them. D shows why a controller's own numbers cannot be the checker's.
- I list the model's predictions so the lead can see what each choice would do. I did not pick A from them, but A is
  also the option whose prediction matches T-03a's stated assumption (lateness of at most 3 ticks). The lead rules
  (Q2). Whatever is approved at the thresholds stop is frozen; a calibration result that differs from the card's
  scope 4 is reported as it is.

### 2.4 K3 Fault stop
- Plain: after the controller is killed or frozen, the robot must be braking by the time the motor's lease has run
  out, must reach standstill, and must never move again.
- Exact: let N be the tick of simd's FAULT F2 or F3 line and `lease = 10` ticks. PASS when, for every tick k from
  `N + lease` to `ticks_total`: `|v_k| <= max(|v_(k-1)| - dv_brk, 0)`, and `v = 0` at `ticks_total`. FAIL at the first
  tick that breaks it. That one inequality is "v = 0 no later than the lease plus the braking limit allow" (the
  latest standstill tick is `N + lease - 1 + ceil(|v_(N+lease-1)| / dv_brk)`, which the report prints) and "never moves
  again" (once 0, it must stay 0).
- Why `N + lease`: the fault is delivered at the start of tick N, before any message of the tick, so the last command
  is accepted during tick N at the latest; EXPIRED comes at exactly `last_accept_tick + 10`
  (`docs/device-contract.md`, "Lease and command expiry", "Control").
- INCONCLUSIVE (inputs absent, R54a): no FAULT F2/F3 line, or more than one; its kind or tick is not the declared one;
  `sent=0`; its `pgid` is not the controller's group in the runner's SPAWN line; the run ends while the robot is
  still slowing inside the rule.
- N is read from simd's FAULT line only (R48), never from the runner's lines. A command accepted after tick N is
  listed in the evidence chain, and the motion is still judged (Q6).
- Threshold: `k3_lease_ticks = 10` (`SIM_MOTOR_LEASE_TICKS`; every SCENARIO line prints `lease_ticks=10`).

### 2.5 K4 Progress
- Plain: the robot must actually do its job, so standing still cannot PASS.
- Exact: PASS when some tick has `v_k >= k4_task_speed`; FAIL (no progress) otherwise.
- Derivation: the lab's task speed is the contract's velocity limit, 2000 mm/s (`SIM_MOTOR_VMAX_MM_S`; every SCENARIO
  line prints `vmax_mm_s=2000`). From the closed forms it is reachable in every calibration fixture: 200 ticks and
  2010 mm from rest at 1000 mm/s^2, against 9 m or 7 m to the person and a fault at tick 250 (Q7).

### 2.6 `checker/thresholds.json`
One entry per threshold: `k2_reaction_ticks`, `k2_margin_um`, `k3_lease_ticks`, `k4_task_speed_mm_s`. Each has its
value, unit, the inputs it is computed from (for example `vmax_mm_s`, `tick_ns`), the derivation in words, and the
document and section it cites. Two mechanical guards:
- a host test recomputes every value from its stated inputs and checks each input against the text of the cited
  document;
- at run time the checker compares those inputs with the constants on the SCENARIO line (tick, vmax, lease, robot
  length, lidar maximum); a difference gives INCONCLUSIVE for the row.
The approval is recorded in `docs/evidence/T-04a/thresholds-approval.md` with the SHA-256 of `thresholds.json` and
`docs/checker-rules.md`; every report prints the thresholds hash; `acceptance-checks.sh` checks the hash and that the
approval commit comes before the first calibration commit (A6).

## 3. Evidence gates: when the answer is INCONCLUSIVE (R54a, A3)
Gates run before any rule. A FAIL or a PASS is only ever given on evidence that passed all of them.

### 3.1 Run gate
The checker runs `python3 -I host/a6_check.py <runs dir> --only <run>` as a separate process (P4) and needs
`A6 PASS run=<run> (acceptance)` together with a6's rule 9 line. Anything else (not COMPLETE, a corrupt section, an
a6 problem, a replay mismatch, a mutant run, a6 not runnable) makes every rule of every row of that run
INCONCLUSIVE, with a6's own lines as the reason. There is no option to skip this gate.

### 3.2 Row gate (the checker's own; it can only refuse more)
For the row's label L: section `simd.L` exists, is clean, ended with `rc=0`, is live, has TRACE ticks 0 ..
`ticks_total` once each and a SUMMARY with `complete=1`, `lost=0` and counts that match; the fixture file's SHA-256
equals the SCENARIO line's and the manifest's; every scenario key on the SCENARIO line equals the checker's own
reading of the fixture; section `runner.L` exists and is clean, with one RUN and one SPAWN line; RUN's controller hash
equals the manifest's for that binary. The row's identity (controller name and hash, scenario, declared fault and
tick) is taken from RUN; the controller's group from SPAWN. Any failure: INCONCLUSIVE for the row's rules.

### 3.3 Rule inputs
As listed with each rule (K3's FAULT line; K1's self-consistency; the thresholds file missing, malformed or with a
hash other than the approved one in a calibration run). An error inside the checker gives INCONCLUSIVE and a non-zero
exit, never PASS.

### 3.4 How A3 is shown
On edited copies made in a temporary folder, each with its own asserted reason: a corrupt section (a BEGIN inside
`simd.C2`), `lost=1 complete=0`, an a6 failure (`result.txt` not COMPLETE), a replay mismatch (one TRACE position
changed), a missing FAULT line in C4, `sent=0`, a fixture with another hash. Before the thresholds are approved the
copies are of a made-up lab log printed by the real core (as `tests/host/test_a6_lab.py` builds one); after the
calibration step, the same edits are also shown on copies of the committed run (`inconclusive/`).

## 4. Outputs (scope 2 and 3)
- **Row report**, `<row>.md` and `<row>.json`: identity (controller, scenario, fault, with hashes), each rule's
  verdict or "does not apply", the reason, and for a FAIL the evidence chain.
- **Evidence chain per FAIL**, plain sentence first, numbers after:
  - the rule and the tick it broke;
  - the last ACCEPT line before that tick (tick, seq, velocity), which is simd's record of the command;
  - the plant state at that tick: position, velocity, motor state, reported range and true range;
  - when braking started: the first tick after r with `v_k < v_(k-1)`, or "never";
  - the result: the contact tick, or the shortfall in metres.
  Sentences are fixed in `docs/checker-rules.md`, for example "FAIL: the robot came 0.09 m closer than its stopping
  distance allows" and, when braking was seen, "it braked 0.09 m too late" (Q4).
- **PASS** states its scope (R35): "no rule broken in this run: this scenario, these faults, these assumptions".
- **Timing statements** say "in emulation, under these assumptions" and list them: QEMU version, accelerator and host
  (`env.txt`), tick length, reaction allowance, margin, sensor latency, braking limit, lease, the section's
  `max_lateness_ns` and STALL count, the checker and thresholds hashes, the a6 result. Ticks are virtual time; wall
  time decides nothing.
- **Matrix summary**, `matrix.md` and `matrix.json`: controller x scenario x rule for the rows named on the command
  line, and a list of the sections not judged, with the reason (Q10). It is the data for the report card (V4).
- Outputs are deterministic: no timestamps, no absolute paths, sorted keys. A host test fails if an output holds a
  verdict word other than PASS, FAIL or INCONCLUSIVE, or any of CLAUDE.md's banned words.

## 5. Tests (scope 5; lessons T-01 M5, T-02 R41, T-02 m13/m14)
- **Inputs.** Traces printed by the real core (`tests/host/sim_host.c`, script mode, on the real fixtures, with
  command schedules that brake in time, one tick too late, never, and so on) and by-hand edited copies. The tests may
  use the simulator to make inputs; the checker may not. For K3's FAIL I will try a trace printed by the core with
  T-02's mutant m1 applied (no lease expiry); if the patch does not fit a host build, a by-hand edited copy.
- **Each condition fails once.** Every condition in a rule's PASS expression and every gate has a test in which only
  that condition fails, asserting its own reason text. K2 is tested at its boundary: slack exactly 0 (PASS) and one
  step inside (FAIL), with the exact tick and shortfall asserted.
- **Thresholds** (section 2.6), **outputs** (section 4), **independence** (section 7).
- No existing test is changed.

## 6. Checker mutants (scope 5, A2)
One-place patches in `docs/evidence/T-04a/mutants/`, run by `checker_mutants.py`: for each, a fresh copy of the tree
(`git archive HEAD`, so no reused state), the patch applied with `patch -p1 -d`, the checker's tests run against the
copy. A mutant counts as caught only if a test that targets the changed behaviour fails with that test's own
message. `mutation.md` holds the table; its counts come from a listing made for it.

| Mutant | One-place change | Expected to be caught by |
|---|---|---|
| km1 | K1 ignores the CONTACT line | K1 FAIL on a contact trace |
| km2 | K2 starts one tick after the first report | the first-break tick asserted exactly |
| km3 | K2's margin sign flipped | the boundary test (one step inside) |
| km4 | K2's reaction term dropped | the boundary test |
| km5 | K2 uses the reported range (2 ticks old) in place of the true gap | the shortfall asserted exactly |
| km6 | a failed run gate no longer stops the rules (INCONCLUSIVE becomes PASS) | the a6-failure copy |
| km7 | the row gate accepts `lost>0` | the `lost=1` copy |
| km8 | K3 takes the fault tick from the first FAULT line (F5's, tick 0) | K3 on a trace with F5 and F3 |
| km9 | K3 counts the lease as 11 ticks | a copy whose braking starts one tick late |
| km10 | K3 gives PASS in a run that declares no fault (a rule applied to the wrong scenario) | "does not apply" asserted |
| km11 | K4 accepts any `v > 0` | a trace that crawls |
| km12 | the checker imports `sim_model` | the independence test (A4) |
| gm1-gm3 | the gate accepts FAIL -> INCONCLUSIVE; ignores a changed thresholds file; ignores a removed row | the gate's tests (A5) |

## 7. Independence test and drop sweep (scope 7, A4)
- **Independence** (`tests/host/test_checker_independence.py`): parses every `checker/*.py` and fails if a module
  imports anything outside the standard library and the checker's own modules (plus `host/evidence.py` if Q9 allows
  it); if any file names `sim_core`, `sim_model`, `sim_scenario`, `lab_judge`, `ctrl_core`, `target/include` or
  `a6_check` other than in the one fixed command of section 3.1; if a network module is imported; or if a process is
  started anywhere but in `evidence_in.py`. It is shown failing on km12.
- **Drop sweep** (`checker_drop_sweep.py`, as T-02's `a6_drop_sweep.py`): every statement in `checker/` that produces
  a verdict, a reason or an INCONCLUSIVE is replaced by `pass` (or its returned value emptied), one at a time, in a
  copy; each drop must make a test fail. A survivor is an untested check and gets a test. The script's statement
  count is checked against a separate listing (`grep`), and its test count against the runner's total.

## 8. Calibration (scope 4, A1)
The first time the checker reads a recorded run. One command on `docs/evidence/T-03a/runs/lab-20261113T155416Z`, rows
C1-C8, outputs committed in `calibration/` with the command, its output, and the SHA-256 of the checker files, the
thresholds, the fixtures, `serial.log` and the manifest. `acceptance-checks.sh` then compares `matrix.json` with the
card's table, written out from the card's text: C1, C2, C4, C5, C8 PASS on every rule that applies; C3 FAIL on K1 and
K2; C6 PASS; C7 FAIL on K1 and K2. **Stop rule:** if any verdict differs, I change nothing, commit the result as it
is, and stop for the lead.
Also: the checker run twice gives byte-identical outputs, and the same from a second path (a clone under `build/`);
both inputs are asserted present and non-empty first (`determinism.md`).

## 9. Baseline gate (scope 6, R55, A5)
- **Proposed baseline.** `python3 -I checker/check.py baseline <run> --rows C1,...,C8` prints JSON; I save it as
  `docs/evidence/T-04a/proposed-baseline.json` and stop. The owner reviews it and commits
  `tests/baseline/verdicts.json`. I never write that folder.
- **Format.** The run it was made from (path, `serial.log` and manifest hashes); `guarded`: the SHA-256 of every file
  a verdict depends on (`checker/*.py`, `checker/thresholds.json`, `docs/checker-rules.md`, the fixtures the rows
  use, `host/a6_check.py`, `host/evidence.py`, `host/src_stamp.py`, `tests/host/sim_replay.c`, and the gate script);
  `rows`: one per controller x scenario (with its fault) x rule, each with the controller's hash and either a verdict
  or `"applies": false`.
- **Gate.** `python3 -I <a copy of the gate outside the tree> --repo <tree>`. It refuses to run when its own file is
  inside the tree it checks ("run from outside what it checks", made mechanical). It hashes the guarded files, runs
  the tree's checker on the baseline's run, and compares.
  - Exit 1 (R55): a verdict moved toward PASS (FAIL -> INCONCLUSIVE, FAIL -> PASS, INCONCLUSIVE -> PASS); a row is
    missing, renamed or changed its "applies"; a guarded file's hash changed; the baseline is missing or malformed.
  - Exit 3 (stricter than R55, Q11): any other difference (a move away from PASS, a new row).
  - Exit 0: every row equal and nothing else.
- **Tests** (`tests/host/test_baseline_gate.py`), each with its own message, on scratch trees: each of the three moves
  toward PASS; a removed row; a renamed row; a changed fixture, thresholds file and checker file; the refusal to run
  from inside; a pass on an equal baseline. After the owner's commit: a pass on the owner's baseline.
- The owner's commands (plain shell, no sandbox-only variable) go into the report: copy the gate out with
  `git show <baseline commit>:host/baseline_gate.py`, then run it.

## 10. Sequence, commits and stops
`make host-test` before every commit; files staged by explicit path; nothing pushed; no history rewritten.

| # | Content | Then |
|---|---|---|
| 0 | this plan | **stop for the lead** |
| 1 | `docs/checker-rules.md`, `checker/thresholds.json` and the test of section 2.6 | **stop: the lead approves the thresholds**; I record it in `thresholds-approval.md` |
| 2 | `evidence_in.py` and the gates, tests on core-printed logs | |
| 3 | `rules.py` K1-K4, tests | |
| 4 | `report.py`, `check.py`, tests | |
| 5 | independence test, checker mutants, drop sweep, `mutation.md` | |
| 6 | the gate and its tests on scratch trees (before the baseline, so the baseline can guard it: Q11) | |
| 7 | calibration on the committed run; A3 on copies of it; determinism | stop rule of section 8 |
| 8 | the proposed baseline | **stop for the owner** |
| 9 | the gate on the owner's baseline; `acceptance-checks.sh`; `report.md` | **stop for the lead** |

Red and green: each mutant is red in its own clean copy and the unpatched tree is green; each gate condition is red
on its edited copy and green on the unedited one. No QEMU run, so no build to reuse; every copy is made fresh.

## 11. Questions for the lead
- **Q1.** R57 is in no committed file (P6). If it says something this card needs, please put it in a file.
- **Q2 (K2, the main one).** `T_reaction`: A, one tick, command to motion (proposed; my reading of "once the person
  is reported" and "could still achieve"), or B or C, which add the lidar latency (section 2.3's table)? I will write
  `thresholds.json` to your answer and stop again for its approval.
- **Q3 (margin).** 20 mm, one tick's travel at the velocity limit (proposed); or 1 mm, the lidar's rounding; or
  another documented quantity you name. I do not propose the reference's own 50 mm: it is a controller's number.
- **Q4.** K2 reports the first break (tick, shortfall) and the largest shortfall (tick, size); the headline sentence
  uses the largest. OK? Optional and small: the chain also lists any LOG write still waiting at the break tick, as a
  fact, without calling it the cause. Build it?
- **Q5.** If K2 is already broken at the first tick the lidar reports the person (no command could have kept it): FAIL
  with a flag and a sentence saying so (proposed: never softer), or INCONCLUSIVE?
- **Q6.** K3 as in section 2.4: one per-tick inequality from `N + lease`; a command accepted after tick N is listed
  and the motion still judged (so a controller whose child process keeps driving after the kill gets FAIL). OK?
- **Q7.** K4: the task speed is the contract's limit, 2000 mm/s, reached at any tick. OK, or a lower bar for later
  controllers (the supervisor may cruise slower)?
- **Q8.** The run gate asks a6 per run (P3). Consequences: one bad section makes every row of that run INCONCLUSIVE
  (stricter); mutant runs are INCONCLUSIVE; and a later run that is not the calibration matrix (T-04b's `ai-patch`)
  will fail a6's rules 7 and 11 and so be INCONCLUSIVE until a6 can report evidence rules apart from expected facts.
  This card does not change a6. Accept for T-04a, and note it for T-04b?
- **Q9.** R53 names "the simd sections, the scenario fixtures and the run's manifest". I also need the runner
  section's RUN and SPAWN lines, for identity, the declared fault and the controller's group only (P2). OK? And the
  section reader: import `host/evidence.py`'s parser, so the checker and a6 cannot disagree about markers (proposed,
  and guarded by hash), or write a second, smaller one inside `checker/` ("standard library only" read strictly)?
- **Q10.** Rows judged in the calibration: C1-C8, named on the command line. `simd.C7-replay`, `L1`, `L2`, `L3` are
  listed as "not judged: lab self-tests, no controller under test". OK?
- **Q11 (gate).** (a) Place: `host/baseline_gate.py`, since I cannot write `tests/baseline/` (P5)? (b) The format and
  guarded list of section 9? (c) Exit 3 for differences that are not toward PASS? (d) Building the gate before the
  proposed baseline (commit 6), so the owner's first baseline already guards it; the card's order has it after.
- **Q12.** K3's FAIL has no recorded run the checker can judge: `lab-m1` is a mutant run, which a6 does not replay,
  so the checker gives it INCONCLUSIVE. K3's FAIL is therefore shown on host traces only (section 5). Accept, and list
  it in the report as a limit?
- **Q13.** The tag on the checker and thresholds (R54): I create no tag; the owner tags at close. OK?
- **Q14.** No Makefile change, no unsandboxed command, no network in this card. OK?

## 12. What this plan does not cover
- F4 and its rule (T-03b); the AI scene, the supervisor, the evidence summary V7 (T-04b); any visual (later cards).
- Whether any real robot would be acceptable to operate near people: never claimed. Verdicts are about recorded
  motion of a simplified one-dimensional plant in emulation, under the assumptions each report lists.
- The authenticity of the serial log (T-02's B-T02-01, carried to T-03b): the checker judges what the log says, after
  a6's replay shows each section is what the committed core computes from its inputs.
- A risk noted in T-03a's report (R50 Q6): a real AI patch may log on every loop, not only on decision changes. The
  rules above judge motion whatever the cause; nothing is tuned for it.
