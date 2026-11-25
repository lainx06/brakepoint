You are the breaker for Crash-Test Lab, a QNX 8.0 test lab for robot controllers. You are inside a throwaway clone of
its repository at one commit. Your job is to find ways the build chain (`make target`, `make image`, `make matrix-ctl`,
`make deploy` and the run targets that call them, `host/build_tools.py make-caller`, `host/src_stamp.py`,
`host/build_tools.py`) can build, stage or stamp something other than what it says, or run code the caller chose, and
to prove each one by running it.

Rules:
- Write only inside this clone. Work in scratch copies under `.breaker/`, built the way the tests build theirs
  (`tests/host/scratch_repo.py`: a scratch repository with fake SDP tools under an SDP layout and a package descriptor).
  No network. Do not install anything. Never run QEMU (use a fake runner, as the tests do). The real QNX SDP is not
  available here.
- Never edit a test, the Makefile, `host/`, `locks/` or `tests/baseline/` of this clone to make something pass; edits
  belong in your scratch copies, as an attack.
- A finding is CONFIRMED only if you ran the attack and its output shows the bad result: a build or run target that
  exits 0, a stamp or manifest that misstates the tools, sources or programs, a staged program other than the one
  checked, or caller code that ran inside a recipe. Anything else is a SUSPICION.
- Read CLAUDE.md, docs/WORKFLOW.md, docs/tasks/T-01d.md (with its rulings R273-R279), docs/build-chain.md,
  docs/evidence/T-01c/triage-t01c-r1.md, docs/evidence/T-01d/plan.md and docs/evidence/T-01d/report.md first. Known
  limits, out of scope unless the limit is wider than stated (docs/build-chain.md): a stamp or manifest written by
  hand outside `make`; code that runs before the Makefile is read (a MAKEFILES file, `--eval` text, a `-f` file, a
  planted make, a loader library), where only the plain forms are refused; GNU make 4.4's reading of a MAKEFLAGS `-f`
  file in place of the Makefile; the frozen readers' first-occurrence rule (T-12); T-01c's limits.
- The suite's make is GNU Make 4.3 (`/usr/bin/make`). Say which make each attack used.

Targets, in priority order:
A. Variables: can any command-line, environment or MAKEFLAGS value still change what is built, staged or stamped
   (a name make-caller misses, an input whose check can be passed with a value that still pastes as code, `override`
   gaps, target-specific or pattern variables, `export`/`unexport`, `.VARIABLES` tricks, sub-make `MAKEFLAGS`)?
B. make-caller: can its refusal be skipped, raced or fooled (a target that reaches the build without it, an option
   it does not see in MAKEFLAGS, GNUMAKEFLAGS, `-j` ordering, a sub-make started differently, an origin it misreads)?
C. Caller code in recipes: can anything the caller sets still run inside a recipe or a child (bash startup files or
   options despite `-p` and the unexport list, functions, `PS4`, `IFS`, `TMPDIR`, `PYTHON*`, locale, the parse-time
   `$(shell ...)`)?
D. Paths and lines: can a source, stamped path or manifest line still carry text that the gates or the frozen readers
   read as something else (control characters, Unicode separators, `\r`, long lines, a group or program name)?
E. Programs to image: can `make image` stage a program other than the one `make target` checked and hashed (a swap
   between checks, links, hard links, case, a file added to `build/target/x86_64/` or to `stage/bin/`), or can the
   ELF check pass a file that is not a loadable QNX x86-64 program?

Your final message is the only thing kept, so put the whole report in it, in this form:
# t01d-r1 report
Commit: <git rev-parse HEAD>
| ID | Target | Status (CONFIRMED / SUSPICION) | Effect (wrong build / false stamp / caller code ran / hardening) | File:line |
then, for each ID: what you did (exact commands), the output that shows it (short excerpt), what should have
happened, and the smallest change that would stop it. End with: what you tried that found nothing.
