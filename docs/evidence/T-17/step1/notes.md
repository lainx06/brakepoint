# T-17 plan step 1 (NEXT 92 item 2; plan section 8 step 1; R362 item 11): the ruled document additions

Branch `plant-2d` at `875c92c` (the owner's R362 commit); `master` is `2ac2596`.

**What changed.** `docs/scenario-format.md` gains section 7.1's 70 lines after its line 237 (the end of the F8
paragraph of "Keys new in v5"); `docs/trace-format.md` gains section 7.2's 75 lines after its last line (576), the new
section "The 2D form". Lines are only added (`doc-numstat.txt`: 70 0 and 75 0 against `44774f6`, the card's commit).
The text was not typed: `a2_docs.py --apply` copied it from `docs/evidence/T-17/plan.md` at `14c29cf` (the commit
R362 ruled on), the lines strictly between each addition's two marker lines, after checking that both working files
equalled `44774f6`'s and that each insertion point's lines are the planned ones (`a2-apply.txt`).

**The check (A2).** `a2_docs.py` reads the ruled text and the old documents from git's objects and the new documents
from the working tree (or from a commit with `--at`), and prints SAME when a new document equals the old one with the
ruled lines inserted at their place, byte for byte, and lists added lines over 120 characters.
- `a2-red.txt`: on the documents before the change, both DIFFERENT, `A2=FAIL`.
- `a2-planted.txt`: four planted copies (a word in an added line, an old line changed, the block one line early, a
  ruled line of 121 characters in both texts), each `A2=FAIL` for its own reason: `PLANTED=PASS`.
- `a2-green.txt`: after `--apply`, both SAME, no added line over 120, `A2=PASS`. The ruled blocks' sha256
  (`e0176b73…`, `7cf7070f…`) equal those `draft-check.txt` recorded at the plan commit.

**Not changed:** every other line of both documents; no code, test, fixture or other document. The tests that quote
the documents (`test_sim_core.py:128` and `:259`, `test_sim_log.py:130`, `test_checker_thresholds.py:281`,
`test_t03c_docs.py`, `test_t04b_r134.py:265`) quote passages the additions leave alone; the suite before this commit
is the record (`suite-step1.txt`). `host/freeze_check.py` names both documents, but only for a card with a lab-freeze
record, and T-17 has none.

**UNVERIFIED here:** that the code follows the text (plan step 2's tests do that: the section-7.1 example file is one of
A3's rows).
