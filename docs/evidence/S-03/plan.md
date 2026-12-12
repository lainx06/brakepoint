# S-03 plan (NEXT 133; card docs/tasks/S-03.md with R412)

Engineering output, not published (R187). Process tooling for the builder's loop: nothing under the lab's frozen
paths changes, and `make host-test` stays the serial gate at a card's close and at the freeze.

R412 item 3: the plan goes in the record and is not waited on. It was fixed after the probe (R412 item 2, the
report's section 1) and before any committed code; what the probe changed in it is marked "from the probe".

## 1. Files

| File | What |
|---|---|
| `tools/loop/suite-par.py` | the runner (scope 1) |
| `tools/loop/serial-modules.txt` | the modules run one at a time, with reasons (scope 2); none found |
| `docs/evidence/S-03/tools/test_s03_suite_par.py`, `s03kit.py` | the runner's tests, on scratch trees; run by `make host-test` and by the runner itself, as every `docs/evidence/*/tools` folder is |
| `docs/evidence/S-03/suite.sh` | the builder's suite script from S-03 on (scope 3): the runner, or `make host-test` with `close` |
| `docs/evidence/S-03/a1.sh`, `a1_compare.py`, `no_sdp_env.sh`, `index_check.py` | A1 and A3 |
| `docs/evidence/S-03/a2_red.py`, `mutants.py`, `shared_paths.py` | A2 and A5's record, the conditions shown failing, the search behind scope 2 |
| `docs/evidence/S-03/probe/` | the probe's two throwaway runners, its comparison script and its records |

## 2. The runner's design

1. **What it mirrors.** The Makefile's `host-test` recipe: the `contract_layout` step, `tests/host`, then each
   `docs/evidence/*/tools`; and `tests/host/run.py`'s discovery and runner. Both texts are pinned by sha256 in the
   runner, which refuses to start when either differs: a step added to the recipe would otherwise be left out
   silently. (Not asked by the card; it only refuses more.)
2. **One process per module, the folder loaded whole** (from the probe). Each process runs `python3 -I`, loads the
   folder exactly as run.py does (same pattern, same top-level folder, every module imported in the loader's order),
   then runs only the tests the loader got from that module's file, in the loader's order. Run 1 of the probe loaded
   each module alone, as the card's sentence can be read, and two modules of `docs/evidence/P-01b/tools` could not
   load: they import a helper whose folder a sibling module puts on the path. No test is changed and none is left
   out, filtered or re-ordered inside a module.
3. **Fail closed.** A module passes only with exit 0, a result record its process wrote, at least one test run, every
   test it was given run, and unittest's own "successful". A folder passes only if every module passes, its processes
   agree on the folder's number of tests, and their tests add up to it. A timeout (`--timeout`, 900 s by default)
   kills the module's process group and fails it. This is stricter than run.py in the cases the runner's head lists;
   each is planted in the tests beside run.py's own answer on the same tree.
4. **Output.** Each module's output whole, with its exit, counts, seconds and phase; one `host-test (<folder>):` line
   per folder; the times; last `host-test: PASS (<n> tests, <s> skipped)` with `<n>` the total of all folders, or
   `host-test: FAIL (...)` with the modules named. tests/host has its own `host-test (tests/host):` line, so the
   total's line is the only one that starts `host-test:`.
5. **`--only`, `--failfast`** (R405 item 4's fast set). `--only` runs the named modules and prints `only:` lines,
   never a `host-test` line: a part of the suite cannot be read as the suite. `--failfast` stops between modules,
   never inside one.
6. **`serial-modules.txt`.** `<folder>/<module file> <reason>` per line; a line that names no module of the tree is
   refused. Listed modules run one at a time after the others.
7. **No suite beside a QEMU.** The card's `pgrep -x qemu-system-x86`, and two files (from a measurement made while
   planning: a sandboxed command sees only its own processes, 5 of them, so pgrep cannot see the owner's QEMU from
   the builder's sandbox): `build/run/active.pid` not empty, and a `build/run-block/` log without its
   `run-block: block exit=` line whose block's time limit has not passed.
8. **Signals.** SIGTERM, SIGINT and SIGHUP kill the running modules' process groups and the run FAILs.

## 3. Acceptance, as planned

- **A1, A3:** `a1.sh`: `suite.sh a1-serial close` (`make host-test`, the commit's own serial suite), `suite.sh
  a1-par1`, `suite.sh a1-par2`, one after the other with nothing beside them, on the staged tree; `a1_compare.py`
  writes the three sorted (folder, test id, outcome) lists with their totals and their `diff -U0`, checks each list's
  count against its runner's own numbers, plants a change to show the comparison sees one, and prints A1 and A3.
- **A2, A5:** the tests (each of the card's five plants and the stand-in process, with more), and `a2_red.py`, which
  prints the five red runs and the refusal as a record. `mutants.py` removes each condition of the runner in a
  scratch copy and requires the test named for it to fail there.
- **A4:** `git diff --cached --name-only` before the commit; the card's own command can only run after it.

## 4. Where this differs from the card's words

1. Scope 1 "runs each module in its own process ... as tests/host/run.py discovers it": each process loads the whole
   folder first (2.2). Read as within the card: the module's tests still run in a process of their own.
2. Scope 1 "the same final lines tests/host/run.py prints": the total's line is run.py's line with the total; the
   folders' lines carry the folder's name, tests/host included (2.4).
3. Scope 1 "refuses to start while a QEMU runs (pgrep ...)": two more ways to find one (2.7).
4. The pins (2.1) and the stricter cases (2.3) are additions; each only refuses or fails more, and each has a test.
