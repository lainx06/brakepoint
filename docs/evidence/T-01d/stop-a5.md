# T-01d stop before A5: red, fixes, green and the sandbox evidence (NEXT 23, R276)

Card `docs/tasks/T-01d.md`; plan `docs/evidence/T-01d/plan.md` (c68fcc7), accepted by R276 with Q1-Q10 as recommended
and three conditions. Builder: Opus 5.5 (`claude-opus-5-5`); the session's effort setting can't be read from inside it
(UNVERIFIED). Same session as the plan; compaction: none. Not pushed.

Commits: **9033e19** (step 2, red), **a69177d** (step 3, the fixes), and the commit holding this file (step 4, the
evidence). Every builder commit was preceded by the full suite, read, then committed by explicit path in a separate
step; the red and fix suites ran in clones holding exactly the tree then committed (`git write-tree` equal).

## 1. Results (every command is in section 6; outputs in this folder)
| Step | Exit | Result |
|---|---|---|
| A1 red, clean clone of the start commit bb0ef31 (`redgreen.sh red-bb0ef31 ...`, `red_check.py`) | 1 / 0 | 62 tests: 57 fail, each for its named reason, 5 controls pass (K4, K5, Mr, D1's and U's controls); `red_check: 0 wrong`, counts equal to unittest's (62) |
| A1 red, clean clone of the red commit 9033e19 | 1 / 0 | the same: 57 red, 5 controls, 0 wrong; the four test files' SHA-256 equal to the bb0ef31 run's |
| Suite on the red tree (9033e19's, in a clone) | 2 | host-test 1486 run, 84 failure blocks; the failing tests are exactly the 57 of the red set (`suite-red.txt`); tools 56/35/31/62/42/7 run directly, all pass; hero 56 |
| Suite on the fix tree (a69177d's, in a clone) | 0 | host-test 1486 + tools 56/35/31/62/42/7, hero 56, 0 failed; P01c-W1 not seen |
| A2 green, clean clone of a69177d (`redgreen.sh green-a69177d ...`) | 0 | 62 of 62 ok; the same four test files (SHA-256 equal to both red runs) |
| A3 (`a3.sh a69177d`) | 0 | the M test prints the 7 inputs (PROFILE 57, MUTANT 68, SECPOL_MODE 98, CTRL 530, NAME 531, RUN 625, RUN_DIR 626); with `SEEDED := x` appended to a clone's Makefile it fails: "M: 8 names without override, not the seven inputs: SEEDED"; `A3 PASS` |
| A4 (`host/freeze_check.py . T-01d`) | 0 | `checker_v7_changed_files=0` (`freeze-check.txt`) |
| A6 (`a6_listing.sh c68fcc7 9033e19 a69177d`) | 0 | PASS for each (8, 11 and 7 files); control `be94658`: FAIL naming docs/checker-rules.md, host/a6_check.py, host/evidence.py (`a6-control.txt`). This commit is listed in the report |
| A5 trial (`a5_trial.py a69177d a69177d --overlay`) | 0 | 9 of 9: the six refusals, K4 under the SDP's make (below, 2 lines), and a full run with a copy of the SDP's make 4.4.1 and the SDP's `MAKEFLAGS=-I...`: `a5=PASS` (24 programs, 24 lines equal, sections EQUAL 24 of 24), `make_source=sdp` |
| A7 trial (the owner's command, in the sandbox) | 1 | `GATE FAIL: guarded file host/src_stamp.py changed` (snapshot and working copy): see 3.1 |

R276's conditions:
- **Condition 1 (K5):** green on both commits: an honest `make boot-test`, `make sim` and `make lab` each exit 0 and
  reach the fake runner exactly once, sub-makes included; with `MAKEFLAGS=-I<dir>` exported, `make target` and
  `make image PROFILE=none` exit 0. The A5 trial ran the same with the SDP's make 4.4.1.
- **Condition 2 (the loader's variables):** `~/qnx800/qnxsdp-env.sh` read in full (46 lines): it sets QNX_HOST,
  QNX_TARGET, QNX_CONFIGURATION(_EXCLUSIVE), MAKEFLAGS, PATH and PYTHONDONTWRITEBYTECODE and unsets PYTHONPATH; it
  sets no LD_* variable (`grep -n LD_` exit 1). Its line 38 sources `license-env.sh` when present: that file is absent
  here (`[ -e ]`; not read). So make-caller refuses all three, LD_PRELOAD, LD_AUDIT and LD_LIBRARY_PATH (test LD).
  The builder's sandbox sets none either.
- **Condition 3 (-p):** the recipes the suite and its scratch tests run (target, image, matrix-ctl, deploy as K5's
  sub-make, boot-test, sim, lab, matrix up to its input refusals, ktrace-decode, git-guard, host-test, hero-test) all
  ran with `-p` in `.SHELLFLAGS`. The ones no test runs were run once by `cond3_runs.py` (scratch repository, fake
  runner): require-qnx, features, trace and secpol each exit 0, the three run targets reaching the runner once
  (`cond3-runs.txt`, `cond3: PASS`). Not run at all: `matrix-judge` (it runs checker/check.py on a matrix run folder)
  and `qemu` (interactive): UNVERIFIED under `-p`. None of those run needed an imported function or a startup file;
  `-p` was never dropped.

## 2. What the fixes are (a69177d; plan sections 1.1-1.9 as accepted)
Makefile, `host/build_tools.py` (make-caller, programs, manifest-check, the PT_LOAD checks, program_sha256 lines),
`host/src_stamp.py` (the path refusal in tree, staged, tracked), `docs/build-chain.md` (scope 8, Q6). Three existing
expectations changed, each with its reason written in the test:
- T-01c **T10** (`make target QCC=... GIT=...`): exit 0 before; now the refusal naming both, and still neither ran (Q2).
- **test_l2_patch**: the patch's two assignment lines stand in the Makefile with `override ` (plan 1.1).
- **test_mutants** (not foreseen in the plan; found by the first suite run): its reader of the Makefile's MUTANTS line
  now allows the `override ` prefix. Its expectation of the refusal text ("MUTANT must be one of: m1 ...") is unchanged:
  make-caller words the PROFILE and MUTANT refusals as the recipes' own checks do, printing the Makefile's list, never
  the value.
- test_git_guard's two `src_blob_files` counts 7 -> 11 (Q3, in the red commit): the helper's four placeholder files.

## 3. Found while doing it (for the lead)
### 3.1 A7 can't pass at baseline 6af950b (needs a ruling)
`host/src_stamp.py` is one of the 19 files the owner's baseline (6af950b, `tests/baseline/verdicts.json`) guards, and
scope 4 must change it. The trial gives exactly that one finding, twice (HEAD's snapshot and the working copy):
`guarded file host/src_stamp.py changed or is gone ... (baseline 6fe4766ca63e, now d79581a552c5)`, exit 1. No verdict
row moved. T-01c met the same (its report's owner steps B1-B4 made baseline 6af950b). **Q1** below.

### 3.2 The SDP's make reads a MAKEFLAGS `-f` file instead of the Makefile (a new fact)
The first A5 trial run expected make-caller to refuse `MAKEFLAGS='-f other.mk'` given in the environment under GNU
make 4.4.1 (the SDP's make), as K4 assumes. It does not get the chance: 4.4.1 reads `other.mk` **in place of** the
repository's Makefile (4.3, the suite's make, ignores the `-f`; the plan's M4 measured `-f` given twice, which both
makes add). So no recipe of ours runs: `make target` printed "Nothing to be done for 'target'" (the folder `target/`
exists) and wrote no stamp. That is the stated limit's case (a stamp written outside `make`): the build can't refuse
a Makefile it never reads. The trial now checks exactly that (the other file read, no stamp written), and
`docs/build-chain.md` states it in this commit. The suite's K4 keeps its 4.3 form; the suite's scratch builds can't run
under the SDP's make anyway (make-id refuses the real SDP make when QNX_HOST is the fake SDP, as T-01c built it).
**Q2** below.

### 3.3 Smaller ones
- T-01c **T16** caught a fault of mine in the first fix: the parse-time `$(shell env -u BASH_ENV -u ENV cat ...)`
  looked `env` up on the caller's PATH (parse time has no target-specific PATH). Now `/usr/bin/env ... PATH=/usr/bin:/bin
  cat`, which also takes `cat` off the caller's PATH (one of T-01c's stated limits, updated in docs/build-chain.md).
- The new tests' messages start with their tag (`longMessage = False`, CLAUDE.md T-04c): unittest put its own text
  first on the first red run, which I fixed before the red commit and re-ran.
- `red-bb0ef31-run.txt` (committed in 9033e19) holds 17 `qnx_host=` lines with the checkout's home-relative path
  (`~/dev/...<tmp>`): redgreen.sh writes `$ROOT` as `<repo>` but build_tools.py prints the path with `~`. No login name;
  history not rewritten; the copies made in this commit write that form `<repo>` too.
- Python 3.12's `unittest -v` prints a test with subTests as a bare line and the subTests below it; `red_check.py` reads
  that form (its first try said 3 tests "did not run").

## 4. The owner's A5 (Ubuntu terminal app, the SDP loaded; R276 Q10: the lead reads a5.sh and a5_check.py first)
At the commit holding this file, in the owner's clone, clean:
```
. ~/qnx800/qnxsdp-env.sh
bash docs/evidence/T-01d/a5.sh a69177d
```
It must end `a5=PASS` and exit 0. It refuses (exit 2) unless QNX_HOST and QNX_TARGET are set, no GIT_* variable is
set, the tree is clean, a69177d is a commit and `build/t01d/a5/` is absent. Then, under `build/t01d/a5/` only: clean
clones `start/` (bb0ef31) and `green/` (a69177d); `make -C ... target` in start, `make -C ... target` then `make -C ...
image PROFILE=none` in green (the make on PATH: the SDP's); the programs' SHA-256 of both builds; for each program its
`.text`, `.rodata` and `.data` compared by `docs/evidence/T-01c/a2_sections.sh` with `$QNX_HOST/usr/bin/ntox86_64-objcopy`;
`a5_check.py`'s lines A5.1-A5.5 (start target exit 0; green target exit 0; green image exit 0 with a manifest; the
stamp's program_sha256 lines equal to the files built; the same program names and every section EQUAL) and `a5=`.
No QEMU, no network, no tracked file written. Scripts' SHA-256: a5.sh `707e2067...`, a5_check.py `631383a2...`,
a2_sections.sh `9f838080...`, a5_trial.py `0b868fd8...`. Then the owner gives the builder `build/t01d/a5/` (the builder
copies it into this folder, home as ~).

A7 (the owner's, WORKFLOW's form): the command below exits 1 today for 3.1's reason; Q1 decides what the owner runs.
```
B=6af950bed8f6586dfcaf6abcdf6383069aeb43d7; D=$(mktemp -d)
git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"; echo "exit=$?"; rm -rf -- "${D:?}"
```

## 5. Questions (each with my recommendation)
- **Q1 (3.1)** A7 at 6af950b exits 1 on host/src_stamp.py alone. Recommendation: after A5, in the report step, I write
  a proposed baseline that differs from 6af950b's only in that file's hash, with the owner's steps in T-01c's B1-B4
  form (the proposal checked, the gate on a clone, the owner's commit), and A7 becomes the gate at the owner's new
  baseline commit.
- **Q2 (3.2)** The 4.4.1 MAKEFLAGS `-f` case stays a stated limit (now in docs/build-chain.md). Recommendation: yes;
  nothing in the Makefile can refuse it.

## 6. Commands (repository root, the builder's sandbox; GIT_* removed where git runs; QNX_HOST unset)
```
bash docs/evidence/T-01d/redgreen.sh red-bb0ef31 bb0ef31 tests/host/scratch_repo.py tests/host/test_t01d_units.py \
     tests/host/test_t01d_build_inputs.py tests/host/test_t01d_makefile.py         # exit 1 (red); red-bb0ef31*.txt
python3 -I -B docs/evidence/T-01d/red_check.py build/t01d/red-bb0ef31/run.txt   # exit 0, 0 wrong
bash docs/evidence/T-01d/redgreen.sh red-9033e19 9033e19 <the same four files>   # exit 1; red-9033e19*.txt
python3 -I -B docs/evidence/T-01d/red_check.py build/t01d/red-9033e19/run.txt   # exit 0, 0 wrong
(cd <clone of the red tree> && make host-test; <each docs/evidence/*/tools>; make hero-test)   # suite-red*.txt
(cd <clone of the fix tree> && make host-test; make hero-test)                  # exit 0, 0; suite-fix*.txt
bash docs/evidence/T-01d/redgreen.sh green-a69177d a69177d <the same four files> # exit 0; green-a69177d*.txt
bash docs/evidence/T-01d/a3.sh a69177d                                           # exit 0; a3.txt
env <GIT_* removed> python3 -I -B host/freeze_check.py . T-01d                   # exit 0; freeze-check.txt
bash docs/evidence/T-01d/a6_listing.sh c68fcc7 9033e19 a69177d                   # exit 0; a6-listing.txt
bash docs/evidence/T-01d/a6_listing.sh be94658                                   # exit 1 (control); a6-control.txt
python3 -I -B docs/evidence/T-01d/a5_trial.py a69177d a69177d --overlay          # exit 0, 9 of 9; a5-trial.txt
<the A7 command above>                                                           # exit 1; a7-trial.txt
python3 -I -B docs/evidence/T-01d/cond3_runs.py                                   # exit 0; cond3-runs.txt
```

## 7. UNVERIFIED (not run or not checked)
- Everything of A5 on the real SDP: the real qcc and mkqnximage under the new Makefile, the real programs against the
  new PT_LOAD checks, and their sections EQUAL to bb0ef31's (the trial used fake tools and a fake objcopy).
- A7 at the owner's side; the owner's bash and make versions (a5.txt records them).
- `make matrix-judge` and `make qemu` under `-p` (condition 3, above).
- The effort setting of this session.
