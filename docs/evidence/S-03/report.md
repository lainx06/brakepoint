# S-03 report: a parallel host suite for the builder's commits (NEXT 133; card docs/tasks/S-03.md with R412)

Engineering output, not published (R187). Process tooling for the builder's loop, not lab code: nothing under the
lab's frozen paths changes. `make host-test` stays the serial gate at a card's close and at the freeze's rehearsal.

- Branch `plant-2d`; master `2ac2596`; HEAD before this commit `b0219e6` (the owner's R412 commit). `locks/card`
  stays `T-12b` (R412 item 1). NEXT 133: `next-133.txt`, sha256 `dc83a64e`, next.sh's.
- Builder: Fable 5.2 at effort **high**. The NEXT asks for Fable / xhigh; high is the owner's decision in place of
  xhigh (the lead's note at the session's start). A fresh session in a new terminal.
- Compactions this session: 0 (`compactions.txt`, counted from the transcript).
- R405 item 1 names `tools/loop/` as a stop case; here the two new files under it are the card's own scope, and no
  other file under `tools/loop/` changes. The plan (`plan.md`, R412 item 3) and where it differs from the card's
  words: its section 4, repeated in the notes below.
- One commit, after the probe passed (R412 item 2): the stop for a failed probe did not apply.

## 1. The probe (R412 item 2)

Before any committed code: a throwaway runner under `build/s03/probe/` (copies in `probe/`, with `probe/sha256.txt`),
compared test by test with the committed serial record `docs/evidence/T-12b/suite-stop15b-host.txt` (sha256
`fe496f03`; 2 499 tests, all `ok`; 1 147 s from its times record, 21:06:18Z to 21:25:25Z). `git diff --name-only
776203a b0219e6` names only `docs/tasks/S-03.md` and `docs/tasks/T-12b.md`: the tests are that record's.

| Run | How | Wall | Against the serial record |
|---|---|---|---|
| 1 | `par_probe_run1.py` + `one.py`: 8 at a time, each module loaded alone | 186.98 s | `SAME=NO`: tests/host 2 198 of 2 198 the same; `docs/evidence/P-01b/tools` 8 of 35, 29 tests missing, 2 load errors |
| 2 | `par_probe.py` + `one2.py`: 8 at a time, the folder loaded whole, one module's tests run | 187.71 s | `SAME=YES`: 2 499 of 2 499, 11 folders, 0 only in one |

    python3 -I build/s03/probe/par_probe.py build/s03/probe/run1 8                              (run 1, 21:49:37Z to 21:52:44Z)
    python3 -I build/s03/probe/par_probe.py build/s03/probe/run2 8 build/s03/probe/one2.py      (run 2, 21:54:08Z to 21:57:16Z)
    python3 -I build/s03/probe/compare.py docs/evidence/T-12b/suite-stop15b-host.txt build/s03/probe/run<N>/all.txt

Records: `probe/run1-stdout.txt`, `run1-times.txt`, `run1-compare.txt` (exit 1, `SAME=NO`, the 31 differing lines),
`probe/run2-stdout.txt`, `run2-times.txt`, `run2-all.txt`, `run2-compare.txt` (exit 0, `SAME=YES`). Run 1's whole
output stays under `build/` (its two tracebacks hold absolute paths; its sha256 is in `probe/sha256.txt`).

**Run 1's finding.** `docs/evidence/P-01b/tools/test_p01b_forms.py` and `test_p01b_guard.py` import `loopkit` (which
lives in `docs/evidence/P-01/tools/`) before they import `p01bkit`, the module that puts that folder on the path. In
the serial run `test_p01b_attacks.py` is loaded first and imports `p01bkit`, so the two load; alone they end
`ModuleNotFoundError: No module named 'loopkit'`. Run 2 loads the folder as run.py does and runs one module's tests
per process. The tests are not changed (the card's Don't).

**R412 item 2's test:** the same (test id, outcome) set at no more than half the serial time, within about 45
minutes. Run 2: the same set, 187.71 s of 1 147 s (16.4%), about 10 minutes after the probe began (21:48Z). The probe
passed on its second run; the first is reported above.

Both runs dropped the SDP's names from the children's environment (note 5).

## 2. What was built

`tools/loop/suite-par.py` (sha256 `6fb08c95`), `tools/loop/serial-modules.txt` (no module listed), and the
card's evidence. The runner's head states its rules; `plan.md` section 2 the design. In short:

- the recipe's `contract_layout` step, then every `test_*.py` of `tests/host` and of each `docs/evidence/*/tools`,
  one `python3 -I` process per module, `--jobs` at a time (default: usable cores less 2; 8 here), then the listed
  modules one at a time;
- a module passes only with exit 0, its result record, every test it was given run, and unittest's "successful"; a
  folder only if its processes agree on its number of tests and their tests add up to it;
- `--timeout` (900 s) per module, `--only`, `--failfast`; refusals (exit 2) for a QEMU in progress, a changed
  `tests/host/run.py` or `host-test` recipe (both pinned by sha256), a bad `serial-modules.txt`;
- last line `host-test: PASS (<n> tests, <s> skipped)` with the total of all folders, or `host-test: FAIL (...)`.

`docs/evidence/S-03/suite.sh` is the builder's suite script from here (scope 3): T-12b's `suite.sh` with the host
suite run by `suite-par.py`, or by `make host-test` when its second word is `close`.

## 3. Acceptance

### A1: one tree, `make host-test` once and `suite-par.py` twice: the same (test id, outcome) lines and totals

    timeout --kill-after=60 3000 bash --norc docs/evidence/S-03/a1.sh > build/s03/a1-run.txt 2>&1

On the staged tree (32 files, `index_matches_tree=YES`; the hash list was checked after each run, `check rc=0`
three times). `a1.sh` runs `suite.sh a1-serial close` (`make host-test`: this commit's own serial suite, as the NEXT
says), `suite.sh a1-par1` and `suite.sh a1-par2`, then `a1_compare.py`. Records: `a1/a1-run.txt`, the three outputs
`a1/suite-a1-{serial,par1,par2}-host.txt` with their `-hero.txt` and `-times.txt`, the three sorted lists
`a1/{serial,par1,par2}.ids.txt`, and `a1/diff.txt`.

`a1/a1-compare.txt` (exit 0), the comparison's lines:

    serial suite-a1-serial-host.txt sha256 12aaea58... bytes 293720
           host suite: make host-test (serial); host_seconds=1160; exit line: host-test exit=0; hash list check: rc=0
           result lines 2539 in 12 folders, outcomes {'ok': 2539}; folder lines PASS 12 FAIL 0
           serial.ids.txt sha256 401be8cb... lines 2552
    par1   suite-a1-par1-host.txt sha256 a158ae6a... bytes 341871
           host suite: tools/loop/suite-par.py (parallel); host_seconds=187; exit line: host-test exit=0; hash list check: rc=0
           result lines 2539 in 12 folders, outcomes {'ok': 2539}; folder lines PASS 12 FAIL 0; total line PASS (2539 tests, 0 skipped)
           par1.ids.txt sha256 401be8cb... lines 2552
    par2   suite-a1-par2-host.txt sha256 f0e67a4d... bytes 341871
           (the same three lines as par1's, host_seconds=187, par2.ids.txt sha256 401be8cb...)
    diff -U0 serial.ids.txt par1.ids.txt: exit 0, 0 bytes
    diff -U0 serial.ids.txt par2.ids.txt: exit 0, 0 bytes
    diff.txt bytes 0
    PLANTED=seen (one outcome changed to FAIL and one test left out of a copy of par1.ids.txt, against
    serial.ids.txt: diff exit 1 with exactly those three lines)
    A1=PASS

The three sorted lists are the same file (one sha256, 2 539 result lines, 12 folder lines and the total line each);
`a1/serial.ids.txt` is committed once, `a1/diff.txt` is the empty diff. Each list's count was checked against its
runner's own `Ran` lines and folder lines, and suite-par.py's total line against its folder lines' sum. The serial
run's last lines are the 12 `host-test...: PASS` lines of `make host-test` (tests/host: 2 198 tests); both parallel
runs end `host-test: PASS (2539 tests, 0 skipped)`. `make hero-test` after each: `hero-test: PASS (56 tests, 0
skipped)`, three times. R305's kernel-log check after each: 0 matching lines of 495.

**The comparison script's first run said `A1=FAIL`, for its own fault.** Inside `a1.sh` (kept whole in
`a1/a1-run.txt`) `a1_compare.py` printed the same lines up to `diff.txt bytes 0`, then `PLANTED=NOT as wanted (exit
1, 4 changed lines; ...)` and `A1=FAIL (the planted change was not shown)`. Its planted check counted the empty
string after the diff's last newline as a changed line (4 for the 3 wanted). The line filter was corrected (what the
check wants is unchanged; the reason is in the script's head) and the script run again on the same three outputs:
the lines above. The three suite runs were not repeated. The script had not been tried before its run (CLAUDE.md,
T-05: try an acceptance script once before it is trusted): that was the miss.

### A2: red in parallel mode

    env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 TMPDIR="$TMPDIR" python3 -I -B docs/evidence/S-03/a2_red.py

Record `a2-red.txt` (exit 0, `A2=PASS (5 of 5 plants: FAIL, a non-zero exit, the module named)`). Each plant is one
module in a temporary tree beside a passing `test_a.py`; nothing planted is in `tests/host`. The last lines of each:

| Plant | Exit | The module's line ends | Last line |
|---|---|---|---|
| a failing test | 1 | `FAIL: exit 1 (1 failures, 0 errors, 0 unexpected successes)` | `host-test: FAIL (1 failures, 0 errors; tests/host: test_fail.py)` |
| an erroring test | 1 | `FAIL: exit 1 (0 failures, 1 errors, 0 unexpected successes)` | `host-test: FAIL (0 failures, 1 errors; tests/host: test_error.py)` |
| a module that fails to import | 1 | `FAIL: exit 1 (0 failures, 1 errors, 0 unexpected successes)` | `host-test: FAIL (0 failures, 1 errors; tests/host: test_import.py)` |
| a module that hangs past its timeout (`--timeout 3`) | 1 | `FAIL: TIMEOUT: still running after 3 s, killed` | `host-test: FAIL (0 failures, 0 errors; tests/host: test_hang.py)` |
| an empty test set | 1 | `FAIL: no tests` | `host-test: FAIL (0 failures, 0 errors; tests/host: test_empty.py)` |

Each run also prints `suite-par: FAIL tests/host/<module>`. The same five and 12 more plants are the 17 `test_a2_`
tests of `tools/test_s03_suite_par.py` (40 tests in all; they ran in all three A1 runs), most beside run.py's own
answer on the same tree. `mutants.py` (record `mutants.txt`, exit 0): each of 33 conditions of the runner removed in a scratch
copy, `MUTANTS=33/33 caught by their named tests, BASELINE=ok`. Its first try gave 32/33: the list named a test for
m08 that another condition fails first; the list was corrected, with the reason in the script's head. A run of it
that was interrupted is not a record; the record is a run from the start.

### A3: wall time

| Run | By `date` (suite.sh's `host_seconds`) | The runner's own clock |
|---|---|---|
| serial, `make host-test` | 1 160 s (22:41:57Z to 23:01:17Z) | its 12 `Ran` lines sum to 1 174 s |
| parallel 1, 8 jobs | 187 s (23:01:25Z to 23:04:32Z) | `wall_seconds=189.71`, `sum_module_seconds=1439.83` |
| parallel 2, 8 jobs | 187 s (23:04:39Z to 23:07:46Z) | `wall_seconds=190.52`, `sum_module_seconds=1444.27` |

`A3=PASS (serial 1160 s, parallel 187 s and 187 s; the slower is 16.1% of serial, the limit 50%)`
(`a1/a1-compare.txt`, from the `date` column). The two clocks differ in these runs: Python's monotonic clock counts
about 1.2 to 1.5% more than `date` does (the probe's two runs showed no such gap); the cause is not established
(the WSL clock is known to move: CLAUDE.md, S-02). Taking the worse of each, 190.52 s against 1 160 s is 16.4%. The
slowest module, `tests/host/test_checker_baseline_gate.py`, takes about 160 s beside seven others, which bounds the
run from below: more jobs would not make this suite much shorter. In emulation nothing is timed here; these are
host wall times on this machine, with nothing else started by the builder beside the runs.

### A4: the commit's files

    git diff --cached --name-only b0219e6      (before the commit; record `a4.txt`)

`a4.txt`: every line starts `tools/loop/` (2 lines: `serial-modules.txt`, `suite-par.py`) or
`docs/evidence/S-03/`; no other path. Made before the last suite run; the four files added after it
(`index-final.txt` and `final/`'s three records) are under `docs/evidence/S-03/` too. A4 on the staged listing:
PASS. The card's own command needs the commit and is in the hand-off message (section 6).

### A5: no start beside a QEMU

Record `a2-red.txt`, its last part: a copy of `/usr/bin/sleep` named `qemu-system-x86_64` runs (`/proc/<pid>/comm`:
`qemu-system-x86`), the system's pgrep is on the path: exit 2,
`suite-par: REFUSED, a QEMU run is in progress (no suite beside a QNX block; S-03, R318): pgrep -x qemu-system-x86
finds 1 process(es); nothing was run`; with the stand-in ended, the same command runs (exit 0). `A5=PASS`. The tests
hold the same case and the two file marks (`build/run/active.pid`; a `build/run-block/` log without its exit line,
nine cases of time limit and log).

**Limit, measured:** `ps -e` in a sandboxed command showed 5 processes: the builder's sandbox has its own process
list, so pgrep there cannot see a QEMU the owner started. From the sandbox the refusal rests on the two files, which
`host/qemu-run.sh` and `tools/loop/run-block.sh` write; a QEMU started another way is not seen from the sandbox. No
real QEMU or block ran during S-03, so the two file marks are shown on planted files only: against a real run they
are UNVERIFIED.

## 4. `serial-modules.txt` is empty: what that rests on

- **A search of the text** (`shared_paths.py`, record `shared-paths.txt`, `SHARED_PATHS hits=0`): 17 lines join the
  real repository root with `build`; each fixed place is named by one test module, or is a kit's folder
  (`build/p01-tests`, `p01b-tests`, `p01c-tests`) whose users each pass their own folder name: 41 literal names, none
  used twice; `test_checker_independence.py` and `test_t04d_r167.py` make uniquely named folders (`mkdtemp`).
- **Parallel runs with the serial result:** the probe's run 2, the first try of the runner (`build/` only; 2 539
  tests PASS, 191.44 s), and A1's two.
- **The process list** is shared too: `tests/host/test_qemu_run.py` runs stand-ins named `qemu-system-x86_64`
  during its about 100 s. S-03's own tests would be refused beside it, so they use a planted `pgrep` on their path; the one
  test that uses the system's pgrep expects the refusal.

Neither half shows there is no shared path: a search of literals cannot see a path built another way, and a race
may not show in a handful of runs. A module that fails only under `suite-par.py` is a finding for this file.

## 5. Before the commit

- **Lists search** (R388 item 2; `lists.txt`, every file of the commit but the last run's records):
  `host/a5-check.sh:76` takes them all (its text checks). The walkers of `docs/evidence/<card>/` look for `runs/`
  folders, `serial.log`, `*excerpt*` and `*.scn` names: this card has none. By hand, because the script does not read
  the evidence tools folders (note 6): `docs/evidence/P-01b/tools/test_p01b_forms.py:184` takes the three new `.sh`
  files; `docs/evidence/P-01/tools/loopkit.py:32` copies `tools/loop/` whole into its scratch repositories, the two
  new files with it.
- **Words** (`words.txt`): `SEARCH_TOTAL hits=0`.
- **A5 in the sandbox** (`a5-sandbox.txt`, the staged tree): PASS for the HEAD blobs, the LICENSE line, build/ and
  trace placement, no absolute paths, login name or git e-mail, none in trace files, no license or key file names;
  FAIL for `git status` empty (staged, not committed) and the SDP comparison (no `QNX_HOST` in that environment).
- **Fast set** (`fast-set.txt`, before A1, by the runner itself with `--failfast --only`): the 12 modules the
  listings and this card name; `only: PASS (210 tests, 0 skipped): 12 of 164 modules, NOT the full suite`, 24.03 s.
- **Index** (`index-final.txt`): `index_matches_tree=YES`.
- **The suite.** A1's serial `make host-test` and its two parallel runs ran on the 32 files staged then. After them
  came `a1_compare.py`'s one-line correction, the A1 records, the pre-commit records and this file. So the full suite
  ran once more, in parallel, on the final index (every file of the commit but that run's own records):
  `final/suite-final-{host,hero,times}.txt`; its last lines are in the commit message and the hand-off.

## 6. Not run, not shown

- The runner against a real QEMU or a real block in progress (section 3, A5): UNVERIFIED.
- `suite-par.py` outside the builder's sandbox (the owner's plain shell): not run there. UNVERIFIED.
- Other `--jobs` values than the default 8 on the real tree: not run (1, 2 and 4 on scratch trees in the tests).
- Timing is this machine's, on these runs, with nothing else started by the builder beside them; no claim for
  another machine or load.
- The post-commit form of A4 (`git diff --name-only b0219e6..HEAD`) is not in this file: it can only run after the
  commit, and is given in the hand-off message.

## Notes for the lead

1. **The folder is loaded whole in each process** (plan 4.1), because the probe's run 1 failed with each module loaded
   alone. If the card's sentence must hold as "only the module is loaded", S-03 cannot be used without changing two
   P-01b test modules, which the card forbids.
2. **The two P-01b modules cannot be loaded alone** (`python3 -m unittest test_p01b_forms` from that folder would
   fail the same way). Nothing is changed; it is a fact about those tests for whoever next touches them.
3. **Stricter than run.py** in six planted cases (the runner's head lists them): on each, run.py's own process ends
   with exit 0 on the same tree. In two of them it does so with no result that stands: a test that ends the process
   with `os._exit(0)` (no result line at all), and an exit handler that ends it with 0 after a failed test (run.py
   prints FAIL, the exit status is 0). These are run.py facts found while planting; run.py is not changed here.
4. **Two additions the card does not ask for**, both refusals: the two sha256 pins (a changed recipe or run.py stops
   the runner until someone compares again), and the two file marks for a QEMU in progress. A mark left by a killed
   run refuses until its file is removed or its time has passed: `build/run-block/8d601666...-20261205T194547Z.log`
   has no exit line today, and does not refuse because its block's limit passed long ago.
5. **This session's shell had loaded the SDP** (R311's check: `QNX_CONFIGURATION`, `QNX_CONFIGURATION_EXCLUSIVE`,
   `QNX_HOST`, `QNX_TARGET`, and `PYTHONDONTWRITEBYTECODE`; 4 PATH parts hold "qnx"; the SDP's make was first on
   PATH). `suite.sh` refuses such a shell, as before. Every suite run here went through `no_sdp_env.sh`, which
   removes those names and PATH parts and prints the names; the times records show `r311 ... before the run: 0` and
   `make on PATH first: /usr/bin/make`. A fresh terminal that has not sourced the SDP needs none of this.
6. **`docs/evidence/T-12/lists_search.py` never read the evidence tools folders:** its scope entry
   `docs/evidence/*/tools` takes no file (`git ls-files -- 'docs/evidence/*/tools'` prints nothing; the record says
   198 files in scope, none under `docs/evidence/`). One listing there takes this commit's files,
   `docs/evidence/P-01b/tools/test_p01b_forms.py:184` (every tracked `*.sh` must be readable by blockcheck's
   reader): found by hand, and its module is in the fast set. The script is another card's and is not changed.
7. **The total in the last line is all folders'** (2 539 here), where earlier records quote the tests/host number
   (2 198) beside the hero count.
8. **`report.md` and the A1 records are added after the suite ran** (they hold its results); the modules that read
   tracked files were run again on the final index (section 5).
9. **Effort high, not xhigh** (the owner's decision), as the header says.

## From here (scope 3; R412 item 4)

    python3 -I tools/loop/suite-par.py --failfast --only <module>...     # R405 item 4's fast set
    timeout 3700 bash --norc docs/evidence/<card>/suite.sh NAME           # the full suite, parallel
    timeout 3700 bash --norc docs/evidence/<card>/suite.sh NAME close     # a card's close, the freeze's rehearsal: make host-test

A card copies `docs/evidence/S-03/suite.sh` and `index_check.py` with its own paths, as before. Quote the last
line, `host-test: PASS (<n> tests, <s> skipped)`, and the hero line.
