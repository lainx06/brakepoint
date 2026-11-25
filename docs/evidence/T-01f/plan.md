# T-01f plan: the t01e-r1 fixes (-i at parse time, qemu's caller check, HOME as data, SDP paths, ELF addresses)

Card: `docs/tasks/T-01f.md` (R287; approved by the owner, "Approve, before T-04f"). NEXT 29 (next.sh: number 29, sha256
`b83eea9c…`, print 3 of 12 on 2026-11-25). Start commit: **214db3d** (holds R286-R287; HEAD when this plan was written).
Builder: Opus 5.5 (`claude-opus-5-5`); the card names effort xhigh (not readable from inside the session: UNVERIFIED).
Compaction: none in this session. At its start every tool call was refused by a stale `~/.crashlab-loop-stop` (set
18:24:54Z by the T-01e session's idle auto-compaction, the owner's reading); the owner removed it, then this session began
its work. `MODEL_API_KEY`: the owner checked that it is unset in this shell.

**Nothing is built yet.** This plan changes no tracked file. It adds only this folder: `plan.md`; `make_probe.py` and
`make-probe.txt` (what both makes show in MAKEFLAGS at parse time); `block_trial.py` and `block-trial.txt` (the block of
1.1 tried on both makes); `facts.py` and `facts.txt` (the real SDP's paths, the E1 rule over earlier programs, the start
commit's hashes); `loop-proposal.diff` (the exact tools/loop change of 1.3); and the suite records. `locks/card` is not
set.

## 0. What I read, and the facts this plan rests on
Read: CLAUDE.md (with "Lessons from T-01e"), docs/CONTEXT.md, docs/WORKFLOW.md, the card, `docs/tasks/T-01e.md`
(R282-R285), `docs/evidence/T-01e/triage-t01e-r1.md` (R286, R287), `docs/evidence/reviews/raw/t01e-r1/codex-last-message.txt`,
`docs/build-chain.md`, `docs/evidence/T-01e/plan.md` (its form), `Makefile`, `host/build_tools.py`, `host/qemu-run.sh`,
`host/a5-check.sh`, `tools/loop/review.sh`, `tools/loop/common.sh`, `verify.sh`, `tests/host/scratch_repo.py` (its
head), the T-01e tests' helpers and R285's five tests (B1p, E1, E1t, KT, E1u), `tests/host/test_t01d_makefile.py` (Mx),
`tests/host/test_t01d_build_inputs.py` (B1e, F2p, P2, P3, K4, K5), `tests/host/test_qemu_run.py` (its Scratch),
`docs/evidence/P-01/tools/loopkit.py` and `test_loop_review.py` (the loop tests), `docs/evidence/T-01e/a5.sh` (A5's
form), and grep listings of every tools/loop script, verify.sh and host/*.py (section 11). I did not read Codex's
`.breaker/probes.py`; the tests are written from the report's descriptions.

**Make at parse time (make-probe.txt; GNU make 4.3 = /usr/bin/make, 4.4.1 = the SDP's; a probe makefile, never the
repository's; each form given on the command line, in the environment's MAKEFLAGS with and without a dash, in
GNUMAKEFLAGS, as a command-line `MAKEFLAGS=` and to a `$(MAKE)` child):**
- P1 Each letter make-caller refuses (e i n q t p) is in MAKEFLAGS's first word at parse time, in every form, in both
  makes; with the allowed letters the word holds all of them (`-ki` shows `ik`). A child of a make given `-i` shows `iw`
  (4.3) or `i` (4.4.1). The flags work: with `-i` a recipe's failing line is ignored and make exits 0; `-n`, `-t` exit 0
  and `-q` exits 1 with no recipe run.
- P2 A `MAKEFLAGS=` on make's command line has `$(origin MAKEFLAGS)` = `command line` and its raw text (`-i`), and it
  takes effect (4.3 and 4.4.1: `-i` ignored the error, exit 0).
- P3 Long options: 4.3 shows `--trace`, `--warn-undefined-variables` and `--eval` at parse time but not `-j`, `-l`, `-I`,
  `-O`, `--debug`, `--no-silent`; 4.4.1 shows every one (` -j2`, ` -Otarget`, ` --debug=b`, ` --shuffle=<seed>`).
  When no letter is given, MAKEFLAGS starts with a space, so `$(firstword -$(MAKEFLAGS))` is `-`.
- P4 A parse-time `$(error)` makes both makes print `<file>:<line>: *** <text>.  Stop.` and exit 2 under every refused
  flag, also when it comes with `-k` (`-ki`); no recipe runs. **Under `-p` make still prints its database** (environment values
  included) before it stops; a refusal at the top of the makefile prints none of the makefile's own variables, one at
  its end prints them all.
- P5 Neither make shows a command-line variable's text in the raw parse-time MAKEFLAGS: 4.3 shows nothing, 4.4.1
  ` -- $(MAKEOVERRIDES)`, also for a value holding ` -i`, `$` or a leading `-`. An option make does not know, given in
  the environment's MAKEFLAGS, is dropped by 4.3 and makes 4.4.1 stop before reading any makefile (exit 2, "unrecognized
  option"). The environment's `MAKEFLAGS=-f other.mk` is not shown (T-01d K4's form; 4.4.1 reads the file, as T-01d
  recorded).
- P6 `--eval` (and 4.4's `-E`) is kept in the raw MAKEFLAGS as ` $(-*-eval-flags-*-)` in both makes; only the expanded
  value shows ` --eval=X:=1` (section 4 of make-probe.txt).
- P7 After the Makefile's own `override MAKEFLAGS += --no-builtin-rules --no-print-directory`, 4.3's MAKEFLAGS has no
  leading space (`--no-builtin-rules ...`), so its first word is no longer the letters: the caller's flags must be read
  before that line. A child sees `rs --no-print-directory` (4.3) or `rs -j2 --no-print-directory` (4.4.1, parent `-j2
  -s`). After that line 4.4.1's recipe MAKEFLAGS no longer holds ` -- $(MAKEOVERRIDES)` (the recipes pass their inputs
  to sub-makes explicitly, as today).
- P8 4.3's `make -O` alone dies with SIGSEGV (exit -11) in this sandbox; 4.4.1 with `-j2` and no TMPDIR fails "jobserver
  mkfifo: /tmp/...: Read-only file system" (the sandbox's /tmp). Neither is a case the build uses.

**The block of 1.1, tried (block-trial.txt):** 76 cases, 0 wrong: on both makes the honest forms run the recipe (no
flag; `-s -k`; `-B -r -R -L -S -w`; `-j2 --trace --warn-undefined-variables`; command-line variables, one holding
`a -i b`, one `-n`; the environment's `MAKEFLAGS=-I<dir>`, qnxsdp-env.sh's form; a sub-make after the line-47 form with
`-j2 -s`, and with a command-line variable), and every refused form stops with exit 2 and the block's own line, no recipe
run: each of e i n q t p in four forms, `-ki`, `-e -i -n` (all three named), `MAKEFLAGS=-k` on the command line,
`--eval`, `-E`, and the environment's `MAKEFLAGS=--eval=...`.

**The real SDP (facts.txt S0-S11):** `~/qnx800` is not a link; for qcc, mkifs, make, the host traceprinter, mkqnx6fsimg,
diskimage, mkfatfsimg, secpolcompile, mkqnximage, the target traceprinter and tracelogger, no path component below the
SDP folder is a link, and each file's real path is the SDP folder's real path followed by its descriptor path.

**ELF (facts.txt E1):** of 1082 ELF files under `build/`, `elf_problem()` accepts 451; the planned E1 rule accepts all
451. The SDP's target traceprinter passes both; the host traceprinter is a Linux program (elf-check is not applied to it).

**Bash (section 11, G1):** `compgen -e` lists only names that are shell identifiers: with `GIT_X$(touch${IFS}m)=1` and
`GIT_Y*=1` in the environment it listed only `GIT_PLAIN`, and no marker was made. So `host/a5-check.sh` 22 pastes only
plain names. (An odd-named variable is not a shell variable; bash passes it on to its children unchanged.)

**Start commit (facts.txt H0, H1):** HEAD 214db3ded221; the SHA-256 of each file this plan changes, as committed there
(Makefile `cbc27c62…`, host/build_tools.py `1937717a…`, host/qemu-run.sh `802467d3…`, host/a5-check.sh `d56557d8…`,
tools/loop/review.sh `3423a4c8…`, tools/loop/common.sh `0feefff5…`, verify.sh `e8e67589…`). A4 at 214db3d:
`lab_freeze=none`, `checker_v7_changed_files=0`. None of these files is baseline-guarded (verdicts.json `guarded`, 19
files) or a CHECKER_PATHS file.

## 1. The design

### 1.1 Scope 1 (A1): the refused flags at parse time
New block at the top of the Makefile, after the header comment and before every other line (before T-01d's origins
line, so nothing of the Makefile runs first, not even its parse-time `$(shell)`):
```make
# T-01f (scope 1, ruling R286 A1): the make flags make-caller refuses are refused here as well, while make reads this
# Makefile and before any other line of it runs, with make's own error, so make stops with exit 2 whatever -i, -k, -n,
# -q or -t would do with a refused recipe (plan facts P1-P6). MAKEFLAGS is read unexpanded and before this Makefile adds
# its own words to it (P7); neither make shows a command-line variable's text in it here (P5). The letters and reasons
# are host/build_tools.py's REFUSED_LETTERS (test FA1l); make-caller keeps its own check.
override CRASHLAB_MK_FLAGS := $(value MAKEFLAGS)
ifeq ($(origin MAKEFLAGS),command line)
  $(error refusing: MAKEFLAGS is set on make's command line; make stopped while reading the Makefile (T-01f scope 1))
endif
override CRASHLAB_MK_WHY_e := lets the environment replace the Makefile's assignments
override CRASHLAB_MK_WHY_i := passes over a refused step and goes on
override CRASHLAB_MK_WHY_n := runs the recipes that hold $$(MAKE) without the build
override CRASHLAB_MK_WHY_q := runs the recipes that hold $$(MAKE) without the build
override CRASHLAB_MK_WHY_t := runs the recipes that hold $$(MAKE) without the build
override CRASHLAB_MK_WHY_p := prints every variable's value, the environment's included
override CRASHLAB_MK_LETTERS := $(patsubst -%,%,$(firstword -$(CRASHLAB_MK_FLAGS)))
override CRASHLAB_MK_REFUSED := $(strip $(foreach c,e i n q t p,$(if $(findstring $(c),$(CRASHLAB_MK_LETTERS)),$(c))))
ifneq ($(CRASHLAB_MK_REFUSED),)
  $(error refusing: $(foreach c,$(CRASHLAB_MK_REFUSED),the make flag -$(c) is refused: it $(CRASHLAB_MK_WHY_$(c));) make stopped while reading the Makefile (T-01f scope 1))
endif
ifneq ($(findstring -*-eval-flags-*-,$(CRASHLAB_MK_FLAGS)),)
  $(error refusing: the make flag --eval is refused: its text is the caller's make code; make stopped while reading the Makefile (T-01f scope 1))
endif
```
This is block_trial.py's BLOCK with the comment added (the trial makefile had no comment). The `-i` refusal reads
`Makefile:<n>: *** refusing: the make flag -i is refused: it passes over a refused step and goes on; make stopped while
reading the Makefile (T-01f scope 1).  Stop.` The words "the make flag -X is refused" are make-caller's, so the T-01d
tests that look for "-e is refused", "-n is refused", "-i is refused" and "--eval is refused" (B1e, P2, P3) still find
them, now from make itself.

**Every flag make-caller refuses, mapped:**
| make-caller refuses | Seen at parse time | Rule |
|---|---|---|
| letters e i n q t p | yes, both makes, every form (P1) | the letter rule |
| `--eval` / `-E` | yes, as ` $(-*-eval-flags-*-)` (P6) | the eval rule |
| `MAKEFLAGS` on the command line (CRASHLAB_MK_CALLER: not an input) | origin `command line` (P2) | the origin rule |
| a letter outside BdkLrRsSw and e i n q t p | never: make writes only its own options (P5; make's letters are those 15) | none; make-caller |
| a word outside ALLOWED_WORDS / ALLOWED_PREFIXES | never: unknown options are dropped (4.3) or stop make (4.4.1) (P5); the words make writes are the allowed ones and `--eval` | none; make-caller |

A rule that can never fire cannot be shown failing (CLAUDE.md, T-01 M5), so there is no parse-time rule for the last
two rows; make-caller keeps its full check in every recipe, and with i, n, q, t refused at parse time a make-caller
refusal always ends the build with a non-zero exit.

### 1.2 Scope 2 (A2): make-caller in every recipe
Every recipe that starts a program, and what it runs or pastes from outside the Makefile:
| Recipe (Makefile at 214db3d) | Programs it starts | From outside the Makefile | make-caller first now | After |
|---|---|---|---|---|
| help 208 | card-id (CARD_CHECK) | CARD (an id by construction) pasted into echo | no | **added** |
| check-prereqs 220 | qemu-system-x86_64, qcc, ls, df, free, head from the caller's PATH | programs on the caller's PATH | no | **added** |
| require-qnx 232, git-guard 237 | build_tools.py, src_stamp.py | QNX_HOST, QNX_TARGET | yes | yes |
| card-check 242 (a prerequisite of the run targets: it runs before their recipes) | card-id | CARD pasted | no | **added** |
| target 253, image 353, deploy 536, matrix-ctl 611 | qcc, mkqnximage, the checks, `$(MAKE)` | QNX paths, CURDIR, inputs | yes | yes |
| boot-test 546, features 554, sim 563, lab 574, trace 664, secpol 672, matrix 593 | `$(MAKE)`, host/qemu-run.sh (its tools from the caller's PATH) | as above | yes | yes |
| matrix-judge 652 | python3 checker/check.py from the caller's PATH, tee | RUNS_DIR, RUN (read as a quoted variable) | no | **added** |
| qemu 682 | host/qemu-run.sh (interactive) | RUNS_DIR; qemu-run.sh's tools on the caller's PATH | no | **added (A2)** |
| ktrace-decode 697 | traceprinter, sha256sum, sed ... | QNX_HOST, RUN, RUN_DIR | yes | yes |
| host-test 764 | gcc, python3 from the caller's PATH | programs on the caller's PATH | no | **added** |
| hero-test 780 | nodejs/node, python3 from the caller's PATH | same | no | **added** |
| a5-check 789 | host/a5-check.sh (git, python3, grep, sed from PATH), tee | same | no | **added** |
| a6-check 794 | python3 host/a6_check.py, tee | RUNS_DIR; python3 on PATH | no | **added** |
| clean 800 | rm from the caller's PATH | same | no | **added** |

Each of the ten "no" rows runs a program found on the caller's PATH or pastes text read from a file, so each gets
`@$(CALLER_CHECK)` as its first recipe line (Q3); the existing first line loses its `@` (`.ONESHELL`: the first line's
`@` silences the whole recipe, as today). One visible change: `make clean`, whose `rm -rf build` line has no `@` now,
stops echoing it. Then every one of the 24 recipes starts with make-caller, and test FA2s reads
the Makefile and fails on any recipe that does not. The parse-time `$(shell)` (CARD, Makefile 64) is not a recipe; the
block of 1.1 runs before it. Measured in this session (section 11): none of LD_PRELOAD, LD_AUDIT, LD_LIBRARY_PATH,
MAKEFILES, MAKEFLAGS, QNX_HOST, QNX_TARGET, BASH_ENV, ENV is set, and every GIT_ name is plain, so `make host-test` and
`make hero-test` keep running in the builder's shell; the owner's shell already passes make-caller (`make target`, A5).

### 1.3 Scope 3 (B1 and the sweep): outside values as program text
Searched again (section 11): every tracked shell script under host/ and tools/ (`host/qemu-run.sh`, `host/a5-check.sh`,
and the nine tools/loop shell files: common.sh, handoff.sh, lead-sync.sh, next.sh, post-commit, review.sh, run-block.sh,
hooks/compact-stop.sh, hooks/time-guard.sh), verify.sh and the Makefile for sed, awk, grep, python3 -c, bash/sh -c, eval and `.`
with an expansion in their program text; every host/*.py and tools/loop/*.py for `shell=True`, os.system, eval, exec and
regular expressions built from a variable. **Program text (code):**
| # | Where (214db3d) | Outside value | Language | Fix |
|---|---|---|---|---|
| 1 | host/qemu-run.sh 84 `scrub()` (env.txt, commands.txt, every evidence copy) | HOME | sed | `scrub()` becomes a `python3 -I -c` filter whose text is a literal and which reads HOME from its environment: HOME without a final `/`, only when absolute, replaced as bytes (`data.replace(os.fsencode(home), b"~")`). Codex's B1 |
| 2 | host/a5-check.sh 32 `scrub()` | HOME | sed | the same filter |
| 3 | host/a5-check.sh 141 and 152 `sed "s/$login/<login>/g"` | the login name (`id -un`, found on PATH) | sed | bash's `${d//"$login"/<login>}` on the text (a quoted pattern is literal; no `&` or `~` in the replacement). **Builder finding** |
| 4 | tools/loop/review.sh 138 `sed -i -e "s#${HOME}#~#g"` | HOME | sed | a literal `python3 -I -c` that rewrites the file, HOME read from its environment (loop-proposal.diff) |
| 5 | tools/loop/common.sh 42 `loop_show` | HOME | sed | bash only: HOME without a final `/`; the path is shown with `~` only when it is the home folder or below it (quoted patterns) (loop-proposal.diff). For `/a/bc` with HOME `/a/b` the old form printed `~c`; the new prints `/a/bc` (FB1sb, Q13) |
| 6 | verify.sh 117 `printf '#!/bin/bash\nexec -a "$0" %s -B "$@"\n' "$(command -v python3)"` | the path of python3 on the caller's PATH, pasted unquoted into the wrapper script it then runs | bash | `%q` instead of `%s`: bash quotes the path as data. **Builder finding** (Q6: verify.sh is outside R287's file list) |
| 7 | Makefile 737, 749 (ktrace-decode) `sed -n "s/^row=$$r ..."` | a row id read from the run's ktrace.txt | sed | none: line 724 takes `r` only as `[A-Za-z0-9-]*`, which holds no sed syntax, so no red test can exist; listed |
| 8 | host/qemu-run.sh 311 `. /etc/os-release` | a system file, read as shell code | bash | none: a root-owned system file, trusted as the system's programs are (T-01b's tool rule); listed (Q10) |

**Patterns (regular expressions; they change what matches, never run a command):**
| # | Where | Outside value | Fix |
|---|---|---|---|
| 9 | host/a5-check.sh 139 (`counts login -Iw -e "$login"`) and 146 (`grep -a -c -w -- "$login"`) | the login name as a basic regular expression: a login `a.c` counts the word `abc` | `-wF` (the home and e-mail searches already use `-F`) (FB1w, Q5) |
| 10 | verify.sh 156 `grep -qx "A6 PASS run=$id (acceptance)"` | a run id from the run list (fields `[A-Za-z0-9_.,/=+-]`; `.` the only regex character) | none: a6_check.py prints the id it was given, so the pattern meets only its own id; a red test needs a fake a6 in a scratch judge clone; listed (Q5) |

**Read and found to be data (no change):** the Makefile's recipe pastes (CURDIR, CARD, QNX paths, GIT_* names, inputs:
T-01e plan 1.4's table, all checked by make-caller or card-id before they are pasted; the new recipes of 1.2 paste only
CARD-derived text); `host/a5-check.sh` 22 (GIT_ names, plain by bash's rule, G1) and 75 (`$kind`, the script's own
literals); `tools/loop/review.sh` 46 and 51 (`$flag`, `$value`: the script's own literals), 125 (HOME as a path);
`tools/loop/next.sh` 72 and 81 (its own pattern; a date from `date`); `tools/loop/handoff.sh` 102 (`$snapshot_py`, a
literal of the script, the values as argv), 105 (`grep -F` HOME); `tools/loop/post-commit` (single-quoted `bash -c`, the
value as `$1`); `host/qemu-run.sh` 85 (`tilde()`, bash only), 181 (`awk -v`: a value, not program text), 271-287 and
346-353 (literal `python3 -I -c` with argv); every host/*.py and tools/loop/*.py: argv lists, no shell, no eval or exec;
`host/hero_page.py` writes values into the page as JSON with `</` escaped (1241) and into HTML through `esc()` (638,
1138).

**The two tools/loop files after this card** (their exact change is `loop-proposal.diff`, which applies to 214db3d's
files; the fix commit holds these bytes, or the builder stops and asks):
```
50ead59efc50e09405aab1f72d015eacf68c6d21ae7fe0ebdd0b2358f6609a94  tools/loop/common.sh
d4fc150be45798c426369affebad8d1663d0053aec13f13c9defbf877a742a05  tools/loop/review.sh
```
No other tools/loop file changes. P01b-L1: the fix commit changes tools/loop/, and the owner's next `!` (the hand-off)
would run the new common.sh before the lead reads it in the mirror. So the lead rules on these bytes now, from the
diff, and before the first `!` after the fix commit the owner checks, in the Ubuntu terminal app:
`sha256sum tools/loop/common.sh tools/loop/review.sh` prints the two lines above.

### 1.4 Scope 4 (C2): a real path under the SDP's real root
In `check_tool()` (every tool sdp-tool checks: qcc, mkifs, mkqnximage, make, the host traceprinter, and the optional
mkqnx6fsimg, diskimage, mkfatfsimg, secpolcompile) and in `sdp-target traceprinter`, after the regular-file check and
before the file is read: refuse unless `os.path.realpath(full)` equals `os.path.realpath(QNX_BASE) + "/" + rel`, `rel`
being the path its descriptor names (`host/linux/x86_64/usr/bin/qcc`, `host/common/bin/mkqnximage`,
`target/qnx/x86_64/usr/bin/traceprinter`). That is: no link below the SDP folder on the way to the file, so the file is
the one at that path inside the SDP whose descriptors listed it. An SDP reached as a whole through a link (QNX_BASE
itself, or a folder above it) still passes (R282 condition 2); the real SDP passes (S1-S11). The reason, for example:
`qcc (<QNX_HOST>/usr/bin/qcc): its real path is not <the SDP's real path>/host/linux/x86_64/usr/bin/qcc: a link inside
the SDP leads elsewhere (T-01f scope 4)`, the SDP's path written with `~` (tilde()). It is stricter than "under the real
path of QNX_HOST" (Q4): it also refuses a link that stays inside the SDP, and a QNX_HOST whose own folder links out of
the SDP folder whose descriptors were read. mkqnximage is not under QNX_HOST at all (`../../common/bin`), so its root is
the SDP folder. make-id's SDP make goes through check_tool and gets the rule. tracelogger is hashed, not checked (T-01e's
stated limit), and is not changed here.

### 1.5 Scope 5 (E1): an address range that passes 2^64
In `elf_problem()`, each PT_LOAD after its existing checks (so every existing reason comes first, as today): refuse when
`p_memsz > 2**64 - p_vaddr` (written so nothing wraps): `PT_LOAD <i>: p_vaddr 0x<v> + p_memsz <m> passes the end of the
64-bit address space`. A range that ends exactly at 2^64 passes (the card: "exceeds 2^64"; Q8). Codex's header (entry and
vaddr 0xffffffffffffffff, 64 bytes) is refused; all 451 earlier programs and the real traceprinter pass (E1 facts).

### 1.6 Scope 6: R285's five tests, to their exact lines
| Test | Exact refusal line(s) it will require | Mutant (one `str.replace` in host/build_tools.py of a clean clone of the fix commit, asserted to change one place) |
|---|---|---|
| B1p | `build_tools: refusing: the caller's make (T-01d):` then `  this make is not the file its parent make checked (CRASHLAB_MK_PARENT_MAKE): run the build with one make, from the top` | M1: `"%s (CRASHLAB_MK_PARENT_MAKE): run the build with one make, from the top"` becomes `"%s (CRASHLAB_MK_PARENT_MAKE): refused (mutant M1)"` |
| E1, E1t | `build_tools: refusing: QNX_TARGET (<other>) is not the target tree of the SDP of QNX_HOST (<base>/target/qnx, both compared by their real paths; qnxsdp-env.sh sets both from one QNX_BASE)` (paths built by the test with tilde()'s rule) | M2: `"is not the target tree of the SDP of QNX_HOST (%s/target/qnx, "` becomes `"is refused (mutant M2) for QNX_HOST (%s/target/qnx, "` |
| KT | `build_tools: refusing: traceprinter (<QNX_HOST>/usr/bin/traceprinter): its SHA-512 is not listed in any SDP package descriptor for host/linux/x86_64/usr/bin/traceprinter` | M3: check_tool's `"%s (%s): its SHA-512 is not listed in any SDP package descriptor for %s%s"` becomes `"%s (%s): listed by no descriptor (mutant M3) for %s%s"` |
| E1u | `build_tools: refusing: traceprinter (<QNX_TARGET>/x86_64/usr/bin/traceprinter): its SHA-512 is not listed in any SDP package descriptor for target/qnx/x86_64/usr/bin/traceprinter` | M4: sdp-target's `"traceprinter (%s): its SHA-512 is not listed in any SDP package descriptor for %s%s"` becomes `"traceprinter (%s): listed by no descriptor (mutant M4) for %s%s"` |
Each mutant still refuses, with a non-zero exit and nothing made, and its text still holds the old needles ("its parent
make", "QNX_TARGET", "traceprinter" and "listed"). `mutants.py` runs, in that clone, the start commit's version of each
test (copied from 214db3d under another name) and the new one: expected old PASS, new FAIL, and each named test ran
(CLAUDE.md, T-04c). Each line is matched whole, after stripping a final `\r`; make's own lines around it are not.

### 1.7 Scope 7 (docs)
`docs/build-chain.md` gains "From card T-01f (rulings R286, R287), after the review round t01e-r1:" with one sentence
each: (1) the flags make-caller refuses (-e -i -n -q -t -p, --eval, and MAKEFLAGS set on make's command line) are
refused while make reads the Makefile, before any other line, with make's own error, so make stops with exit 2 even
under -i or -k; (2) every recipe's first command is make-caller, `make qemu` and the targets that run inside the sandbox
included; (3) the run script, the A5 check and the loop's review round and path printing write the home folder as `~` by
a step that reads HOME as data, never as sed program text, and verify.sh writes the path of the python3 it found into
its wrapper as quoted shell data; (4) each SDP file the build checks must have as its real path the SDP folder's real
path followed by the path its package descriptor names, so no link inside the SDP leads elsewhere, while an SDP reached
as a whole through a link passes; (5) elf-check refuses a loadable segment whose address plus memory size passes the end
of the 64-bit address space. "Added by T-01f" in the limits: a second process that writes the SDP or `build/` while a
build runs, between a check and the read it speaks for (R286 C1, D1), since a check speaks only about the bytes it read;
the SDP's headers and libraries that qcc reads, which are not checked against the descriptors (C3); with `-p` make prints
its database, the environment's values included, before the Makefile's refusal stops it (P4).

## 2. Tests (scope 8)
All on scratch repositories, the fake SDP and fake tools, never the real tree; each runs make (as `/usr/bin/make`,
argv[0] `make`), env, bash or a tool with an environment built for it (`ScratchRepo(..., minimal_env=True)` or a dict
of named variables), never the session's (R282 condition 3); a variable from the environment is set from Python. Every
failure message starts with its tag; `longMessage = False`. "Red" = fails on a clean clone of 214db3d holding the new
tests, for the reason named; "green" = passes on the fix. New files: `tests/host/test_t01f_build_chain.py` (make in
scratch repositories), `tests/host/test_t01f_units.py` (build_tools.py functions on data), `tests/host/test_t01f_scrub.py`
(qemu-run.sh, a5-check.sh, verify.sh), `docs/evidence/T-01f/tools/test_t01f_loop.py` (review.sh, common.sh; Q7).

| Tag | Case | Red on 214db3d (named reason) | Green |
|---|---|---|---|
| FA1 | Codex `ignore_errors`: `make target`, the environment's MAKEFLAGS=-i | exit 0 (make-caller refused, -i ignored it), no stamp | exit 2, the -i line of 1.1, no stamp, qcc never ran, no make-caller line |
| FA1f | each of e i n q t p in four forms (`-X`; MAKEFLAGS=-X; MAKEFLAGS=X; GNUMAKEFLAGS=-X), `make target` (24 subTests) | i, n, t exit 0, q exit 1; e and p exit 2 from make-caller's recipe line: no parse-time line | exit 2, that letter's line, nothing built, qcc never ran |
| FA1m | `make -e -i -n target` | exit 0 (-i, -n) | exit 2, one line naming -e, -i and -n in that order |
| FA1c | `make target MAKEFLAGS=-i` (command line) | exit 0 | exit 2, the command-line line |
| FA1e | `--eval=X:=1`, `-E X:=1`, the environment's MAKEFLAGS=--eval=X:=1; `make target` | exit 2 from make-caller (no parse-time line) | exit 2, the --eval line, no stamp |
| FA1p | `make -p help` | exit 0, help's lines printed | exit 2, the -p line; no help line and no CRASHLAB_MK_INPUTS in the output (nothing after the block was read) |
| FA1k | control: `make target` with -s, -k, -j2, --trace, --warn-undefined-variables, PROFILE=none on the command line | passes | passes |
| FA1l | units: the block's letters and reasons equal REFUSED_LETTERS; its --eval reason equals make-caller's | no block | equal |
| FA2 | Codex `no_caller_qemu`: `make qemu`, MAKEFLAGS=-e, a fake runner that exits 0 (T-01d's FAKE_RUNNER in host/qemu-run.sh's place) | exit 0, runner ran | exit 2, the -e line, runner never ran |
| FA2i | Codex's second: MAKEFLAGS=-i, the fake runner exits 7 | exit 0 | exit 2, runner never ran |
| FA2c | `make -o card-check qemu QCCFLAGS=-DX`: no parse-time rule covers QCCFLAGS, and `-o` skips card-check, which now runs make-caller first too, so the refusal comes from qemu's own recipe | exit 0, runner ran | make-caller's two lines (`build_tools: refusing: the caller's make (T-01d):`, `  the variable QCCFLAGS is set on the command line and is not an input (the inputs: PROFILE MUTANT SECPOL_MODE CTRL NAME RUN RUN_DIR)`), runner never ran |
| FA2r | the same for help, check-prereqs, card-check, matrix-judge (with `-o card-check`), host-test, hero-test, a5-check, a6-check, clean (9 subTests; each recipe's own effect is the marker: help's first line, check-prereqs' `qcc` line, card-check's exit 0, matrix-judge's "no run folder" line, a logging tests/host/run.py, hero-test's nodejs line, build/a5/a5.txt, build/a6/, a sentinel file under build/) | the recipe's effect happened; no make-caller line | the two lines; no effect |
| FA2s | the Makefile read as text: every recipe's first line is `@$(CALLER_CHECK)` | lists the 10 recipes of 1.2 | none |
| FB1 | Codex `qemu_home_sed`: host/qemu-run.sh with test_qemu_run's Scratch (the pinned fake QEMU), HOME `/h#b#;e touch M;s#c` (T-01e D1h's form) | marker made | no marker; COMPLETE; the records written |
| FB1c | control: HOME the scratch home that holds the fake SDP | env.txt shows `~/sdp/...`, not the path | the same |
| FB1a | host/a5-check.sh in a scratch repository with that HOME | marker made | no marker; A5's lines printed |
| FB1l | a planted `id` first on PATH printing `x/x/;e touch M;s/x`, and one tracked file with an absolute-path finding (its text built at run time, P-01's lesson) | marker made | no marker; the finding line printed |
| FB1lc | control: `id` printing `zqlogin`, the finding in `docs/zqlogin.txt` | its line reads `docs/<login>.txt: ...` | the same |
| FB1w | `id` printing `a.c`; a tracked file and a tracked .kev holding the word `abc` | items 4 and 4b FAIL ("login on 1 line(s)") | both PASS |
| FB1r | review.sh with P-01's fake codex, HOME a real scratch folder `<s>/h#b#;e touch M;s#c` | marker made (also by 214db3d's review.sh with the new common.sh: line 138 alone, an attribution run kept in the red evidence) | no marker; HOME written as `~` in the raw files; scrub.txt lists their hashes |
| FB1s | tools/loop/common.sh sourced by `bash --norc`, HOME as FB1, `loop_show "$HOME/x"` | marker made | no marker; prints `~/x` |
| FB1sb | HOME=/a/b: `loop_show /a/bc`, `/a/b`, `/a/b/c`, `/elsewhere` | `/a/bc` printed as `~c` | `/a/bc`; `~`, `~/c`, `/elsewhere` on both |
| FB1v | (Q6) a folder `py$(touch M)` holding a link `python3` to /usr/bin/python3, first on PATH; `./verify.sh --evidence-only --runs <a list with one bad line>` | marker made | no marker; exit 2 with the bad-line message |
| FC2 | Codex `traceprinter_link`: after an honest `make target`, the fake SDP's target `x86_64/usr/bin` a link to a folder outside QNX_TARGET with the same listed bytes; `make image PROFILE=trace` | exit 0, staged, the manifest names the SDP's package | refused with scope 4's traceprinter line; no manifest |
| FC2q | `$QNX_HOST/usr/bin` a link out (same files); `make target` | exit 0 | refused, qcc's line; qcc never ran |
| FC2m | `sdp/host/common/bin` a link out; `make image PROFILE=none` | exit 0 | refused, mkqnximage's line |
| FC2u | units: sdp-tool for each name of 1.4 and sdp-target traceprinter, each with a link below the SDP folder; make-id with the SDP's make reached through one | each passes | each refused, its exact line |
| FC2i | (Q4) a link below the SDP folder that leads to another folder inside it | passes | refused |
| FC2s | control: the whole fake SDP behind a link (T-01e's E1s); `make target`, `make image PROFILE=trace` | passes | passes |
| FE1 | Codex `elf_overflow`: elf-check on entry and vaddr 0xffffffffffffffff, filesz = memsz = 64 | `elf_check ... ok` | the exact line of 1.5 |
| FE1b | units: p_vaddr + p_memsz = 2^64 passes; 2^64 + 1 refused; p_memsz 2^64 - 1 at p_vaddr 1 passes, at 2 refused | the refused cases pass | as listed |
| FE1m | a fake qcc writing Codex's header; `make target` | exit 0, a stamp | refused, no stamp |

**R285's five** (B1p, E1, E1t, KT, E1u) change to the exact lines of 1.6; on 214db3d they pass (their lines are the
same there), and each fails on its mutant (M1-M4, 1.6). **Existing tests that change, with the reason:**
`tests/host/test_t01d_makefile.py` Mx runs `make -p help`, which the block now refuses (P4: no Makefile variable is in
the database then): Mx runs it on a scratch copy of the Makefile without the block (the lines from the block's first
comment line to its last `endif`; the test asserts the copy differs from the Makefile by exactly those lines and that
they are there), so make's database still covers every other line (Q1). `tests/host/test_t01d_build_inputs.py` F2p runs
`make -n help`, which the block now stops before the parse-time `$(shell)` the test is about: it runs `make help`, and
also requires exit 0. B1e, P2, P3 do not change (1.1); make-caller's own flag rule stays exercised by
`test_t01d_units.py` MF and MC, which call make-caller directly (R283 Q1's condition, T-01e lesson). Controls: the T-01d
and T-01e tests (K1-K5 included), FA1k, FB1c, FB1lc, FC2s. Any other change found in the red or green run is stopped on
and named.

## 3. Files this card changes (after the OK)
`Makefile` (1.1, 1.2); `host/build_tools.py` (1.4, 1.5); `host/qemu-run.sh` (row 1); `host/a5-check.sh` (rows 2, 3, 9);
`tools/loop/common.sh`, `tools/loop/review.sh` (rows 5, 4: the bytes of 1.3); `verify.sh` (row 6, Q6);
`docs/build-chain.md`; the four new test files; `tests/host/test_t01d_makefile.py`, `test_t01d_build_inputs.py`,
`test_t01e_build_chain.py`, `test_t01e_paste_sdp.py` (section 2); `tests/host/scratch_repo.py` only if a helper is needed
(named in the red commit, no change to what an existing test sees); `locks/card` (`T-01f`, in the red commit);
`docs/evidence/T-01f/`. **A7:** none is baseline-guarded or a CHECKER_PATHS file (section 0), so the owner's gate at
fbc7860 is expected to exit 0 with no new baseline. A committed diff of `host/a5-check.sh` would quote its home-path
pattern line and fail A5 item 4 on that file (the A5 exemption names a5-check.sh only), so no evidence file holds such a
diff; red and green read 214db3d's copy from git at run time.

## 4. Sequencing (each commit after the full suite, read, then committed by explicit path in a separate step)
1. This plan; hand-off; wait for the lead's ruling.
2. Red commit: `locks/card` = T-01f; the new tests; the changed tests of section 2; `redgreen.sh`, `red_check.py`. Red on
   clean clones of 214db3d and of the red commit (A1), with FB1r's attribution run; the suite on the red tree fails
   exactly the red set, the later tools folders run directly (P-01b lesson).
3. Fix commit: the files of section 3. Green on a clean clone (A2); the full suite; A3, A4, A6; `mutants.py` (1.6); the
   A5 trial on the fake SDP. The owner checks the two tools/loop hashes before the next `!` (1.3).
4. Evidence commit with `stop-a5.md`, `a5.sh`, `a5_check.py`; hand-off; the lead reads them before the owner's A5 and A7.
5. After A5: `a5/` copied with the home folder as `~`, `report.md` (A8); hand-off.

## 5. A5: the owner's commands (the Ubuntu terminal app, repository root, a clean tree, at the evidence commit)
```
git status --porcelain
. ~/qnx800/qnxsdp-env.sh
bash docs/evidence/T-01f/a5.sh <fix commit>
```
`a5.sh` is T-01e's approved a5.sh with START = 214db3d and these steps (Q9 for those marked): refuse unless QNX_HOST and
QNX_TARGET are set, no GIT_* variable is set (`compgen -e`), the tree is clean and `build/t01f/a5/` is absent; two local
clones, `start/` (214db3d) and `green/` (the fix); `make target` in start/; in green/ `make target`, `make image
PROFILE=none`, `make image PROFILE=trace`, (Q9) `make deploy PROFILE=none`, stdin /dev/null; (Q9) in green/, `make -i
target` with the make on PATH (the SDP's 4.4.1) and with /usr/bin/make (4.3): each exit 2 with the -i line and the
stamp's SHA-256 unchanged; (Q9) `make ktrace-decode RUN_DIR=<a committed traced lab run, named in stop-a5.md>` with the
SDP's host traceprinter: exit 0, decode.txt's `traceprinter_sha256` the real file's; the stamps and manifests copied;
each program's `.text`, `.rodata` and `.data` compared with T-01c's `a2_sections.sh` and the SDP's ntox86_64-objcopy.
`a5_check.py` prints one line per condition, each a FAIL when its evidence is missing, then `a5=PASS` or `a5=FAIL`:
every honest command exit 0; the trace manifest names the real traceprinter (package
`com.qnx.qnx800.target.microkernel.tools 0.1.0.00132T202605281115L`, SHA-256 `b0da37a4…`) on one `stage/bin/traceprinter`
line; green's `program_sha256` lines equal its files; the three sections equal for every program; the refusals as
listed. No QEMU, no network; it writes under `build/t01f/a5/` only, the home folder as `~` by a `python3 -I` step.

## 6. Acceptance mapping
A1 redgreen.sh and red_check.py (section 2). A2 the green clone, `make host-test`, `make hero-test` (the tools/loop
tests run inside host-test). A3 test_t01d_makefile's M still lists the seven inputs (every new name is an `override`).
A4 `python3 -I -B host/freeze_check.py . T-01f` prints `checker_v7_changed_files=0`. A5 section 5. A6 `git show
--name-only` of each builder commit. A7 the owner runs WORKFLOW's gate command with `B=fbc7860`. A8 report.md.

## 7. Not covered, and stated limits
- R286's limits C1, D1 (a concurrent writer of the SDP or `build/`) and C3 (the SDP's headers and libraries): stated in
  docs/build-chain.md (1.7), not changed.
- `-p` prints make's database, the environment's values included, before the block stops make (P4).
- A future make that records `--eval` under another internal name, or adds an option letter, passes the block; make-caller
  still refuses it in the recipe, and i, n, q, t stay refused at parse time.
- Under 4.4.1, the environment's `MAKEFLAGS=-f FILE` makes make read FILE instead of the Makefile (T-01d's limit).
- Rows 7, 8 and 10 of 1.3 (values restricted by construction, a system file, a pattern meeting only its own id).
- An odd-named GIT_ variable passes through bash to git unchanged (G1); it is not program text.
- `host/hero_page.py`: `<!--` is not escaped in the page's JSON; an HTML parser treats `<!--<script` inside a script
  element specially, which could break the page (not run code). From reading only, UNVERIFIED; not this card's file.

## 8. Questions for the lead (each with my recommendation; I go ahead only after the OK)
- **Q1** The block at the top of the Makefile (nothing of it runs first) and Mx on a copy without the block; or the block
  at the end, with MAKEFLAGS read at the top, so Mx keeps the real Makefile and accepts exit 2 with the -p line (P4: the
  database then holds every variable). Recommend the top.
- **Q2** `-p`'s database print before the stop is a stated limit (nothing in the Makefile can stop it). Recommend yes.
- **Q3** make-caller first in all 24 recipes, the inside-sandbox targets included, with the structural test FA2s.
  Recommend yes.
- **Q4** Scope 4's rule as 1.4 states it (the real path equals the SDP folder's real path plus the descriptor path: no
  link below the SDP folder), for every tool sdp-tool checks and both traceprinters, stricter than "under QNX_HOST's real
  path"; the real SDP passes (S1-S11). Recommend yes; otherwise "under QNX_HOST's real path, mkqnximage under the SDP
  folder's".
- **Q5** Patterns: fix row 9 (`-wF`, FB1w); leave row 10 and row 7 listed and unchanged (no red test can exist).
  Recommend yes.
- **Q6** Row 6 (verify.sh 117, an outside value as bash program text) is fixed in this card with `%q` and FB1v, although
  verify.sh is not in R287's file list. Recommend yes (stricter, tested).
- **Q7** The loop tests go in a new `docs/evidence/T-01f/tools/test_t01f_loop.py` (host-test runs every
  docs/evidence/*/tools); the P-01 files stay unchanged, and the new tests build their own environment rather than
  loopkit's clean_env (which copies the session's). Recommend yes.
- **Q8** E1's edge: a range ending exactly at 2^64 passes (the card's "exceeds"). Recommend as the card says.
- **Q9** A5 adds `make deploy PROFILE=none` (sub-makes through the block under 4.4.1), the `-i` refusal on both real
  makes, and `make ktrace-decode` on a committed traced run (scope 4's rule on the real host traceprinter). Recommend
  yes.
- **Q10** Row 8 (`. /etc/os-release` in qemu-run.sh) stays: a root-owned system file, trusted as the system's programs
  are. Recommend yes; reading it as data is a small change if the lead wants it.
- **Q11** Rows 1 and 2 use a literal `python3 -I -c` in each script rather than a new build_tools.py subcommand, so the
  scratch copies that tests make of qemu-run.sh and the loop tools need no new file. Recommend yes.
- **Q12** The block's messages use make-caller's words ("the make flag -X is refused: it ..."), so B1e, P2 and P3 stay
  unchanged. Recommend yes.
- **Q13** loop_show shows `~` only for the home folder or a path below it (FB1sb), a change in what it prints for a path
  that merely starts with HOME's text. Recommend yes.

## 9. UNVERIFIED (not run or not checked)
- The design on the real SDP (A5 is the owner's); the block inside the repository's Makefile under 4.4.1 (the trial used
  a trial makefile; the suite runs 4.3).
- The red results of section 2, except: FB1s and the loop_show change were tried on copies under `build/` (section 11),
  and Codex's results for FA1, FA2, FA2i, FB1, FC2, FE1.
- `make qemu` with the real QEMU (fake runner only); hero_page's `<!--` reading; the session's effort setting.

## 10. Mistakes this round
- My own first command of this card's work used the form the card fixes: `ls -l ... | sed "s#$HOME#~#g"` (HOME as sed
  program text) to print two paths. It ran with my own HOME and made nothing else; caught on rereading. Later commands
  use `grep -F`, Python or bash expansions.
- The block's first trial refused every honest call (16 wrong of 76): `$(foreach)` joins empty results with spaces, so
  the list of refused letters was never empty; `$(strip)` fixed it. The second trial missed `--eval` (6 wrong): the raw
  MAKEFLAGS holds a reference, not the text (P6); the rule now looks for that name. block-trial.txt is the third run
  (0 wrong); the earlier outputs were overwritten.
- make_probe.py's first runs read "the recipe ran" as "RAN-ALL is in the output", which `-p`'s database also holds;
  it now requires a line of its own. make-probe.txt is the final run.

## 11. The commands behind section 0 (repository root, sandbox, QNX_HOST unset)
- `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C timeout 600 python3 -I -B docs/evidence/T-01f/make_probe.py >
  build/t01f/make-probe.txt 2>&1` (exit 0), copied as make-probe.txt; `grep -c -F "$HOME"` on it: 0.
- The same with `block_trial.py` > `build/t01f/block-trial.txt` (exit 0; `block_trial: 76 case(s), 0 wrong`), and with
  `facts.py` > `build/t01f/facts.txt` (exit 0); both copied.
- G1, in a fresh folder under build/t01f/: `env -i PATH=/usr/bin:/bin 'GIT_X$(touch${IFS}compgen-marker)=1' 'GIT_Y*=1'
  GIT_PLAIN=1 /bin/bash --norc -c 'compgen -e | /usr/bin/grep "^GIT_"'` printed `GIT_PLAIN` only; `ls` showed no marker.
- The variable names of 1.2: `compgen -e | grep -E '^(LD_PRELOAD|LD_AUDIT|LD_LIBRARY_PATH|MAKEFILES|MAKEFLAGS|
  GNUMAKEFLAGS|MAKELEVEL|QNX_HOST|QNX_TARGET|CRASHLAB_.*|BASH_ENV|ENV|SHELLOPTS)$'` printed nothing (rc=1);
  `compgen -e | grep '^GIT_' | grep -vE '^GIT_[A-Za-z0-9_]+$'` printed nothing.
- The sweep: `grep -nE '\bsed\b[^|;]*"[^"]*\$'`, the same for awk and gawk, `python3? ... -c "`, `\beval\b|\b(ba)?sh -c\b`
  over host/qemu-run.sh, host/a5-check.sh, verify.sh and the tools/loop shell files; `grep -nE '\b(sed|awk|grep|python3?
  |bash|sh|eval|source|\.) '` with an expansion over the other loop scripts; the Makefile for sed, awk and grep with a
  double-quoted program; host/*.py and tools/loop/*.py for `shell=True|os\.system|os\.popen|\beval\(|\bexec\(`, `-c`
  arguments, regular expressions built from a variable, and every `subprocess.` call (12, all argv lists).
- The loop drafts, in `build/t01f/draft/tools/loop/` (copies of 214db3d's files, edited): `bash -n` on both; with
  HOME `/h#b#;e touch <marker>;s#c`, 214db3d's common.sh made the marker and the draft did not; loop_show's outputs as
  FB1sb lists; the review.sh step on sample files (HOME with a final `/`, HOME holding the sed command, HOME=/); `diff -u`
  of each draft against the committed file is loop-proposal.diff, which `patch -p3 --dry-run` applies to 214db3d's
  copies; `sha256sum` of the drafts gives 1.3's two lines.
- A4: `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C python3 -I -B host/freeze_check.py . T-01f` (exit 0).
- The suite: `make host-test`, then `make hero-test` (`suite-plan-host.txt`, `suite-plan-hero.txt`).
