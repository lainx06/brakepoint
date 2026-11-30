# The build chain: what `make target` and `make image` check

`make target` compiles every program of the lab (the files under `target/`) with the QNX SDP's `qcc`, and writes a
build stamp, `build/target/build-stamp.txt`. `make image` stages those programs into a QNX image with the SDP's
`mkqnximage`, and writes the deploy manifest, `build/deploy-manifest.txt`: the stamp, the tools used, and the SHA-256 of
every file the build stages into the image and of the image files themselves (`ifs.bin`, the disk and its data
files). The run checks (`host/a6_check.py`, `host/evidence.py`) read the manifest later.

The checks below make a build refuse, with a message, when its inputs are not the ones the stamp would name. They are
tests of the build's own inputs, run each time; they do not show that a program is correct, and a check that passes
shows only that none of the conditions below was met.

## What is checked

From card T-01b (rulings R26-R29, R42, R43):
- Every git call names this repository. A variable that would point git elsewhere (`GIT_DIR`, `GIT_WORK_TREE`, ...)
  or inject git configuration other than network settings (`http.*`, `credential.*`) and the ownership check
  (`safe.directory`) is refused, and every other `GIT_*` variable is removed.
- The stamp records the git blob of every file under the compiled tree, taken before and after compiling; a tree that
  changed during the build is refused. A mutant build starts from a copy of `target/` equal to HEAD's, with a
  committed patch.

From card T-01c (rulings R268-R271):
- git is one pinned program: the path, SHA-256 and version on the `git` line of `locks/host-tools.lock`.
- `qcc`, `mkqnximage` and `mkifs` come from `$QNX_HOST`, and each must be the file exactly one of the SDP's own package
  descriptors lists (SHA-512); a file two descriptors list is refused. The make running the Makefile is recorded: the
  system's or the SDP's.
- The build recipes look programs up in `/usr/bin` and `/bin` only (mkqnximage runs with the SDP's `$QNX_HOST/usr/bin`
  before them), never in a folder the caller put first on PATH.
- A normal build refuses a tree whose files under `target/` are not HEAD's blobs, before compiling.
- Every program built must have the headers of a QNX x86_64 executable.

From card T-01d (rulings R273, R276), after the review round t01c-r1:
- **Make variables (scope 1).** Every variable the Makefile sets is fixed with `override`, except seven inputs:
  `PROFILE`, `MUTANT`, `SECPOL_MODE`, `CTRL`, `NAME`, `RUN`, `RUN_DIR`. A build or run refuses any other variable set on
  make's command line (`QCCFLAGS=`, `GROUPS=`, `BIN=`, `SHELL=` ...), except nine names the Makefile assigns before it
  lists the caller's (lines 22-33, its parse-time flag check), whose command-line values are replaced unused; an input
  or QNX path whose value holds make or shell code, and an input outside its list. The QEMU runner command is
  `QEMU_RUNNER`, so `RUN=` is only a run id.
- **The caller's code (scope 2).** Recipe shells run as `bash -p`, which reads neither `BASH_ENV` nor `ENV`, imports no
  shell function and ignores `SHELLOPTS`, `BASHOPTS`, `CDPATH` and `GLOBIGNORE`; make leaves those out of every recipe's
  environment, so the programs a recipe starts don't see them either. A build refuses when `MAKEFILES` is set to a
  non-empty value, when make read any makefile besides this repository's `Makefile`, when make's own `MAKE` was set from
  outside, when the dynamic loader's `LD_PRELOAD`, `LD_AUDIT` or `LD_LIBRARY_PATH` is set to a non-empty value, and for
  the make flags `-e`, `-i`, `-n`, `-q`, `-t`, `-p` and `--eval`. The checks of `require-qnx` and `git-guard` run inside
  the build recipes, so `make -o git-guard` skips none of a build's checks (for `ktrace-decode` and `matrix`, see the
  stated limits).
- **Source groups (scope 3).** Each source group is a plain name and a folder directly under the tree being built,
  every `.c` compiled lies inside that tree (a link out of it is refused), and every program name is plain and comes
  from one source.
- **Stamped paths (scope 4).** A file name under the tree that holds a control character (a newline included) or bytes
  that are not UTF-8 is refused before any stamp line is written, because such a name could add lines of its own to the
  stamp. Each check of a mismatch count needs its count line to appear exactly once. `make image` checks its manifest
  under a temporary name and puts it in place only when no key appears twice and no file has two hash lines; a refused
  one is kept as `build/deploy-manifest.txt.refused`.
- **ELF (scope 5).** Every loadable segment must lie inside the file, with no more file bytes than memory bytes.
- **Programs tied to the image (scope 6).** The stamp lists every program's SHA-256 (`program_sha256 <hash> <name>`),
  taken from the bytes that were checked. `make image` refuses unless the programs it would stage are exactly that list
  with those hashes, checks the staged copies again after copying, and checks the manifest's hash lines against the
  list; the matrix image does the same for its four programs.

From card T-01e (rulings R280, R281, R282, R283), after the review round t01d-r1:
- **The child make (scope 1).** Every `$(MAKE)` line runs the file the parent make runs (`/proc/<pid>/exe`), never a
  `make` found on the caller's PATH, and each sub-make's first check refuses a make that is not the file, by real path
  and SHA-256, that its parent checked.
- **The tree at image time (scope 2).** `make image` refuses, before anything is staged, when any tracked file differs
  from HEAD; every file of HEAD's tree is hashed on disk, so an assume-unchanged flag hides nothing. An edit made
  before `make image` is now refused there first; the staged-file count (`stage_blob_mismatches`) is written into the
  manifest from the copies after staging and stays as a second check, made by the run checks (`host/evidence.py`)
  (R283 Q1).
- **The card text (scope 3).** `locks/card` is read by `host/build_tools.py card-id`, which accepts only one card id and
  a newline (the pattern `tools/loop/handoff.sh` uses), so no other text of the file reaches a recipe; every target that
  uses the card refuses a file that fails.
- **Pasted values (scope 4).** A build refuses a checkout folder whose path holds anything but letters, digits and
  `_ . / + -`, and an environment variable whose name starts with `GIT_` and holds anything but letters, digits and
  `_`; `ktrace-decode` checks its caller first, its host traceprinter against the package descriptors, and writes the
  home folder as `~` without making it program text.
- **The SDP's target tree (scope 5).** `QNX_TARGET` must be the target tree of the SDP that `QNX_HOST` names (real
  paths compared), and the trace image stages the SDP's traceprinter only as a regular file that exactly one package
  descriptor lists and that passes the ELF checks, with its hash checked again in the staged copy and the manifest.
- **The entry point (scope 6).** A program's entry point must lie in the bytes an executable segment maps from the
  file.
- **Startup files (R283 Q3).** Recipes run as `bash --norc -p -euo pipefail -c`, so a recipe's bash reads no startup
  file, even when it thinks rshd or sshd started it (stdin a socket, or `SSH_CLIENT` set).

From card T-01f (rulings R286, R287, R288), after the review round t01e-r1:
- **Make flags while the Makefile is read (scope 1).** The make flags make-caller refuses (`-e`, `-i`, `-n`, `-q`,
  `-t`, `-p` and `--eval`, and a `MAKEFLAGS` set on make's command line) are refused while make reads the Makefile,
  before any other line of it, with make's own error, so make stops with exit 2 even under `-i` or `-k`. Never run
  `make -p` in this repository: make prints its database, the environment's values included, before it stops.
- **The caller check in every recipe (scope 2).** Every recipe's first command is make-caller, `make qemu` and the
  targets that run inside the sandbox (`help`, `host-test`, `hero-test`, `a5-check`, `a6-check`, `clean` ...) included.
- **The home folder as data (scope 3).** The run script (`host/qemu-run.sh`), the A5 check (`host/a5-check.sh`) and
  the loop's review round and path printing (`tools/loop/review.sh`, `tools/loop/common.sh`) write the home folder as
  `~` by a step that reads HOME as data, never as sed program text; the A5 check writes the login name as `<login>`
  the same way and searches for it as a fixed string; `verify.sh` writes the path of the python3 it found into its
  wrapper as quoted shell data.
- **SDP paths (scope 4).** Each SDP file the build checks (qcc, mkqnximage, mkifs, make and the optional image tools,
  and both traceprinters) must have as its real path the SDP folder's real path followed by the path its package
  descriptor names: a link inside the SDP folder is refused, while a whole SDP reached through a link passes.
- **Address ranges (scope 5).** `elf-check` refuses a loadable segment whose address plus memory size passes the end of
  the 64-bit address space.

From card T-01g (ruling R316):
- **The calibration build (scope 1).** `make matrix CTRL=target/controllers/reference.c NAME=reference` builds one lab
  program twice, so `make matrix-ctl` adds no second program line for it and refuses unless the rebuilt binary's SHA-256
  is the line `make target` wrote (the image then holds the lab's own binary); a name twice in any other way is refused
  by `make image` as before.

## Stated limits (what these checks do not cover)

Kept from T-01c (its plan, `docs/evidence/T-01c/plan.md` section 6):
- A planted make: the make that reads the Makefile can skip any check in it.
- Other git callers: the baseline gate (the owner's copy from the baseline commit), `host/a6_check.py`,
  `host/verify_compare.py`, `verify.sh` and `host/verify_report.py` (the judge path, which uses the git on PATH by
  design), and `host/a5-check.sh`.
- Program lookups outside the build recipes: `host-test`'s gcc and python3, `hero-test`'s nodejs, `check-prereqs`,
  and the run recipes (which keep the caller's PATH for `host/qemu-run.sh`). Since T-01d the Makefile's read of
  `locks/card` runs `/usr/bin/env` with `/usr/bin:/bin` as PATH.
- `QNX_HOST` itself: nothing checks that it is the owner's SDP. A fake SDP with its own package descriptors passes the
  tool check; the descriptors' signatures are not checked.
- The files mkqnximage reads from its own folder, and any SDP tool its scripts call that the check does not list.
- Whether a tool with the pinned hash behaves as its version says; the SDP, the C library and QEMU themselves.

Kept from the start:
- A stamp or manifest written by hand, outside `make`, is outside every build check. Only the run checks and the replay
  read them later.

Added by T-01d:
- Code that runs before the Makefile is read: a `MAKEFILES` file, `--eval` text, a makefile given with `-f` before the
  Makefile, a planted make, or a library the dynamic loader puts into make itself. Each runs before any check and,
  written to hide itself, could undo the checks. The build refuses the plain forms (the variables and flags above);
  a prerequisite such code adds has already run by the time the build refuses.
- Under GNU make 4.4 (the SDP's make), a makefile named with `-f` in a MAKEFLAGS given in the environment is read
  instead of the repository's `Makefile` (GNU make 4.3 ignores it). The repository's Makefile and its checks then
  never run, and nothing it would build or stamp is made: this is the same limit as a stamp written outside `make`.
- An input the Makefile sets with `?=` (all but `SECPOL_MODE`, set with `:=`) still takes effect when given in the
  environment, as before, and is checked as a command-line one is. The environment's value of any other name the
  Makefile assigns has no effect and is not refused, except `MAKEFLAGS` (its refused flags are refused) and `PATH`
  outside the build recipes.
- `make -o` or `-W` on targets that are not builds (`ktrace-decode`, `matrix`'s own `git-guard`): those recipes check
  again, or build through `make target`.
- The readers' rule that the first of two repeated lines counts (card T-12 changes the readers).

Added by T-01e:
- A planted *parent* make is still the limit kept from T-01c: sub-makes run the parent's file, but nothing new checks
  the top-level make itself. `/proc/<pid>/exe` needs Linux's /proc.
- tracelogger is hashed from the checked target tree but not checked against a descriptor, and the SDP files mkqnximage
  puts into the image from `QNX_TARGET` are not checked one by one.
- `make -o target target` skips the build and records nothing; an untracked file outside `target/` does not stop an
  image; run folders of cards whose id does not start with `T-` are not accepted by the run targets.

Added by T-01f (R286):
- A second process that writes the SDP or `build/` while a build runs, between a check and the later read of the same
  file (t01e-r1's C1 and D1): each check covers only the bytes it read, and the build is run on a checkout and an SDP
  that no other process is writing.
- The SDP's headers and libraries that qcc reads are not checked against the package descriptors (C3); changing them
  changes the SDP itself.
- With `-p`, make prints its database, the environment's values included, before the Makefile's refusal stops it. A
  future make that records `--eval` in MAKEFLAGS under another name, or adds an option letter, passes the parse-time
  refusal; make-caller still refuses such a flag in the recipe.
