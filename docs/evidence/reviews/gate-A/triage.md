# Gate A triage (R225-R233, lead, 2026-11-22)
Repo path: `docs/evidence/reviews/gate-A/triage.md`. Plan: `plan.md` (R224). Inputs, read in full by the lead through
the mirror at 4e37822 (4e37822 adds only the raw review folder, so every file read is 6de1d1f's):
- Codex `gateA-r1`: `docs/evidence/reviews/raw/gateA-r1/codex-last-message.txt` (10 findings, all marked CONFIRMED).
- Gemini top-issues: `docs/evidence/reviews/raw/gateA-gemini/reply.md` (the owner's unedited paste, 16,573 bytes,
  SHA-256 `02ef8daca7895f4a86da04b4a0435454dad44c37f13e8f6657bfc22e2280f7a4`; 10 items).

Only confirmed findings count. "Lead check" says what the lead itself re-ran or read to confirm or reject each one.

## R225 The round record
- `commands.txt`: commit 6de1d1f, clone `~/breaker/gateA-r1` (no hardlinks, detached, origin removed),
  `--sandbox workspace-write --cyber-access-program daybreak_blue`, `model_reasoning_effort="xhigh"`, `--ephemeral`;
  codex-cli 0.169.0; exit 0; stderr empty.
- The owner's statements, not in the raw files: Codex memories OFF (generate and use) for this round; the real repo
  removed from Codex's trusted folders before it.
- Codex ran no QNX, no QEMU and no remote review (it says so). Its D findings used a fake `qcc` in place of the SDP.
- Gemini read the 8 files of plan.md part 2. It had no C source and no `locks/`, which explains two of its errors below.

## Part 1: Codex gateA-r1
| ID | Finding | Lead check | Ruling |
|---|---|---|---|
| A01 | `verify.sh --evidence-only` passes when a committed `report.json` or `report.md` says PASS where the checker's record says FAIL | Read `host/verify_compare.py` (lines 7-12, 74-101): it compares the cells of the regenerated and committed `matrix.json`, and from the report only `run.folder`, `replay.rows` and `evidence.serial_log_sha256`; no report verdict and no `report.md` text | **Accepted, R226** |
| A02 | S01-2 reaches four PASS rows, not one | Recomputed with a6's own `walls()` on the four committed serial logs: same numbers as Codex (table in R227). C9's report prints its 14.072 ms lateness in the assumption table | **Accepted as S01-2's scope, R227** |
| B01 | An approved block runs a sourced file that its approval does not cover | `tools/loop/blockcheck.py` 105-122: only `# uses:` files are hashed; nothing refuses `source` / `.` of an undeclared file | **Accepted, R228** |
| B02 | `sleep=off` assembled at run time passes the text check | blockcheck.py 20-21 already states this limit ("reads source text ... not expanded"). Codex shows it in a run | **Accepted, R228** (a disclosed limit, now with a fix) |
| B03 | 8 concurrent `next.sh` calls print the same instruction 8 times | `tools/loop/next.sh` 41-60: read, check and state write with no lock | **Accepted, R228** |
| B04 | Two handoffs with the same basename overwrite each other | `tools/loop/handoff.sh` 55-61: `name=$card-$(basename ...)`, then `mv -f` | **Accepted, R228** |
| D01 | A planted `git` on PATH makes a changed source stamp clean | `host/src_stamp.py` 122: `subprocess.run(["git", ...])`, resolved from PATH | **Accepted, R229** |
| D02 | A replace ref makes the Makefile's `git_modified_tracked_files=0` false (the blob check still shows the change) | `Makefile` 100: `GIT := git -C "$(CURDIR)"`, no `--no-replace-objects`; the build does not refuse on `src_blob_mismatches` | **Accepted, R229** |
| D03 | A planted `qcc` gives a successful build of text files | `Makefile` 60, 186: `QCC := qcc` from PATH; outputs are not checked as executables | **Accepted, R229** |
| E01 | R217's "9 of 9 recordings replayed IDENTICAL" counts one too many | Counted the compare records (R230). part1b's two compares are INCONCLUSIVE (inputs missing), so they are not replayed recordings | **Accepted, R230** |

D01-D03 are the items already on the open Gate A list (T-01b R28/R29, T-02 R44); Codex demonstrated them. The SDP's
`make` on PATH (R28/R29) was not tested in this round and stays open in R229.

### R226 A01: verify.sh must check what judges read
- The checker's verdicts did not change; the published report did, and verify.sh said EQUAL. This is the most serious
  finding of the gate, since `verify.sh` is the command judges are told to run (CONTEXT V5).
- **Fix, proposed card T-04e** (owner to approve): evidence-only verification also requires (1) every verdict in the
  committed `report.json` to equal the cell computed here, for every listed row and rule, and (2) `report.md` to be
  byte-equal to the report regenerated from those verdicts. Codex's two mutations become host tests, red before the
  fix and green after. `host/` is in the lab paths (`host/freeze_check.py` LAB_PATHS), so the card states which freeze
  record it lands in. A Codex re-check follows the card (WORKFLOW: it touches the run gate's comparison).
- Until T-04e is in: no user-facing text says verify.sh checks the reports.

### R227 A02: the scope of S01-2
| Run (card) | Row | Largest lateness (ns) | Largest 10-cycle window (ns) | Verdicts |
|---|---|---:|---:|---|
| `matrix-ai-patch-1-20261117T224649Z` (T-04b) | M1 | 6,190,935 | 106,336,730 | K4 PASS (R215) |
| `lab-20261114T041215Z` (T-05) | C5 | 5,940,989 | 105,908,140 | K1-K4 PASS (Codex) |
| `lab-20261116T155030Z` (T-03b) | C6 | 17,049,715 | 118,191,702 | K1, K2, K4 PASS (Codex) |
| `lab-20261119T173829Z` (T-04d) | C9 | 14,071,859 | 115,148,515 | K4, K5 PASS (committed report) |
The frozen limits are 5,000,000 and 105,000,000 ns (`host/a6_check.py` 185-186). `lab-20261114T041215Z` C7-replay
(13.5 ms) is also over, and Codex reports it INCONCLUSIVE as a row.
- Nothing was hidden: each report lists the lateness among its assumptions. But no report says it is over the limit.
- **To SP-01 stop 2**, with S01-2, S01-3 and R214's condition: does a row outside the timing limits become INCONCLUSIVE?
  checker-v7 is not changed.
- Until then none of these four rows is shown as a PASS in the README, the video or Devpost. (The video is cut from
  checker-v8 results only, CONTEXT §5.) C9 is the F4 row, so the F4 refusal shot for the QNX bonus comes from a
  checker-v8 run.

### R228 B01-B04: the loop tools (proposed card P-01b)
`tools/loop/` is outside the lab paths, so this card needs no freeze record. The loop guards against mistakes, not
against a hostile lead; the fixes are hardening.
- B01: refuse a `source` / `.` (and `bash <file>`) of any file that is not a declared, hashed `# uses:` file.
- B02: check the final QEMU argv where QEMU is started (a wrapper that run-block.sh puts first on PATH refuses any
  `sleep=` / `nosleep=` and any `-icount` value outside the declared reference). The source-text check stays as a
  first pass. Replaces the limit stated in blockcheck.py 20-21.
- B03: one lock around next.sh's read, check, state write and print.
- B04: handoff.sh refuses an existing destination; the owner renames or passes a new name.
- Codex's attacks become the card's tests. Order: before P-02.

### R229 D01-D03: the build chain (proposed card T-01c)
`Makefile` and `host/` are lab paths: T-01c lands before LAB_FREEZE-4, with its own freeze record.
- `git`: one checked absolute path for src_stamp.py, freeze_check.py and the Makefile, its path and version written
  in the stamp. The Makefile's `GIT` gets `--no-replace-objects`, as src_stamp.py already has.
- A normal (non-mutant) build refuses when `src_blob_mismatches` is not 0.
- `qcc` (and `mkqnximage`, `mkifs`) resolved from `$QNX_HOST`, not PATH, with their paths and versions in the stamp.
  Each built program is checked as a QNX x86_64 executable. The method goes in the card's plan, and it stays UNVERIFIED
  until the plan names a tool and shows it on a real binary.
- Still open from R28/R29: the SDP's `make` on PATH. T-01c covers it or defers it with a reason.

### R230 E01: R217's count
- When R217 was written the evidence held **8** record/replay comparisons, all IDENTICAL: part 1 R1-P1 and R2-P2;
  part 1c Snautoq-Qnautoq; the sweep Rn0, Rn1, Rn2, Rn2b, Rn2c.
- part 1b's `Rs0-Ps0` and `Ssauto-Qsauto` compares are INCONCLUSIVE (their inputs are missing), so they don't count.
- R220's Sn2q-Qn2q makes it **9 of 9 cumulative**.
- R217 is not rewritten. The correction is appended to `docs/tasks/S-01.md` as R230 (text in `_lead/S-01-R230.md`).
- The lead's own handoff said "10 of 10", which was wrong too. It is corrected to 9 of 9 cumulative.

## Part 2: Gemini top-issues
The line references checked were right to within a few lines (for example CLIENT is `trace-format.md` line 73, not 70).
"Disclosed" means the docs already state the limit; the ruling then says only what the claims review (Dec 6) must keep.

| # | Item | Lead check | Ruling |
|---|---|---|---|
| G1 | Unauthenticated serial log, root lab programs, records not replayed | Disclosed: checker-rules 296-301 and 453-454 (B-T02-01); R176's doubt list ("ran as root") | **Disclosed, R231.** Claims review: the README's "Not claimed" box states B-T02-01 in plain English |
| G2 | The checker depends on the lab's own judges; K5 FAIL is unreachable; no F4 row in the matrix | a6 and evidence.py are among the checker's own listed, frozen files (checker-rules 39-40). K5's reachability is disclosed (305-307). New: M1-M5 have no F4 row (trace-format 232-234) | **Rejected** as an independence break (what matters is independence from the code under test). **Ruling R231:** F4 tests the lab's policy against the lab's own `unapproved_client`, not the controller, so K5 is described as a check of the lab's isolation, shown in calibration, never as a grade of an outside controller |
| G3 | Grandfathered pre-R141 runs contradict R176 | R176's "an open doubt on a PASS makes it INCONCLUSIVE" is a checker-v8 rule, not in force. checker-rules 54-56 disclose the grandfathering | **Partly accepted, R232:** to SP-01: under checker-v8 no run in `PRE_R141_I1_RUNS` or `MATRIX_V4_RUNS` gets a PASS: its inherited-descriptor doubt is open (INCONCLUSIVE), or it is never published |
| G4 | K5 written after reading the runs; the T-03b DENIED form | Disclosed: checker-rules 20-22 and 302-304. R193 already withdrew "frozen before the code existed" | **Disclosed, R231.** Claims review: "frozen" wording uses R193's sentence |
| G5a | A controller that reaches task speed once and then quits before the lidar sees the person gets a full PASS | Confirmed from the rule text, not by a run: K2 "does not apply" when the lidar never reports the person (checker-rules 184-186); K4 needs one cycle at task speed (239-241) | **Accepted, R232:** to SP-01: progress must mean doing the job, and a seeded mutant that reaches task speed and then quits must not PASS |
| G5b | K4 fails a controller killed before it could reach task speed | Already in SP-01 (R184) | **Already ruled** |
| G5c | K3 accepts F2 without a DISCONNECTED transition | K3 judges motion only, by design (project rule 5): a robot that keeps driving fails K3 whatever kept it driving | **Rejected, R231.** Claims review: no text says K3 shows the disconnect notification worked |
| G6 | Docs out of date with each other | README "at card T-02 (in progress)", contract "version 2", "independent checker" (CONTEXT §4 line 522 bans it), "ticks" (line 521); `controller-guide.md` cites contract v3 (line 5) and "verdicts come with the checker (T-04)" (84); `trace-format.md` RUN template `fault=<none\|F2\|F3>` and SPAWN without `cred_uid`, `cred_gid`, `settypeid` (166-169) against checker-rules 118 and 253-259; CONTEXT §3: checker on "QNX target + host", `/data/crashlab/out` "writable by any process" (isolation 80: root, 755) | **Accepted, R233** (doc card D-01). Rejected sub-point: R205's 2D plant is a plan, not a contradiction |
| G7 | `secpol_resmgr_attach()` is claimed but the specs name only `resmgr_attach()` + `secpol_check_permission()` | Gemini had no C source. `target/sim/simd.c` loads and uses both: `secpol_resmgr_attach` (140, 153, 166) and `secpol_check_permission` (135, 155). Neither `device-contract.md` (161-172) nor `isolation.md` nor the README's QNX map names `secpol_resmgr_attach` | **Partly accepted, R233:** the claim is true in the code; the docs and the README's QNX map name both calls, with file and line |
| G8 | A forked child keeps the motor; K5 against R134; cleanup unverified | Disclosed: inherited descriptor (device-contract, R3), WRITER has no pid (checker-rules 297-298, isolation 177-178), `kill(-1)` reach UNVERIFIED. The I2 row tests a group escape. No contradiction: R134's pairing (trace-format 73) refuses a child's *new* motor open by its pid; an inherited descriptor makes no new open | **Disclosed, R231;** the "contradiction" is rejected. D-01: K5's "does not say" gets one line on the run gate's pid pairing |
| G9 | I1 relies on the probe's own report; QNX descriptor scan unverified; `stat()` on the log | Disclosed: isolation 117 (the probe's own report; the probe is the lab's own test program) and the UNVERIFIED target scan. New: `trace-format.md` 199 (R56) says simd's log handler refuses `stat()` connects; line 73 (R131 #1) and isolation 85 say it grants them | **Disclosed, R231;** the stale line 199 goes to D-01 (R233) |
| G10 | Kernel trace can be flooded, isn't read by the checker, doesn't cover the matrix, needs a QNX licence to decode | Wrong on coverage: `locks/ktrace-matrix` lists M5 (Gemini had no `locks/`). User events disclosed (isolation 179-180, R166). The checker reads no KTRACE line by design (R79 item 4), so a lost trace can't change a verdict | **Partly accepted, R231.** Claims review: V4's "each FAIL shows kernel facts" is worded for traced rows only (reports already print "No kernel trace recorded for this row"); the README's "What a judge can check" says a raw `.kev` needs the SDP's `traceprinter` and the judge bundle carries the decoded output |

### R231 Disclosed limits and claims-review items
G1, G4, G8 and the disclosed parts of G9 and G10 restate limits the docs already state: no card. G2's independence
point and G5c are rejected for the reasons in the table. The claims review (Dec 6) checks, in plain English: B-T02-01 in
"Not claimed"; K5 described as a lab-isolation check; "frozen" per R193; no K3 disconnect claim; V4 and `.kev` wording
as in G10.

### R232 To SP-01 stop 2
SP-01 stop 2 (which waits for this triage) adds: R227 (the four rows over the timing limits, with S01-2, S01-3, R214's
condition); G3 (no PASS for grandfathered runs under checker-v8); G5a (progress means doing the job, with a
move-then-quit mutant). G5b is already there. The lead amends `_lead/SP-01.md` once the owner approves this triage.

### R233 Doc sync (proposed card D-01)
- **README:** the status block (T-02, contract v2, "comes in later cards"), "independent checker", "ticks", and the
  QNX map naming `secpol_resmgr_attach`. Not a lab path.
- **CONTEXT §3:** the checker runs on the host only; `/data/crashlab/out` per isolation.md. The lead drafts it in
  `_lead/`, not the builder.
- **Lab-path docs:** `controller-guide.md` (contract v4, F4, verdicts), `trace-format.md` (RUN `fault` with F4, SPAWN
  identity fields, line 199), `device-contract.md` and `isolation.md` (name `secpol_resmgr_attach`), `checker-rules.md`
  (K5's pid-pairing line).
- These five are in LAB_PATHS. How `host/freeze_check.py` treats a docs-only change after LAB_FREEZE 3 is UNVERIFIED,
  and D-01's plan answers it first.

## Gate A status (plan.md "Gate A closes when")
| Condition | State |
|---|---|
| 1. Every Codex and Gemini item has a triage line | Done in this file, once the owner commits it |
| 2. Every confirmed finding has a card, a spec item or a ruling | Proposed: T-04e (A01), P-01b (B01-B04), T-01c (D01-D03), D-01 (G6, G7, G8, G9 doc lines); SP-01 items (A02, G3, G5a); R230 (E01). Waits on the owner's approval |
| 3. `watch.md` has its first entry | The competitor sweep, Nov 28-29 |
| 4. The owner commits and pushes | Open |

## R234 The owner's decisions on the proposals (2026-11-22)
- **Cards:** the owner approved drafting all four. Drafts in `_lead/`: `T-04e.md` (A01), `T-01c.md` (D01-D03),
  `P-01b.md` (B01-B04) and `T-04f.md`. Each needs the owner's approval and commit before it starts (WORKFLOW loop 1).
- **D-01 becomes T-04f.** The lock id must match `T-NN[a-z]` (`host/freeze_check.py` 54, `Makefile` 148), and the five
  spec docs are LAB_PATHS, so a card that edits them must hold the lock.
- **Deferred:** G8's K5 line in `docs/checker-rules.md` waits for the checker-v8 card (T-12). checker-rules.md is a
  CHECKER_PATHS file (`host/freeze_check.py` docstring), frozen with checker-v7. The CONTEXT §3 correction (G6) is
  drafted by the lead for the owner's approval, not by a builder.
- **SP-01 items (the owner left the choice to the lead): all three go in,** at sections 2, 4 and 5 and in A1's
  traceability list:
  - R227's four rows, because they decide whether a late plant can still PASS;
  - G3, because a grandfathered PASS can't survive R176's inherited-descriptor doubt;
  - G5a, because move-then-quit is a real false-PASS path in the K2 and K4 text.
- **Constraints the cards carry:**
  - T-01c changes `host/src_stamp.py`, a baseline-guarded file (`host/baseline_gate.py` 76-79), so the owner writes a
    new baseline after it.
  - P-01b's B02 fix must keep `host/qemu-run.sh`'s PATH hash check (33-36, 132): a wrapper on PATH fails it.
- **Recommended order (the owner decides):**
  1. P-01b, since every later card uses the loop;
  2. SP-01;
  3. T-04e, the one wrong-verdict finding;
  4. T-01c, which needs a new baseline;
  5. T-04f, which documents the others.
- Gate A condition 2 is met when the owner approves and commits the four cards and SP-01.

## Gate A closed (2026-12-01, lead)
Condition 4 is met: the owner reports pushing `eb7530a` ("SP-02: close ruling R325") on 2026-12-01 (the lead cannot see
the remote; the owner's report). Conditions 1-3 as recorded above: every item has a triage line; R234's four cards
(T-04e, T-01c, P-01b, T-04f) and SP-01 were approved and are committed under `docs/tasks/`; `watch.md` has sweep 1
(2026-11-29). Gate A closed three days after its date (Nov 29), with no finding left untriaged. Next review gates:
the Codex round on T-07/T-11 (CONTEXT v4.7, Dec 3-5, in parallel), the claims review (Dec 6), Gate B (Dec 10).
