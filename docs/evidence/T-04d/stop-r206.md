# T-04d stop: R206's decoder fix (and R204), red then green; the trial re-decoded; the owner's LAB_FREEZE 3 step

Builder: Opus 5.5 / xhigh. Nothing is pushed, tagged, baselined or frozen. No QEMU and no QNX tool ran; the
re-decode reads the owner's traceprinter output of the committed `.kev` files.

## Commits
| Commit | What |
|---|---|
| `bc432c2` | the fix: `host/ktrace.py`, `host/run_report.py`, `docs/trace-format.md`; `tests/host/test_t04d_r206.py` (new, from the trial's real lines); `tests/host/test_t04d_r166_decoder.py` (R206: the real printed form); the trial re-decoded (`trial/lab-20261119T153608Z/timeline/`); `redgreen_r206.py`, `mutants_r206.py` |
| this commit | `redgreen-r206.txt`, `mutants-r206.txt`, `freeze-steps.md`, `freeze-trial.sh`, `freeze-rehearsal.txt`, this file |

Each commit came after `make host-test` and `make hero-test` passed and their output was read (host-test 1368, T-04b
tools 42, T-04d tools 7, hero-test 56; 0 failed, 0 skipped).

## What changed (R206, R204)
- **Exactly the two printed forms.** `host/ktrace.py` reads a user event only in the two forms traceprinter 1.02 printed
  in the trial; I checked all 1 405 of the trial's user-event lines against this rule.
  - The class is `USREVENT` padded to 16 columns, then the event field `EVENT:<n>`.
  - Form A: `, d0:0x<8 hex> d1:0x<8 hex>`, with the comma in column 18 of the event field.
  - Form B: `STR:"<text>", d0:... d1:...`, from column 19.
  - The padding must be the printed one for the event number's width.
- **The STR check is mandatory.** Form B's text must equal d0's own bytes (little endian, up to the first NUL). Form A is
  accepted only where those bytes are not printable, so a line is valid only if traceprinter would have printed exactly
  it.
- **Everything else refuses the text:**
  - a d0 with no NUL byte in its own four bytes (never seen; its form is not known);
  - the SAT guide's unpadded form, which milestone 1 read;
  - a string event, which milestone 1 read too;
  - any other padding, a trailing space, short hex.
- **Who made a marker.** No pid or tid is printed, so the thread is inferred: the thread last seen running on the
  marker's CPU before it. With none, the marker check is INCONCLUSIVE. A wrong inferred thread still makes it DISAGREE.
  The report's marker lines say the thread is inferred, and why.
- **R204.**
  - A trace the decoder refuses gets markers NOT RUN.
  - The run report writes "Kernel facts: INCONCLUSIVE; marker check not run (<why>)." for such a row.
  - For a run after R166, the report counts the traced rows by marker result (AGREE, DISAGREE, INCONCLUSIVE, not run).
- **`docs/trace-format.md`**, "Markers": a new part, "How traceprinter 1.02 prints them", and the inference.

## Red then green: `redgreen-r206.txt`
`python3 -I -B docs/evidence/T-04d/redgreen_r206.py bc432c2` -> exit 0, 34 CHECK PASS, 0 CHECK FAIL, on its first run.
Two clean clones: `2b8f614`, the decoder of milestone 1 (the lead's R206 commit), with the new tests and the trial's
re-decoded timeline copied in; and `bc432c2`. Of the 15 tests of `test_t04d_r206.py`:
- **3 red on old for R206's own reason:**
  - every one of the 17 real lines is refused ("a USREVENT line in no form this program reads");
  - the trial's two committed traces are refused, so they are not COMPLETE and have no AGREE;
  - the guide's form and a string event are accepted.
- **8 refused on both sides:** on old with its own message, on new with R206's reason. They are a STR text that is not
  d0's bytes; a STR text for a d0 that is not printable; no STR for a d0 that is printable; one space more or less before
  the comma, and before STR; a d0 with no NUL byte; the class padded otherwise; a trailing space or short hex.
- **2 R204/R206 behaviours that fail on old**, which needs the real lines read first: a marker with no running thread
  before it on its CPU gives INCONCLUSIVE; a refused trace gives "marker check not run", counted.
- **2 guards** pass on both: the made-up traces' line writer reproduces the 17 real lines exactly; the filtered texts
  are the ones their records name.
- **On new:** all 15 pass, and so do `test_t04d_r166_decoder.py` (21), `test_t04d_r167.py` (13) and `test_ktrace.py`
  (32).

## One mutant per condition: `mutants-r206.txt`
`python3 -I -B docs/evidence/T-04d/mutants_r206.py bc432c2` -> exit 0, 24 CHECK PASS, 0 FAIL, **12 of 12 caught**. Each
named test first passes on the unchanged clone. The conditions:
- the padding;
- the STR text equals d0's bytes;
- form A only where the bytes are not printable;
- no NUL refuses;
- the class padded to 16 exactly;
- printable is 0x20 .. 0x7e;
- little endian;
- no inferred thread gives INCONCLUSIVE;
- the stated inference;
- a refused trace gives NOT RUN;
- the report's "marker check not run";
- the not-run rows are counted.

## The trial re-decoded with the fixed decoder (no new QEMU run)
- **The commands:**
  - `python3 -I -B host/ktrace.py filter docs/evidence/T-04d/runs/lab-20261119T153608Z --row <C6|C7> --text
    build/ktrace/lab-20261119T153608Z/<row>.txt --decode docs/evidence/T-04d/trial/lab-20261119T153608Z/decode.txt
    --out .../timeline/<row>.filtered.txt --record .../timeline/<row>.filter.txt`;
  - then `ktrace.py check ... --verdict .../verdicts/<row>.json --out .../timeline`;
  - each exit 0.
- **The chain:** each row's committed `.kev` SHA-256 is the one `ktrace.txt` and `decode.txt` record; the decoded text's
  SHA-256 is the one `decode.txt` records as decoded twice and identical; and the filter record names that text and the
  filtered text.
- **C6:** `trace: COMPLETE` (buffers 1..197 and 1..181); `markers: AGREE` (701 cycle marks, 1 fault mark: F1 at cycle
  300; 0 with no inferred thread); `crosscheck: AGREE`; A2 PASS; A4 PASS no_block.
- **C7:** `trace: COMPLETE` (buffers 1..183 and 1..188); `markers: AGREE` (701 cycle marks, 2 fault marks: F5 at 0, F1
  at 300); `crosscheck: AGREE`; A2 PASS; A4 PASS block_covers_break. The control thread's 53-byte write waits from cycle
  507 to 515 in the kernel trace (simd: 507 to 515), covering the checker's K2 first break at 511.
- **The measured cost (R206, as a fact):** from a cycle's timer pulse to simd's re-arm, a median of 21 532 ns (C6) and
  22 359 ns (C7). Earlier traced rows measured 16 268 to 18 287 ns. This is one run, in emulation; the controlled
  measurement is R176's.

## The owner's LAB_FREEZE 3 step: `freeze-steps.md`
- **The step:** in a plain shell at the repository root, on a clean tree, run the one code block in `freeze-steps.md`. It
  writes `docs/evidence/T-04d/lab-freeze.txt` naming the current commit, commits it, and runs `host/freeze_check.py . T-04d`.
- **Expected:** `lab_freeze=<that commit>`, `lab_freeze_changed_files=0`,
  `checker_v7=d416d11eb5cc2b6a2f17625928207ded5acaa909`, `checker_v7_changed_files=0`, `exit=0`, and no `changed` line.
- **What the frozen paths will hold:** this commit adds files under `docs/evidence/T-04d/` only. `git diff --quiet bc432c2
  -- <freeze_check's LAB_PATHS>` exits 0, so the frozen files are `bc432c2`'s.
- **The rehearsal:** `bash docs/evidence/T-04d/freeze-trial.sh bc432c2` -> exit 0, 11 CHECK PASS, 0 FAIL
  (`freeze-rehearsal.txt`). It ran the block as written in a `mktemp -d` clone at `bc432c2`, in a plain shell, so the
  printed paths say `<mktemp -d>`.
- **After the step:** I write and commit scope 2's pre-run record (the four runs, each once, with the PC idle, and the
  decodes), then stop with the owner's commands.

## UNVERIFIED (not run or not checked)
- **Other event numbers:** their padding. Only events 1000 and 1001 were printed in the trial. The rule (the event field
  padded to 18 or 19 columns) is inferred from that, and an unexpected width is refused, never read wrongly.
- **Other forms:** a real user string event's form, and a d0 with no NUL byte. Neither was seen; both are refused.
- **Markers from another process:** none were in the trial. The check for them was tested on made-up lines only.
- **The C6 cross-CPU thread-state refusal:** it did not recur in the trial. It may in scope 2's runs; R204 covers that
  row.

## Mistakes this round
- **The first edit script for the decoder test** stopped at its first replacement: I assumed the docstring's line breaks.
  It writes all or nothing, so nothing had changed. I re-read the file and applied the edits.
- **My first try at writing the mutant list** nested triple quotes inside triple quotes and did not run. I wrote the file
  directly.

## Lessons for CLAUDE.md (owner applies)
- A parser for another tool's output is written from that tool's real output, captured in a trial before the freeze.
  Documentation examples are not enough: the SAT guide's form was not what traceprinter 1.02 prints.

## The owner's first step
`docs/evidence/T-04d/freeze-steps.md`: the one code block, in a plain shell at the repository root, on a clean tree.
Send back its printed lines and the new commit's hash.
