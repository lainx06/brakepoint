# Brakepoint (Crash-Test Lab): builder rules
Short on purpose: each rule says why. The detailed lessons behind them are in `docs/lessons.md`; read the section for
a topic before working on it (index at the end). docs/CONTEXT.md decides scope, docs/WORKFLOW.md the process.

## How we work
- One card per session; post a plan and wait for the lead's OK. *Why: the owner approves every card.*
- A NEXT states the goal, the checks that show it is done, and where to stop. You choose how. Stop only in WORKFLOW
  R405 item 1's cases; any other surprise goes in the step record under `Notes for the lead`, and you go on.
  *Why: stops cost about an hour each; notes cost nothing and the lead still sees them.*
- Every NEXT, without being told: check branch and HEAD; copy the NEXT to `docs/evidence/<card>/next-<N>.txt`; before
  staging, run the lists search and read every listing it names; stage by path; record `index_matches_tree=YES`;
  the fast set, then `tools/loop/suite-par.py` (a card's close and the freeze's rehearsal
  run `make host-test`, R413); commit; hand off. *Why: these caught real faults (R388, R317).*
- After a compaction, re-read the NEXT's copy, the card's rulings and the resume note's `NOW` section (60 lines at
  most, rewritten each commit); state facts from files, never from the summary; count compactions in the hand-off.
  *Why: a summary drops hashes and rulings.*
- Hard stop 23:50 New York time: at the warning, stop at a committed point and hand off. *Owner's rule.*

## Honesty (verbatim, never relaxed)
- Verdicts: PASS / FAIL / INCONCLUSIVE only, each with its scope and assumptions. A test never proves anything: never
  write PROVEN or verified. Never write safe, secure, guaranteed, certified or real-time in code, output or docs.
- Timing results are "in emulation, under these assumptions", followed by the assumption list.
- The checker judges the simulated plant's own records only; missing or incomplete evidence is INCONCLUSIVE, never
  PASS. The checker contains no AI and no network calls.
- Every claim comes with the command that produced it and its output; mark anything not run as UNVERIFIED. Say "none
  known in what has been tested", never "no bugs". Counts come from a listing made for that report.
- Never change an expected output, fixture, scenario or threshold to make a check pass; never edit tests/baseline/.
  An unrequested change may only make checks stricter, with tests. Show every fix red first, then green, from clean
  builds. *Why: the project's whole value is that its verdicts can be trusted.*

## Safety of the machine
- Never sudo or install; print the command for the owner. Never read .env, ~/.ssh, licence files or credentials; never
  write a secret anywhere. No network unless the card names it. *Why: the owner's machine and accounts.*
- No stdin reads in shell commands; `timeout` on every background command, QEMU included. Stop jobs by PID, never
  `pkill -f` (it once killed the builder's own shell). Shut QEMU down cleanly.
- Before a suite, `compgen -e` shows no QNX_ names (the suite's builds refuse the SDP's make; R311). On this machine
  (EXPO on): `git fsck --full` before each push and card close; a suite that crashes or reports corruption is rerun
  once, both recorded, and the commit waits for a clean run (R305).
- Stay under 20 GB of new scratch and 20 GB of memory; check free disk and memory before heavy steps.
- QEMU runs only through a block the lead has listed in `_lead/APPROVED.txt`, by `tools/loop/run-block.sh`; images are
  built in the owner's command, never in a block; one block at a time, and nothing else loads the machine while it
  runs. *Why: timing results need a quiet machine, and the guard checks what a block runs.*

## Evidence and git
- Evidence goes in `docs/evidence/<card>/`. Record the SHA-256 of every input and binary, tool versions and exact
  command lines. Before an "identical" check, assert both inputs exist and are non-empty.
- Never edit a tracked file between a build and its run. *Why: the run checks HEAD against its build.*
- The full suite before every commit; run it, read it, then commit in a separate step. Commit locally by path; never
  push, never rewrite history; no secrets, absolute paths, user names or third-party code (LICENSE's name is the one
  exception). Copy no code from QNX samples, tutorials or the RING3 repo; reading and citing is fine.
- Owner steps run in the Ubuntu terminal app, never VS Code's (it sets GIT_* variables the guards refuse); `next.sh`
  and `handoff.sh` are typed by the owner with `!`.

## Lessons index (`docs/lessons.md`)
Read the section before touching its topic: **make and the Makefile** (T-01d, T-01f, T-04b, T-04g) · **bash and shell
text** (P-01, P-01c, T-01e, T-04g) · **guards and text scans** (P-01, P-01b, T-01c, T-01f, T-17) · **tests and
`unittest -v` parsing** (T-01d, T-01f, T-15, T-04c) · **mutants and red/green** (T-01f, T-07, T-16, T-04c) · **QEMU,
blocks and timing** (S-01, S-02, T-01g, T-11, T-04d) · **traces and the IDE** (T-04d, T-07b) · **QNX APIs and the
security policy** (T-01 M2/M5, S-02, T-07b) · **records, copies and runs/ walkers** (SP-01, T-11, T-17, T-07b) ·
**the machine-fault rule** (R305).
