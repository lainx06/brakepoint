# T-04c: the owner's decode step (plan.md 2.2; R151, R156)

QNX's `traceprinter` decodes a kernel trace (`.kev`) into text. It checks the QNX license, which the builder's sandbox
cannot read, so the owner runs it. Two committed runs need it, for the two FAIL rows whose kernel facts the reports
show (R151; Q4):
- `docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z`, row M5;
- `docs/evidence/T-03c/runs/lab-20261116T222413Z`, row C7 (its C6 is decoded too: the recipe decodes every traced row).

`make ktrace-decode RUN_DIR=...` (milestone 2's change to the Makefile; tested in `tests/host/test_ktrace_decode.py`
with a fake traceprinter) decodes each traced row twice into `build/ktrace/<run>/`. It refuses if the two passes
differ, if a `.kev` is not the committed file that the run's `ktrace.txt` records, or if the run is not committed.
Nothing under `docs/` is written. The builder then filters and checks the texts inside the sandbox, and commits the
filtered texts and records.

## The steps (a plain shell at the repository root, outside the sandbox; a clean tree)
```
. ~/qnx800/qnxsdp-env.sh
timeout --kill-after=30 900 make ktrace-decode RUN_DIR=docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z; echo "exit=$?"
timeout --kill-after=30 900 make ktrace-decode RUN_DIR=docs/evidence/T-03c/runs/lab-20261116T222413Z; echo "exit=$?"
```
Expected for each:
- `exit=0`;
- a last line `decoded rows: M5; record: build/ktrace/matrix-logblock-20261117T223608Z/decode.txt` (and `decoded
  rows: C6 C7; ...` for the T-03c run);
- a `decode.txt` with `second_pass=identical` for every row.

Each full text is about 18 MB. The owner sends back only the two `exit=` lines; the builder reads `build/ktrace/`.
