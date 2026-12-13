# T-13a step 5: A4's mutants, the barred-word check, the README "Commands" draft (NEXT B1; plan.md step 5)

Files: `docs/evidence/T-13a/mutants.py` and `mutants.txt`, `commands.md` (scope 5: the README's "Commands" section as a
draft; the README itself is not changed), `tools/test_t13a_words.py` (2 tests), `cli/brakepoint.py` (one local
variable renamed).

## A4's mutants
`python3 -I -B docs/evidence/T-13a/mutants.py` (`mutants.txt`): 12 mutants, one per exit-code branch of `grade`
(0; 1; 2 for an INCONCLUSIVE cell; 2 for no applying cell; 3 for the checker's exit 3; 3 for "cannot run"; 3 for bad
arguments), the -B wrapper, the JUnit form of INCONCLUSIVE, `diff`'s exit 3 and its pid match, and `verify`'s exit
code. Each search text occurs once in the source (the script refuses otherwise); each named test runs and passes on
the unmutated text and fails on the mutant: `MUTANTS caught=12 of 12`, `MUTANTS=PASS`, on source sha256
`6adea745...` (the committed `cli/brakepoint.py`). The mutant exists only in the child's memory (loaded as the module
`brakepoint`); nothing is written into the tree.

## The barred words (stricter, CLAUDE.md "Honesty")
Reading the step 4 source for the commands draft found a local variable named with one of the words CLAUDE.md bars
from code (`default_out`). A check was added first, `test_t13a_words.py`: the command's files and `commands.md`, and
the text `grade` and `diff` print and write for five stand-in results, hold none of the words (the list as
`tests/host/test_checker_report.py` and `test_verify_sh.py` spell it). Red on the step 4 source: `W1:
cli/brakepoint.py holds barred words at (line, word) [(322, ...), (323, ...)]`, `FAILED (failures=1)`
(`red/words.txt`); the variable renamed `part`; green: 2 tests OK (`green/words.txt`); all five modules: 36 tests OK.

## Per-commit
Lists search (`suite/lists-s5.txt`): host/a5-check.sh item 4 takes the 7 files (no absolute path or login word:
checked); the walkers are step 2's. `index_matches_tree=YES` (7 files: 6 added, 1 changed). Fast set (step 4's plus
`test_t13a_words`): PASS 133 tests. Suite (suite-par): PASS 2575 tests, hero 56 (`suite/summary-s5.txt`).

## Notes for the lead
- `grade`'s default output folder (`build/brakepoint/grade-<run>-<UTC time>`) is not exercised by a test: a test would
  write into the checkout's build/. Every test and the acceptance give `--out`.
