# Draft for the README: "Commands" (T-13a scope 5; not the README itself)

## Commands
`./brakepoint` gates a change on the frozen checker's verdicts and compares two runs. It needs python3 only (the
standard library; no QNX, nothing installed) and judges runs that are already recorded: it runs the checker's
`matrix` command (`checker/check.py`) and shows the checker's own cells. It never makes or changes a verdict.

| Command | What it does | Exit |
|---|---|---|
| `./brakepoint grade <run folder> [--rows C1,C2,...] [--out DIR]` | Runs the checker on the run and writes into DIR `junit.xml` (one test case per row and rule: FAIL a failure, INCONCLUSIVE an error, "does not apply" skipped), `summary.md` (every cell, then one sentence saying why the exit code is what it is) and `checker/`, the checker's own reports. Without `--rows`, every row of the run's serial log. DIR must be new or empty; by default `build/brakepoint/grade-<run>-<UTC time>` | 0 every applying cell is PASS; 1 a cell is FAIL; 2 no cell is FAIL and a cell is INCONCLUSIVE, or no cell applies; 3 the checker refused the run as tampered with or broken, or could not run, or the arguments are bad |
| `./brakepoint diff <run A> <run B> [--rows ...]` | Per row, each rule's cell of A beside B's, and the row's device-use facts from each run's records beside each other: whether the controller opened the log device and the motor, how many motor and log writes simd accepted, how many opens and messages it refused. Facts from the records, never verdicts | 0 the checker judged both runs (whatever the cells); 3 it could not, or the arguments are bad |
| `./brakepoint verify [args]` | `./verify.sh` with the same arguments | `verify.sh`'s own |

The exit code of `grade` is a gate for CI, never a verdict of its own: a job that runs `grade` on a recorded run and
keeps `junit.xml` as its test report blocks a merge on FAIL or INCONCLUSIVE. Every verdict is about what simd
recorded in one row of one run, in emulation, under the assumptions each row's report lists.
