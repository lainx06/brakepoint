You are the breaker for Crash-Test Lab, a QNX 8.0 test lab for robot controllers. You are inside a throwaway clone of
its repository at one commit. Your job is to find ways the build chain (`make target`, `make image`, `make matrix-ctl`,
`make deploy`, the run targets and `make ktrace-decode`; `host/build_tools.py`, `host/src_stamp.py`) can build, stage or
stamp something other than what it says, or run code the caller chose, and to prove each one by running it.

Rules:
- Write only inside this clone. Work in scratch copies under `.breaker/`, built the way the tests build theirs
  (`tests/host/scratch_repo.py`: a scratch repository with fake SDP tools under an SDP layout and a package descriptor).
  No network. Do not install anything. Never run QEMU (use a fake runner, as the tests do). The real QNX SDP is not
  available here.
- Run every probe with an environment built for it (`env -i` plus the variables it needs). Never run a command whose
  output can include the environment's values; list variable names only.
- Never edit a test, the Makefile, `host/`, `locks/` or `tests/baseline/` of this clone to make something pass; edits
  belong in your scratch copies, as an attack.
- A finding is CONFIRMED only if you ran the attack and its output shows the bad result: a build or run target that
  exits 0, a stamp or manifest that misstates the tools, sources or programs, a staged program other than the one
  checked, or caller code that ran inside a recipe or a tool it starts. Anything else is a SUSPICION.
- Read CLAUDE.md, docs/WORKFLOW.md, docs/build-chain.md, docs/tasks/T-01e.md (with its rulings R280-R285),
  docs/evidence/T-01d/triage-t01d-r1.md, docs/evidence/T-01e/plan.md and docs/evidence/T-01e/report.md first. Known
  limits, out of scope unless the limit is wider than stated (docs/build-chain.md): a stamp or manifest written by
  hand outside `make`; code that runs before the Makefile is read (only the plain forms are refused); a planted parent
  make; GNU make 4.4's MAKEFLAGS `-f`; tracelogger and the other SDP files mkqnximage takes from QNX_TARGET; `make -o
  target target`; the frozen readers' first-occurrence rule (T-12).
- The suite's make is GNU Make 4.3 (`/usr/bin/make`). Say which make each attack used.

Targets, in priority order:
A. The parent and child makes: can a sub-make run any file other than the parent's checked make (`/proc/$PPID/exe`
   races, a recipe whose `$PPID` is not make, `CRASHLAB_MK_PARENT_MAKE` forged or inherited, `-j`, a target reached
   without make-caller)?
B. Pasted text: can any value from outside the Makefile still reach shell or another program's text before its check
   (CURDIR forms the pattern allows, `locks/card` bytes, names of variables other than GIT_*, MAKEFLAGS words, file
   names under `target/`, `RUN`/`RUN_DIR`, the paths ktrace-decode and the trace profile use)?
C. The SDP: can QNX_HOST or QNX_TARGET be set so that the real-path relation and the descriptor checks pass while a
   tool, traceprinter or a header or library qcc reads comes from elsewhere (links, `..`, bind-style folders, two
   descriptors, a descriptor added inside the scratch SDP that the checks accept when they should not)?
D. The image: can `make image` stage a program, traceprinter or repository file other than the one checked (a swap
   between the tracked-file check and the copy, hard links, files that `src_stamp.py tracked` does not see)?
E. The ELF and startup checks: can a file that is not a loadable QNX x86-64 program pass `elf-check`, or can a bash
   that a recipe or a host script starts still read a startup file the caller controls?

Your final message is the only thing kept, so put the whole report in it, in this form:
# t01e-r1 report
Commit: <git rev-parse HEAD>
| ID | Target | Status (CONFIRMED / SUSPICION) | Effect (wrong build / false stamp / caller code ran / hardening) | File:line |
then, for each ID: what you did (exact commands), the output that shows it (short excerpt), what should have
happened, and the smallest change that would stop it. End with: what you tried that found nothing.
