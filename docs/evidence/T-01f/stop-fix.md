# T-01f stop before the fix commit: one existing test meets E1's new rule first (T-01e's E2u wrap case)

Card `docs/tasks/T-01f.md` (R287; plan accepted by R288 at d668e67). NEXT 30 (next.sh: number 30, sha256
`bd84dcfe9ca3c2a965a37b5def235021158a18c409bf4cd0ce2da1a9ee30c8be`, print 4 of 12 on 2026-11-25). Builder: Opus 5.5
(`claude-opus-5-5`); effort xhigh per NEXT 30 (not readable from inside the session: UNVERIFIED). The same session as
the plan; **compaction: none**. Start commit **214db3d**; plan **48d8ac3**; R288 **d668e67** (the lead's); red
**a5b893a**; this file's commit holds evidence only. **The fixes are not committed:** the nine changed files are in the
working tree, shown in `fix-proposal.diff` (against a5b893a). Nothing is pushed. No QEMU, no network. Every probe,
test and suite run here ran with an environment built for it (`env -i` plus named variables: PATH, HOME, LC_ALL,
TMPDIR, and the test's own); no command printed the environment.

**Why this stop:** the accepted plan, section 2: "Any other change found in the red or green run is stopped on and
named." The fixed tree's suite failed one existing test that no part of the plan named (section 2 here).

## 0. The owner's check before any `!` (the Ubuntu terminal app, repository root)
The working tree holds the two changed tools/loop files, uncommitted; `! tools/loop/handoff.sh` sources the working
tree's `tools/loop/common.sh`. So before the hand-off below:
```
sha256sum tools/loop/common.sh tools/loop/review.sh
```
must print exactly (R288's approved bytes, plan 1.3):
```
50ead59efc50e09405aab1f72d015eacf68c6d21ae7fe0ebdd0b2358f6609a94  tools/loop/common.sh
d4fc150be45798c426369affebad8d1663d0053aec13f13c9defbf877a742a05  tools/loop/review.sh
```
The builder's sandbox printed these two lines (section 6). If either differs, do not type the `!`; tell the lead.

## 1. Results so far (the command of each is in section 6; every output is in this folder)
| Step | Exit | Result |
|---|---|---|
| A1 red, clean clone of 214db3d (`redgreen.sh red-214db3d 214db3d` + the 8 test files) | 1 | `red_check: 0 wrong` (`red-check-214db3d.txt`): 32 red for their named reasons, the 10 named controls and the 65 other tests of the changed files pass; 107 run = unittest's Ran totals. In a5b893a |
| A1 red, clean clone of the red commit a5b893a, each file "as committed at a5b893a" | 1 | `red_check: 0 wrong` (`red-check-a5b893a.txt`): the same 32 red, 75 controls, 107 run |
| FB1r attribution (`fb1r_attribution.sh`): 214db3d's review.sh with the approved common.sh | 0 | FB1r FAILs `HOME's text ran as code in review.sh (marker made; exit 0)`: review.sh 138 alone runs HOME as code. In a5b893a |
| The red tree's suite (a5b893a's tree) | 2 | host-test 1559 run, 70 failure blocks, all in the 29 red tests of tests/host; tools folders run directly: T-01f/tools 3 red, the other six PASS; hero-test 56 PASS (`suite-red.txt`). In a5b893a |
| The fixed tree's suite (the fixes, before the change of section 2) | 2 | host-test 1559 run, **1 failure: T-01e's E2u**, case "an entry that is inside only if e_entry - p_vaddr wraps"; every other test passes, the 35 T-01f tests included; tools folders run directly: all seven PASS (P-01's loop tests on the new common.sh and review.sh among them); hero-test 56 PASS (`suite-fix.txt`). `make host-test` and `make hero-test` ran inside the builder's sandbox with make-caller as their first command (R288 Q3) |
| The ten recipes that gain make-caller, each run once by an honest caller (`honest_recipes.py`) | 0 | `honest_recipes: PASS`: help, check-prereqs, card-check, qemu (the fake runner reached once), matrix-judge (its own "no run folder" refusal), host-test, hero-test, a5-check, a6-check (reached its python3 step), clean; make-caller refused none (`honest-recipes.txt`) |
| E2u's cases on the fix and on a mutant without `p_vaddr <= e_entry` (`e2u_mutant.py`) | 0 | the fix refuses all six refused cases (the wrap case by E1's line) and passes the four accepted ones; the mutant passes "an entry inside a non-exec PT_LOAD only" (`e2u-mutant.txt`) |
| The proposal tree's suite (the fixes and the change of section 2) | 0 | host-test **1560 run, PASS** (the 1559 and the new E2u test), its seven tools folders PASS (56, 35, 31, 62, 3, 42, 7); hero-test **56 PASS** (`suite-proposal.txt`) |
| The two tools/loop files in the working tree | - | `sha256sum`: the approved values of section 0 |

## 2. The stop: T-01e's E2u case "an entry that is inside only if e_entry - p_vaddr wraps"
- **What failed:** `tests/host/test_t01e_units.py`, `E2u.test_e2u_an_entry_outside_the_file_bytes_of_an_exec_load_is_refused`,
  subTest `case='an entry that is inside only if e_entry - p_vaddr wraps'`: `E2u: elf_problem did not refuse the
  entry point of an entry that is inside only if e_entry - p_vaddr wraps (it said 'PT_LOAD 1: p_vaddr
  0xfffffffffffffffc + p_memsz 8 passes the end of the 64-bit address space')`. The header is still refused, by E1's new
  rule (scope 5), which comes first for that PT_LOAD; the test requires the entry rule's words.
- **Why no other header can take its place:** the case was written (T-01e) to show the entry rule does not let a
  wrapping `e_entry - p_vaddr` put an entry below `p_vaddr` into the file bytes. Under E1 every PT_LOAD has `p_vaddr +
  p_memsz <= 2^64` and `p_filesz <= p_memsz`. For `e_entry < p_vaddr`, a wrapping subtraction gives `e_entry + 2^64 -
  p_vaddr >= 2^64 - p_vaddr >= p_memsz >= p_filesz`, never inside. So once E1 holds, no header can make the wrap
  matter, and the case cannot be rebuilt to reach the entry rule.
- **The entry rule's lower bound stays exercised:** E2u's case "an entry inside a non-exec PT_LOAD only" (e_entry 0x10,
  the exec PT_LOAD at 0x10000) is refused by `p_vaddr <= e_entry`; on a mutant that drops that condition it passes
  (`e2u-mutant.txt`, CLAUDE.md T-01e lesson: a check that a new refusal hides keeps a test of its own, shown failing on
  a mutant).
- **The proposal (in the working tree, uncommitted; the last part of `fix-proposal.diff`):** the case leaves
  `REFUSED_ENTRIES` and becomes `WRAP_CASE`, with a new test `test_e2u_the_wrap_case_meets_e1s_rule` that requires
  elf_problem's exact line `PT_LOAD 1: p_vaddr 0xfffffffffffffffc + p_memsz 8 passes the end of the 64-bit address
  space`; the comment above it gives the reason. The other E2u cases are unchanged. On 214db3d the new test fails (no
  E1 rule there): it is a changed test, red for that reason, green on the fix.

## 3. Notes and deviations so far (for the lead; nothing here changes a ruled point)
- **The block's end line.** The Makefile's block is plan 1.1's text plus one comment line after its last `endif`,
  `# (end of T-01f's parse-time block)`, which Mx uses to cut the block from its scratch copy (first line: the block's
  first comment line). Mx runs `make -p -n help` on that copy, not `make -p help`: help's recipe now starts with
  make-caller, which refuses `-p` in the recipe; `-n` prints the recipe instead of running it, and the database is the
  same.
- **The evidence scripts.** T-01e's `redgreen.sh` and `a3.sh` (and T-01d's) put the checkout's path into sed program
  text (`sed -e "s#$ROOT#<repo>#g"`), the form this card removes; they are committed records of closed cards and are
  not changed (R201). T-01f's own `redgreen.sh` and `fb1r_attribution.sh` write paths as data (python3 -I), give the
  tests HOME and TMPDIR in a `mktemp -d` folder outside the repository (T-04g lesson), and run unittest with `-W
  ignore::ResourceWarning` (test_qemu_run's Scratch leaves files open, and the warnings split the result lines: found
  in the first try, section 5).
- **E1u's helper.** `image_refused()` in test_t01e_paste_sdp.py now returns its output, so E1u checks the same run's
  exact line (no second make run).
- **A5's decode run** (Q9): `docs/evidence/T-03b/runs/lab-20261115T163055Z`, a committed traced lab run (2 rows with
  `match=yes`, 11.2 MB of .kev, `overall=OK`, COMPLETE). The real host traceprinter's SHA-256 is `dfbda585…` (read in
  the sandbox; the owner's a5.sh records it again).

## 4. After the ruling (plan section 4, steps 3-4)
The fix commit (the nine files of `fix-proposal.diff`, the E2u change as ruled) after its suite, read, committed by
path in a separate step; green on its clean clone (A2); A3, A4, A6; `mutants.py` (R285's five on M1-M4); the A5 trial;
then `stop-a5.md` with `a5.sh`, `a5_check.py` and the owner's A5 and A7 commands, the tools/loop check first.

## 5. Questions for the lead (each with my recommendation)
- **Q1** The E2u change of section 2 (the wrap case now expects E1's exact line, with the reason in its comment; the
  entry rule's lower bound shown exercised by another case and a mutant). Recommend yes.
- **Q2** Then the fix commit holds exactly the nine files of `fix-proposal.diff` (the two tools/loop files as approved).
  Recommend yes.

**Mistakes this round:** (1) twice a `cd` inside a `{ ...; }` group moved the shell before a later relative `cp`, so a
summary file was not copied; caught by the error, copied in a second command (nothing lost). (2) The first quick try of
the new tests, outside redgreen, read FB1 and FB1c as not run: ResourceWarnings had split their result lines; redgreen
gained `-W ignore::ResourceWarning` before the formal runs. (3) The A5 trial's draft held a fake traceprinter whose
shell quotes Python's string syntax swallowed (`in='' out=''` read as `in= out=`); caught on reading, rewritten as a
raw string before any run.

## 6. Commands (repository root, the builder's sandbox, QNX_HOST unset)
- `bash docs/evidence/T-01f/redgreen.sh red-214db3d 214db3d <the 8 files>`, then `red_check.py` on its run.txt; the
  same with `red-a5b893a a5b893a` (the files: tests/host/test_t01f_build_chain.py, test_t01f_units.py,
  test_t01f_scrub.py, docs/evidence/T-01f/tools/test_t01f_loop.py, tests/host/test_t01d_makefile.py,
  test_t01d_build_inputs.py, test_t01e_build_chain.py, test_t01e_paste_sdp.py).
- `bash docs/evidence/T-01f/fb1r_attribution.sh`.
- The suites: `timeout --kill-after=60 3000 make host-test`; each `docs/evidence/*/tools` folder by `timeout 900
  python3 -I tests/host/run.py <dir> "host-test (<dir>)"`; `timeout --kill-after=30 600 make hero-test`; the home folder
  written as `~` in the copies (python3 -I, as data).
- `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C TMPDIR="$TMPDIR" python3 -I -B docs/evidence/T-01f/honest_recipes.py`;
  `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C python3 -I -B docs/evidence/T-01f/e2u_mutant.py`.
- `git diff a5b893a -- <the files>` and, for host/a5-check.sh, `diff -U0` against a5b893a's copy (no hunk heading, so
  the diff never quotes its home-path pattern line): `fix-proposal.diff`; `patch -p1 --dry-run` applies it to a5b893a's
  files; A5's four searches on it find nothing.
- `sha256sum tools/loop/common.sh tools/loop/review.sh` (section 0's two lines).
