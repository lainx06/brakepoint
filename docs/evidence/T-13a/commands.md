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
| `./brakepoint explain <run folder> <row> <rule>` | The checker's own cell and sentence for that rule of that row, the rule's section of the checker's row report as written (margin, numbers, evidence chain, doubts, stated limits), and the serial log's lines at the ticks the evidence chain names | 0 printed; 3 an unknown row or rule, the checker could not give the row's report, or bad arguments |
| `./brakepoint export <run folder> --out FILE [--rows ...]` | A reproducible archive (`.tar`, `.tar.gz` or `.tgz`): the run folder as it is, the checker's outputs on it, `EXPORT.txt` and `MANIFEST.sha256` (the sha256 of every other file); names sorted, every time 0, owner and group 0, so two exports of one run are byte for byte equal | 0 written; 3 not (FILE exists or is inside the run, the run holds a link, the checker wrote no matrix, bad arguments) |
| `./brakepoint doctor` | Read-only checks of what `./verify.sh` needs here (Python, its tools on PATH, the tag it compares with, its run list, its records and scripts, free space) and of what the lab needs (the pinned QEMU's and git's sha256 from `locks/host-tools.lock`, the SDP's variables, `qcc`); one PASS or FAIL line each; no value of an environment variable is printed | 0 every check `verify.sh` needs passes; 1 one fails (the lab's checks do not change it) |

The exit code of `grade` is a gate for CI, never a verdict of its own: a job that runs `grade` on a recorded run and
keeps `junit.xml` as its test report blocks a merge on FAIL or INCONCLUSIVE. Every verdict is about what simd
recorded in one row of one run, in emulation, under the assumptions each row's report lists.

### Examples (from `docs/evidence/T-13a/acceptance.txt`, the swapped `checker/`; tables cut to a few rows here)
```
$ ./brakepoint grade docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --out build/l1-grade
| Row | Controller | Scenario | Fault | K1 No contact | K2 Stops within the envelope | ...
| C2 | reference | f1.scn | none | PASS | PASS | does not apply | PASS | ...
| C3 | buggy-fast | f1.scn | none | FAIL | FAIL | does not apply | PASS | ...
Exit 1: 6 of 42 applying cells are FAIL (C3 K1, C3 K2, C7 K1, C7 K2, I1 K4, I2 K4).
$ echo $?
1
```
```
$ ./brakepoint diff docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z docs/evidence/T-04b/runs/matrix-ai-patch-2-20261117T225154Z --rows M1,M2,M3,M4,M5
## Row M1
| K4 | INCONCLUSIVE | PASS | differs |
| log device opened by the controller (a CLIENT device=log line of its pid) | no | yes |
| log writes accepted (SUMMARY log) | 0 | 394 |
Exit 0: the checker judged both runs (the exit code says nothing about the verdicts).
```
A run whose record was changed after it was made (one byte of `serial.log`) gives exit 3, the checker's refusal; a run
cut short gives exit 2, every cell INCONCLUSIVE.
```
$ ./brakepoint explain docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z C7 K2
The checker's cell: FAIL
The checker's sentence: FAIL: the robot braked 0.09 m too late.
## K2 Stops within the envelope
...
- tick 510: TRACE 510 7970000 2000000 2000 OK 1030 1070 508 1 1 0 110286277583
- tick 505: ACCEPT 505 494 2000
$ ./brakepoint export docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z --out l1.tar
brakepoint: wrote l1.tar: 47 files of run lab-20261212T170149Z and the checker's outputs (checker exit 0), sha256 ee8a9879...
$ ./brakepoint doctor
doctor: PASS verify.sh: python3 3.12.3 runs this command (3.9 or later needed; this lab's records were made with 3.12)
doctor: FAIL verify.sh: this checkout is a git clone holding the tag checker-v8 that verify.sh compares with
...
```
(From `acceptance-b2.txt`. That doctor run was on this branch before the owner's tag `checker-v8` and its
`docs/verify-v8/` records existed, so it exits 1: `verify.sh` cannot run here yet.)
