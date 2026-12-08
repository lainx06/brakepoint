# T-12 step 1: the rules document of checker-v8-pre (NEXT 108 item 2; R385 item 1; plan section 8 step 1)
Card `docs/tasks/T-12.md` with R384 and R385. NEXT 108 is `next-108.txt` (sha256 `3d993be71f54...`, the value next.sh
printed; the terminal had shown `stop-<step>.md` with its angle brackets escaped, and the file holds them as `<`
and `>`, which gives the printed hash). Builder: Opus 5.5 / xhigh, the session that wrote the plan (one automatic
compaction, before the plan).

## What this step adds
- `docs/checker-rules-v8.md`: the rule text of checker-v8-pre, written before any v8 code (R385 item 1). K1 (D2.2),
  K7 (D2.3), K2 (D2.4 with D1.6), K3 (D2.5), K4 (D2.6, D2.7, D1.7), the precedence of D2.1 (steps 3, 4 and 7 marked
  T-12b's), the after-the-end table (D2.10), the margins (D2.11), the section forms (R384 item 5), the gates' v8
  additions (R384 items 6 and 7, R352 E1, R363), and R385's readings (items 4-16). checker-v7's text is kept where the
  spec keeps it: 13 blocks of `docs/checker-rules.md`, word for word.
- `checker8/thresholds.json` (R385 item 12): checker-v7's file with its seven values unchanged (`card`,
  `rules_document` and `about` changed) and three K4 entries: `k4_a_max_ticks` 27 (R385 item 6),
  `k4_djob_brake_divisor` 2 (R255 on D2.7), `k4_controller_priority` 30 (R385 item 9); each input quotes its document.
- `tests/host/test_t12_thresholds.py`: the copy of `tests/host/test_checker_thresholds.py` for that file and document
  (R385 item 12), changed by exact replacements only (file names, the expected set and values, the messages that
  name the document).
- `tests/host/test_t12_rules_doc.py`: A2 run in the suite, red on a changed copy; the kept blocks word for word, red
  on a changed word; the sentences that `test_t03c_docs.py` and `test_t04b_matrix_source.py` pin in checker-v7's
  document, checked in the copy where v8 keeps them (the one not kept is named in the test, with its reason).
- `docs/evidence/T-12/a2_rules.py` (A2) and `step1_record.sh` (the records below).

## Commands and results
| Command | Result (record) |
|---|---|
| `timeout 600 bash --norc docs/evidence/T-12/step1_record.sh` | red: the two test files on HEAD `edc15d4` exported, `FAILED (failures=1, errors=45)`, exit 1, the document and the thresholds file absent (`step1/red.txt`); green: the same 48 tests in the working tree, `OK`, exit 0 (`step1/green.txt`) |
| `python3 -I -B docs/evidence/T-12/a2_rules.py` (in the script) | `A2=PASS`, 8 items, `long_lines=0`, `claim_words=0`; on a missing document `A2=FAIL (cannot read ...)` (`step1/a2-rules.txt`) |
| `python3 -I -B docs/evidence/T-12/a2_rules.py --red` (in the script) | `A2_RED=PASS (7 of 7 copies fail for their own reason)` (`step1/a2-red.txt`) |
| `bash --norc docs/evidence/T-11b/gate.sh "$TMPDIR/t12-gate-step1"` (a try, not A9's record) | `baseline gate: PASS`, exit 0 (on HEAD `edc15d4` in a snapshot) |

A2's own red run found a weakness in a first version of A2: a second spec section was found by `D2.7 (a)` alone, which
the K4 section holds twice, so removing one citation went unseen. A2 now needs each section cited with its ruling
(`D2.n (a), ruled by R...`), and the copy that removes it fails (`a2-red.txt`, `k4-second-section-missing`).

Four lines of checker-v7's kept text are over 120 characters (`docs/checker-rules.md:33`, `:356`, `:358`, `:387`), which
A2 refuses; the copy wraps them, so a kept block is checked word for word with line breaks allowed to differ (as
`test_t03c_docs.py`'s `unwrap` reads the document).

## Where the document goes beyond the plan's or R385's words (for the lead; none changes a 1D value)
1. **K2's rounding allowance** `ρ_j` (2 um). R385 item 15 asks that the sweep never give a larger `gap_k` than the
   exact motion, and gives the rotation bound, zero at w = 0. On a step whose heading is not a multiple of a quarter
   turn, the plant's own step (`tdiv` on each axis) can lie up to 1 um per axis off the straight piece even at w = 0,
   so the piece alone could miss a person the plant's motion grazes by under 1.5 um. `δ_j = β_j + ρ_j`: `β_j` is
   R385's rotation bound (zero at w = 0); `ρ_j` is 2 um on a step with w != 0 or a heading that is not a quarter
   turn, else 0. It is 0 on every 1D step (heading 0), so every 1D value is checker-v7's; in 2D it can only make
   `gap_k` smaller (stricter, CLAUDE.md "Honesty"). The geometry tests of step 4 compare the construction with an
   exact subdivided sweep and will show whether 2 um is enough.
2. **K2 with `v_k < 0`.** The plan's section 4 said "the path is the forward ray from the tick's pose". With R385 item
   15's one-sided condition, a robot that reverses while turning can sweep a person beside it, which that ray would
   miss. The document keeps the yaw braking: speed 0 (`max(v_k, 0)`, as in 1D), the yaw braking pieces, then the
   ray. With `w_k = 0` this is the plan's ray, and in 1D `p - x_k`.
3. **Margins on a FAIL** (D2.11: "beside its verdict"): K1 and K7 give 0 mm, K2 its negative `gap - d_required`, K3
   the difference when the robot stood still by the end (else "not applicable"), K4 "not applicable: no job point".
4. **K4's FAIL report** when more than one of D2.6's three kinds holds: all are given, the first in the spec's order
   heading the sentence; "never at task speed" is read over the judged span of D2.10 (so a robot that reached task
   speed only after its job point is reported as never at task speed by that tick).
5. **K4's rule inputs:** a fixture that declares F6, F7 above 30 or F8 needs exactly one FAULT line of it at the
   fixture's tick, else INCONCLUSIVE (checker-v7's "a line that should be there and is not gives INCONCLUSIVE").
6. **The row gate's v8 additions** name form checks from `docs/trace-format.md` (LAUNCH once and its `plant=` the
   SCENARIO's; TRACE field counts; a CONTACT line's pose equal to its tick's TRACE pose; `scan` CLIENT lines only in
   2D; REJECT lines at most `reject_total`). Step 2 codes them, red first.
7. **The thresholds file and its test copy are in step 1**, beside the document whose table they check (plan section
   8 put the document in step 1 and Q-T1 gave no step).

## Not run, or UNVERIFIED
- No v8 code exists: every rule above is text. The suite before this commit: `suite-step1.txt`.
- That 2 um covers the plant's rounding (item 1): step 4's tests.
