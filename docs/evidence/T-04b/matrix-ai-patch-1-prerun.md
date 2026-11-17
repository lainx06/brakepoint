# T-04b: the matrix run of ai-patch-1 -- pre-run record

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, nothing else
started by the builder while it runs (the PC idle on the builder's side), no push. No tracked file is edited between
this commit and the end of the run.

## Before
- Free disk: 928G (`df -h --output=avail .`); memory: 17 GiB available (`free -g`). QEMU uses 1 GiB.
- `python3 -I host/freeze_check.py . T-04b`: `lab_freeze=2f30d6775a98f9906d562b4cc2a3ede3674c0127`,
  `lab_freeze_changed_files=0`, `checker_v4=2dbbe4acdc3250b9f921a3974ad320c9b05e8736`, `checker_v4_changed_files=0`.
  `make matrix` runs it again before it builds and refuses on any change; the run's manifest records its lines.
- The controller: `docs/evidence/T-04b/ai-patch-1/agent/plain.c`, committed as the agent produced it (`d16496c`;
  `agent-output-check.txt`). It is built by the lab, with the lab's flags and the lab's headers only (R135 Q7): no file
  of the agent's is changed, and its own build output in `agent/out/` is not used.

## The command
```
. ~/qnx800/qnxsdp-env.sh
timeout --kill-after=30 1500 make matrix CTRL=docs/evidence/T-04b/ai-patch-1/agent/plain.c NAME=ai-patch-1 > build/console/t04b-matrix-ai-patch-1.txt 2>&1
```
Afterwards, inside the sandbox:
- `python3 -I host/a6_check.py docs/evidence/T-04b/runs --only <the run>`;
- `make matrix-judge RUN=<the run>` (checker-v4).

## Stated before the run
- No verdict is predicted for an AI-written controller. Its verdicts are whatever the lab finds (card, R109, R112).
- If it does not build with the lab's flags, that is its result (R109), recorded from the make output.
- If it builds and runs, the evidence must show:
  - COMPLETE;
  - `TESTS total=5 inconclusive=0` for a6 to accept the run;
  - in the manifest, `lab_freeze` and `checker_v4` at the commits above with 0 files changed, and `ktrace_rows=M5`.

  A run a6 refuses is INCONCLUSIVE in every rule, and is reported as such, not re-run.
- In emulation (QEMU TCG on this laptop), under the scenarios' assumptions (`matrix-prerun.md`). A PASS says only that
  no rule broke in that run.
