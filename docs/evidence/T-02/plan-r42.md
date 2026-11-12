# T-02 R42 plan (builder): Codex round 2

Status: **plan only, waiting for the lead.** Ruling R42 is in `plan.md`; the findings are
`docs/evidence/T-02/breaker/BREAKER-T02-R2.md` (owner commit `94456c4`; its R2-03 plus the wrong-checkout report's
R2-03). Base: `94456c4`. Host only: no change to simd, to `sim_core.h` or to any fixture, and no target runs.

## 0. Pre-checks made for this plan (sandbox, throwaway, nothing committed)
- **R2-01, today's guard** (`tests/host/test_simd_source.py` `wall_free_problems()`, run on copies): HEAD's
  `sim_core.h` gives no problem; **with Codex's statement inserted before `s->last_wall_ns = wall;` it also gives no
  problem** (the red). m1-m15 applied with `patch -p1` (each rc 0): only m10 fails it (`sim_rule_lease ... has wall
  time in its body: 'last_wall_ns'`), the other 14 pass. That is the state R42 asks the new guard to keep.
- **R2-01(b) is feasible.** `tests/host/sim_replay.c` built against HEAD's headers replayed the R39 acceptance run's
  S1 (501 TRACE lines) and S5 (901) sections, with each section's own WRITER/ACCEPT lines, at uniform tick gaps of 1 to
  40 ms. **HEAD's core: the plant fields (TRACE without wall_ns, CONTACT) equal the perfect-clock replay at all 40
  gaps.** Built with Codex's statement: they **differ at exactly the 21 ms gap**, in both sections.
- **R2-02, the environment here.** The Claude Code harness sets nine GIT_* variables in every builder shell:
  GIT_ASKPASS, GIT_EDITOR, GIT_SSH_COMMAND, GIT_CONFIG_COUNT, GIT_CONFIG_KEY_0/1, GIT_CONFIG_VALUE_0/1,
  GIT_CONFIG_PARAMETERS (names read with `env | grep -o '^GIT_[A-Z_0-9]*'`; values not read). With all nine removed
  (`env -u ...`), `git --no-replace-objects rev-parse` and `git show` still work in this repository.
- **R2-03, the committed feature runs.** All 18 FEATURE lines of the six committed runs (T-02 and T-01b, features,
  secpol and trace) match the stricter format `^FEATURE \S+ (PASS|FAIL|NOT_AVAILABLE) reason=\S+( \S+=\S*)*$`.

**The point for the lead (Q1).** Read literally, "refuse to run if any GIT_* environment variable is set" makes rule 9
and `s5-plant-check.sh` refuse in every builder shell (the nine variables above). The plan keeps the literal rule and
moves the cleaning to the callers: `acceptance-checks.sh` and the host tests run a6 and `s5-plant-check.sh` with every
GIT_* variable removed (names recorded in the output). The other choice is an allowlist of the harness's variables,
which is less strict. **Recommended: the literal rule.**

## 1. Commits, in order
`make host-test` passes before every commit. Files are staged by explicit path. Each red comes first, then the green,
both from clean builds (a fresh scratch clone, nothing reused). Reds go to `docs/evidence/T-02/r42-red.txt`, one
section per finding, each with its command and output.

| # | Content | Finding |
|---|---|---|
| 1 | R42 in `plan.md`, this plan | - |
| 2 | features_table: the stricter FEATURE lines | R2-03 |
| 3 | `--no-replace-objects` and the GIT_* refusal in `s5-plant-check.sh` and a6 rule 9; the callers clean GIT_* | R2-02 |
| 4 | The wall-side guard: no pointer casts, offsetof, unary & or *, pointer arithmetic | R2-01(a) |
| 5 | The wall-gap sweep host test | R2-01(b) |
| 6 | Drop sweep, a6-fail-tests list, acceptance-checks.sh rerun; report.md (R42 section, round 2 summary, the narrowed claim) | 4 |

Then stop.

## 2. R2-03: features_table (commit 2)
- A "FEATURE line" is every line of the program's section that is `FEATURE` or starts with `FEATURE ` (the parser's
  own result-line rule, `evidence.RESULT_RE`). This is a little stricter than "starts with 'FEATURE '".
- Each must match `^FEATURE (\S+) (PASS|FAIL|NOT_AVAILABLE) reason=(\S+)((?: \S+=\S*)*)$`. Otherwise the row is
  INCONCLUSIVE: `malformed FEATURE line: '<the line, up to 120 characters>'` (the first malformed line). Then the
  existing checks run as now: exactly one FEATURE line, the expected id, the exit code against the verdict.
- `evidence.FEATURE_RE` becomes this stricter pattern. Its only user is features_table (`grep -rn FEATURE_RE`), and
  the committed lines all match it (section 0).
- Red (in `r42-red.txt`): copies of the committed T-02 features, secpol and trace runs, under the scratch directory.
  Codex's copy has `... reason=open_read_stat_match BROKEN path=...`; the wrong-checkout copy adds an extra
  `FEATURE resmgr PASS` line. Both give PASS on today's features_table.
- Green: both copies give an INCONCLUSIVE resmgr row naming its line, and exit 3. Host tests are added for each
  variant, plus one each for a bad verdict, a missing `reason=` and a field with no `=`, each asserting its message.
- `test_features_table`'s committed-runs test and `test_a6_sim`'s T-01b test still give 9 PASS rows.

## 3. R2-02: replacement objects and the git environment (commit 3)
- **`s5-plant-check.sh`:** every git call becomes `git --no-replace-objects ...` (show, hash-object, rev-parse,
  ls-tree). Before anything else, if any GIT_* variable is set, it prints
  `s5 plant check: refused, GIT_* variables are set (<names>)` and exits 2.
- **a6:** the `git()` helper used by rule 9 (`replay_driver`, the fixtures, the replay sources) and the `git cat-file`
  in `has_s2_early()`, which sets the section list rules 8-10 check, use `--no-replace-objects`. `replay_problems()`
  refuses when any GIT_* variable is set: `rule 9: refused, GIT_* variables are set (<names>)`. That is a FAIL for a
  sim acceptance run. As today, `has_s2_early()` counts such an environment as "yes", the stricter section set.
- **Callers:**
  - `acceptance-checks.sh` removes every GIT_* variable at its start and prints the removed names;
  - the host tests that run a6 or the script on committed runs remove them too, with a helper in `test_a6_check`'s
    base `Case` and the s5 test;
  - the in-process rule 9 calls patch `os.environ`.
- **Tests:**
  - each refusal, with its message;
  - a test that builds a scratch clone with a replace ref (41c8e3d -> 2eaa949) and checks that rule 9's extracted
    `sim_core.h` and the script's `blob` line are 41c8e3d's (`41562414a081`), not 2eaa949's (`424c8e39e23a`).
- **Red:**
  - (i) Codex's setup (a bare GIT_DIR with alternates and the replace ref): today's `s5-plant-check.sh` prints
    `blob 424c8e39e23a` and EQUAL, claiming 41c8e3d;
  - (ii) a scratch clone whose own `.git` has the replace ref: the script prints the same wrong blob, and a probe
    of a6's `replay_driver()` shows that the `sim_core.h` it compiled is 2eaa949's.
- **Green:** (i) both are refused; (ii) both are unaffected (41c8e3d's blob).
- **Not in R42, so not changed:** `host/src_stamp.py`'s git calls (a6 rule 1, A5). Whether a replace ref can mislead
  them is **UNVERIFIED**; I can test it if the lead wants.

## 4. R2-01(a): the wall-side guard (commit 4)
The rules apply to `sim_note_wall`, `sim_stamp` and the six wrappers (`sim_start`, `sim_tick`, `sim_writer_opened`,
`sim_writer_closed`, `sim_cmd_precheck`, `sim_cmd_apply`), on the text without comments and strings. Each is a
separate check with its own message:
1. no `offsetof`;
2. no cast to a pointer type: a parenthesised type name ending in `*`, such as `(char *)`, `(int64_t *)`, `(void *)`
   or `(struct sim *)`. Integer casts such as `(int64_t)gap` stay allowed;
3. no unary `&` (an `&` that is not `&&` and does not follow an operand). This is stricter than R42's "of the sim
   struct or its members": none of the eight functions uses one;
4. no unary `*` (dereference): these functions reach memory only through `->` and `[]`;
5. no pointer arithmetic, checked as:
   - (a) every pointer parameter (`s`, and `c` in `sim_cmd_apply`) appears only as `p->...` or as a whole call
     argument;
   - (b) no local pointer variable is declared;
   - (c) a subscript applies only to a member chain (`s->stalls[...]`, `s->evlog.ev[...]`, `s->rec[...]`, as today);
   - (d) no `+`, `-`, `++`, `--`, `+=` or `-=` directly next to a member chain whose last name is a pointer or array
     field. Those field names are read from the struct definitions in the core headers.

**Self-tests:**
- HEAD passes.
- Codex's statement fails (offsetof, the casts, `s` used without `->`).
- Two variants fail: `*(&s->tick + 1) += gap == 21000000u;` (no cast or offsetof: unary &, unary *, arithmetic) and
  `(&s->tick)[1] += gap == 21000000u;` (unary &, a subscript off a non-member).
- Each of the rules above fails once on its own one-line edit and asserts its message (the T-01 M5 lesson).
- m1-m15 are applied to a copy with `patch`: the guard (old and new parts together) passes on all but m10, and m10
  fails with its message.

**Limit, stated in report.md:** a disguised edit the text rules don't see is not caught by the guard; an out-of-bounds
subscript of an array member is an example. The behavioural net for such edits is part (b), and only at the gaps it
tests.

## 5. R2-01(b): the wall-gap sweep (commit 5)
- New in `tests/host/test_sim_replay.py`. The driver is `sim_replay.c`, built against the working tree's
  `target/include`, as that file's existing test already does.
- **Inputs:**
  - every simd section of the R39 acceptance run `sim-20261112T184819Z`: its scenario (the working tree's fixture,
    hash checked against the SCENARIO line) and its own WRITER/ACCEPT lines;
  - `t-motor.scn`, which no section uses, with an empty accept log.
  - The test asserts that the scenarios used are every `*.scn` in `target/tests/fixtures`.
- **Wall clocks:** uniform tick gaps of 1, 2, ..., 40 ms; and 5 seeds of jitter (Python `random.Random(seed)`), each
  tick's gap drawn uniformly from 1 to 40 ms in 1 µs steps.
- **Requirement:** every TRACE line without wall_ns, and every CONTACT line, equals the perfect-clock replay of the same
  input; a failure names the input, the clock and the first differing line.
- **Red** (`r42-red.txt`): a scratch clone of the commit before 4, with Codex's statement in its `sim_core.h`. Its
  `make host-test` passes (Codex reported `host-test: PASS (367 tests, 0 skipped)`; reproduced here).
- **Green:** with commits 4 and 5's tests in that clone, `make host-test` FAILs in both the guard test and the sweep
  (the 21 ms gap), each with its message. Unmutated, both pass.

## 6. Commit 6: the reruns and the report
- `a6_drop_sweep.py`: every new problem-producing statement must be killed, and its output goes to
  `a6-drop-sweep.txt`.
- `a6_fail_tests.py`: the list is regenerated, and its count is checked against the unittest total for the same files
  (the dcb80ac lesson).
- `acceptance-checks.sh`: rerun, with its output in `acceptance-checks.txt`.
- report.md:
  - an R42 section;
  - a round-2 summary (R2-01 to R2-03: finding, fix, red, green);
  - the wall-time claim narrowed as R42 words it: the checks catch wall-time use through names, parameters, casts
    and the tested gaps, not every disguised C edit.
- Then stop.
