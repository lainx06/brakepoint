# T-04c stop 1: milestone 1 done (R147, R148, R154, R155), checker-v6 prepared and rehearsed

Builder: Opus 5.5 / xhigh (the card's milestone-1 setting). Nothing is pushed, tagged or baselined. No QNX tool or
QEMU ran, except the SDP's ntox86_64-gcc inside the sandbox for the F-4 QNX-path comparison.

## Commits
| Commit | What |
|---|---|
| `783a1ad` | R154-R155 recorded verbatim (plan.md section 10), R155 (a)'s finding |
| `cbe21ae` | the fixes with their 53 tests (`tests/host/test_t04c_r147.py`, `fd_limit_host.c`); `host/a5-exemptions.txt`; the checker-v6 paragraph; `open-items.md` (OI-4 to OI-6) |
| `764b313` | the records: red/green, evidence mutants, QNX path, R148 re-checks; checker-v6's proposal, approval and `owner-baseline.md` |
| this commit | `rehearsal-v6.txt` and this file |

Each commit came after `make host-test` and `make hero-test` passed and their output was read (`cbe21ae`: host-test
1248, tools 42, hero-test 56; 0 skipped).

## Red then green (A1): `redgreen-r147.txt`
`python3 -I docs/evidence/T-04c/redgreen_r147.py cbe21ae --full`, every GIT_* variable removed: exit 0, 110 CHECK
PASS, 0 CHECK FAIL (run 2; run 1 is kept as `redgreen-r147-run1.txt`, see Mistakes).
- Two clean clones (`git clone --no-local`, tags included): `835ae8d` with only the new test files copied in, and
  `cbe21ae`.
- The 53 tests of `test_t04c_r147.py`, run through unittest's own API:
  - each of the 43 `test_red_*` cases FAILS on `835ae8d` with its finding's tag in the failure text (R147 F-1 to F-8,
    S1 to S6, R154, R155b);
  - the 10 guard tests pass on both sides;
  - all 53 pass on `cbe21ae`.
- The changed `test_a6_matrix.py` on `835ae8d`: only `test_each_manifest_line` fails, and in it exactly its two new
  R147 F-8 subTests (`lab_freeze` and `checker_v5` of the right shape with 0 changed files). It passes on `cbe21ae`
  (16 tests).
- `make host-test` in the clean `cbe21ae` clone: `host-test: PASS (1248 tests, 0 skipped)`, and the tools: `PASS (42
  tests, 0 skipped)`.

## One evidence mutant per finding (A1): `mutants-r147.txt`
`python3 -I docs/evidence/T-04c/mutants_r147.py cbe21ae`: exit 0, 23 CHECK PASS, 0 CHECK FAIL (run 2; run 1
kept as `mutants-r147-run1.txt`, see Mistakes).
- Old tool = `835ae8d`'s, fixed tool = `cbe21ae`'s, each from a clean clone.
- "Accepted" means the tool let the evidence through. For F-4, "refused" means the fixed sweep marked fd 1000
  close-on-exec and it did not reach the child; the exit shown is the host program's own. The raw lines:
  - old: `found=1 marked=1 cloexec=0 exec_child_has_high=1`;
  - fixed: `found=2 marked=2 cloexec=1 exec_child_has_high=0`.

| Finding | Evidence | Old tool | Fixed tool | Expected | CHECK |
| F-1/F-8 | matrix-reference-20261117T223046Z unchanged | accepted (exit 0) | accepted (exit 0) | both accept | PASS |
| F-1 | the source hash replaced by logblock.c's real hash | accepted (exit 0) | refused (exit 1) | old accepts, fixed refuses | PASS |
| F-8 | lab_freeze = LAB_FREEZE 1's commit, checker_v5 = checker-v4's commit (real commits, wrong ones) | accepted (exit 0) | refused (exit 1) | old accepts, fixed refuses | PASS |
| F-2 | a clean clone at build commit 5bc4b5e | accepted (exit 0) | accepted (exit 0) | both accept | PASS |
| F-2 | that clone with target/runner/runner.c marked skip-worktree and edited | accepted (exit 0) | refused (exit 1) | old accepts, fixed refuses | PASS |
| F-3/R154 | ai-patch-1's transcript unchanged | accepted (exit 0) | accepted (exit 0) | both accept | PASS |
| F-3 | a bracket-form call put before line 16's call | accepted (exit 0) | refused (exit 3) | old accepts, fixed refuses | PASS |
| R154 | line 16's call asks for require_escalated | accepted (exit 0) | refused (exit 1) | old accepts, fixed refuses | PASS |
| F-5 | contract-only-1's redacted transcript as the original | accepted (exit 0) | accepted (exit 0) | both accept | PASS |
| F-5 | that transcript with the account id a JSON number | accepted (exit 0) | refused (exit 1) | old accepts, fixed refuses | PASS |
| F-6 | the contract-only package as an attempt folder | accepted (exit 0) | accepted (exit 0) | both accept | PASS |
| F-6 | ~agent/.codex a link to an archive with sessions/old.jsonl | accepted (exit 0) | refused (exit 1) | old accepts, fixed refuses | PASS |
| F-7 | a copy of the AI-scene package | accepted (exit 0) | accepted (exit 0) | both accept | PASS |
| F-7 | that copy with an empty checker/ folder | accepted (exit 0) | refused (exit 1) | old accepts, fixed refuses | PASS |
| F-4 | fd 1000 open above a soft limit of 64 (no committed evidence uses the host path) | accepted (exit 0) | refused (exit 0) | old accepts, fixed refuses | PASS |
| R155b | the committed tree at each side (items 4 and 4b) | FAIL | PASS | old FAILs on the five files, fixed PASSes | PASS |
| R155b | the list with one count 3 instead of 2 | - | FAIL | fixed FAILs item 4b | PASS |

## F-4: the QNX path is unchanged: `qnx-path-check.txt`
`. ~/qnx800/qnxsdp-env.sh; docs/evidence/T-04c/qnx-path-check.sh cbe21ae`: exit 0, 8 CHECK PASS. With
`ntox86_64-gcc` 12.2.0 (QNX 8.0.0) and the Makefile's flags without `-g`, `target/runner/runner.c` (the only target file
that includes `lab_fd.h`) was built at `835ae8d` and at `cbe21ae`:
- the preprocessed text is byte-identical: 157 557 bytes, sha256 `800d041e...b314350` both;
- the object with debug sections stripped is byte-identical: 36 824 bytes, sha256 `8dfcf396...` both;
- `lab_fd.h` itself differs (`6796a106...` -> `523da2ba...`);
- a seeded change in the QNX branch (`fd = 0;` -> `fd = 1;`) changes both the text and the object, so the
  comparisons see a QNX-side change.

Because `target/` changed, `make lab` and `make sim` run once each at the card's end (scope 4).

## R148 and R154: the re-checks (A2): `r148/`
`python3 -I docs/evidence/T-04c/r148/recheck_r148.py docs/evidence/T-04c/r148` at `cbe21ae`: exit 0, 31
CHECK PASS, 0 CHECK FAIL (`r148/console.txt`). No refusal, so nothing to report as a finding.
- **`a6-t04b.txt`:** the fixed a6 gives `A6 PASS` for all 15 committed T-04b runs (11 matrix, 2 lab, 2 sim). Each
  matrix run passes with its real source hash and its real freeze and tag commits.
- **`a6-all-*.txt`:** a6 at `835ae8d` and the fixed a6 over every committed run folder of every card:
  - 104 runs judged (the names a6 knows), the same line for each: 86 PASS, 18 FAIL, 0 differences;
  - the 18 that both refuse are 6 T-01 `target-test` records, the T-03a mutants m16 and m19, 9 T-03b runs and T-03c's
    stopped run 1;
  - the other 22 folders are boot-test, features and similar runs that a6 has no suite for.
- **`freeze-at-build.txt`:** at each of the 5 build commits, in a clean clone holding only the tags that name that
  commit or an ancestor, the fixed freeze check prints exactly the manifest's four freeze lines, exit 0, for all 11
  matrix runs. The tag dates are listed there.
- **`transcript-*.txt`, `transcripts-compare.txt`:** the fixed check on the four committed transcripts:
  - every CALL, OUTSIDE, RETURNED and UNREADABLE line and the verdict equal the committed output;
  - the same exit statuses (0, 1, 1, 1);
  - 0 ESCALATION lines (R154);
  - 0 unreadable tool references (R147 F-3); contract-only-1's 4 unreadable calls are its committed 4 template-literal
    commands.
- **`accounts.txt`:** in each of the four redacted transcripts both account keys are present once, each value is its
  placeholder string, and there is no other occurrence. No value is printed.
- **`packages.txt`:** both committed packages pass the fixed package check, folders included.

## checker-v6 (R149): prepared, rehearsed, for the owner
`docs/evidence/T-04c/gate-trial-v6.sh 764b313` -> `rehearsal-v6.txt`: exit 0, every CHECK passed. It ran in a
`mktemp -d` clone, removed afterwards; nothing was committed, tagged or pushed here.
- **Before step 2:** the gate of the owner's checker-v5 baseline `60132b2` fails at `764b313` (4 findings: guarded
  files changed), as expected.
- **Steps 1-3 of `owner-baseline.md`, run as written:**
  - step 1 prints `SAME` (the proposal regenerated by checker-v6);
  - step 2's commit holds the proposal;
  - step 3, the gate from a copy outside the tree, exits 0 with `baseline gate: PASS`: 55 of 55 cells equal against
    `60132b2` (the checker-v5 baseline) and the earlier baselines, and 25 of 25 against each of the eleven committed
    T-04b matrix records.
- **The proposal** (`proposed-baseline-v6.json`, 18 716 bytes, `89055e3d...`): 55 cells equal to the checker-v5
  baseline's. It differs only in the card, two hashes and the added `host/freeze_check.py` guard
  (`proposal-diff-v6.txt`, `checker-v6-approval.md`).
- **`git diff checker-v5 -- checker/`** is empty, `checker/rules.py` included (R149).

## Findings and observations for the lead
- **OI-4 (R155 a): the cause is not the ruling's guess.**
  - The login text in the two `matrix-plain` M5 traces is the tail of the controller's target path
    `/data/crashlab/bin/plain`, which the kernel trace stores as a string in 16-byte records.
  - It is not a host path and not debug info, so `-ffile-prefix-map` would not change it.
  - `open-items.md` records it; the A5 exemption is exact (2 lines each). How to fix it at the next lab change is the
    lead's call.
- **OI-6 (not ruled, unchanged):** the isolation probe's own host scan (`boundary_probe.c`) still stops at
  `sysconf(_SC_OPEN_MAX)`. It is separate from the runner's `lab_fd.h` by design. Only the host chain test runs it on
  Linux.
- **OI-5 (Q9):** after `checker-v6`, `make matrix` would refuse until a card teaches `freeze_check.py` and a6 the
  checker-v6 lines.
- **Two committed tests changed, each with its stated reason (R147):**
  - `test_a6_matrix.py`'s made-up manifests now name a real build commit (`5bc4b5e`) with its real blob, SHA-256,
    freeze and tag. Its one "shape-only PASS" case became two refused cases.
  - one mutant text in `test_t04b_r141.py` now targets the new host fallback; its expectation is unchanged.
- **The A5 item list now prints a file and its line count for each hit, never the line's text.** Plan 10.1 said
  `path:line`; it prints `path: kind on N line(s)` (item 4) and the old form (item 4b).
- **`docs/evidence/T-03b/runs/.claude/.cc-writes/`:** an empty, untracked folder the harness left on 2026-11-15. It
  is why `r148/a6-all-compare.txt` lists 127 entries for 126 run folders. Not touched (`.claude/` is off-limits).
- **The SDP item of A5** (no tracked file identical to an SDP file) cannot run inside the sandbox. It is the owner's
  step at the close (R155 c). Items 4 and 4b pass with the exemption list (see the mutant table's R155b rows).

## Mistakes this round
- **The F-4 row of my evidence-mutant script mapped "accepted" the wrong way round.** It gave one CHECK FAIL on its
  first run, though the data was right (old: `exec_child_has_high=1`; fixed: `0`). The mapping was fixed, the raw
  values are now printed, and the script was run again. Run 1's output is kept (`mutants-r147-run1.txt`).
- **My red/green script expected the "R147 F-8" tag in the failure text of an existing test** that asserts the exit
  code first. It gave one CHECK FAIL on its first run although the right test failed. The check was made exact (the
  two failing subTests are the two new F-8 cases) and the script was run again. Run 1's output is kept
  (`redgreen-r147-run1.txt`).
- **The trial run of the new tests on the unfixed code, before any fix, found two faults in the tests themselves.** A
  name error (`PWD`) and one F-6 case that the old check refused for another reason; both were fixed before the
  commit. The F-6 tests now assert the CHECK line that states their condition (CLAUDE.md T-01 M5).
- **I first counted A5's hits with the shell's `grep`, which is ugrep here.** It gave 0 for one `.kev` where GNU grep,
  the one A5 runs, gives 2. The exemption counts are GNU grep's (plan.md 10.2).
- **`python3 -m py_compile` wrote a `__pycache__` folder** into `docs/evidence/T-04c/`. It was removed before any
  commit.
- **I started the records commit's suite with `&` inside a foreground command** (my memory notes say not to). It died
  with the command and wrote nothing, which I checked. I started it again as a proper background task, and committed
  only after its result was read.

## The owner's next step
In a plain shell at the repository root, on a clean tree: `owner-baseline.md` steps 1-4 (proposal SAME, baseline
commit, the gate from outside the tree, the tag `checker-v6`). Then milestone 2 starts with the two `make
ktrace-decode` lines of plan.md 2.2, which are given at that time.
