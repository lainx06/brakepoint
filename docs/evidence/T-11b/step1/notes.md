# T-11b step 1 (NEXT 103 item 2; plan section 10 step 1; R374): the ruled document additions

Branch `plant-2d` at `481be7f` (the owner's R375 commit); `master` is `2ac2596`.

**What changed.** `docs/device-contract.md` gains the plan's block 2.1 (51 lines) after its last line (547),
`docs/scenario-format.md` block 2.2 (68 lines) after line 481, `docs/trace-format.md` block 2.3 (36 lines) after line
667. Lines are only added (`doc-numstat.txt`: 51 0, 68 0, 36 0 against `4005f97`). The text was not typed:
`doc_check.py --apply` copied, for each document, the lines strictly between the two `~~~` lines that follow its
`### 2.N` heading in `docs/evidence/T-11b/plan.md` at `4005f97` (the commit R374 ruled on: "the plan is approved"),
after checking that each working file equalled `4005f97`'s (`a2-apply.txt`). The three documents are the same at
`4005f97` and `481be7f` (the check asserts it).

**Placement.** Plan section 2 says each block is "appended at the end of its document, after its last line today",
"between the `~~~` marks, byte for byte". Each block begins with its `## ` heading, so the heading follows the old last
line with no blank line between: a blank line is in no ruled text, so none was added. Markdown reads a `## ` line
there as a heading.

**The check (A2).** `doc_check.py` reads the ruled text and the old documents from git's objects and the new documents
from the working tree (or a commit with `--at`); prints SAME when a new document equals the old one with the ruled
lines appended, byte for byte; lists ruled lines over 120 characters; and checks the allowance map: rows A1 .. A21 once
each in order, the rows "not an allowance (D6.10)" exactly A11, A17, A20, A21 (R373 item 1), and every quoted clause
found as a heading or a bold lead in the new contract.
- `a2-red.txt`: on the documents before the change, all three DIFFERENT, the map's heading missing, `A2=FAIL`.
- `a2-planted.txt`: five planted copies (a word in an added line; an old line changed; map row A7 dropped from the ruled
  text and the document; A13's clause renamed in both; a ruled line of 121 characters in both), each `A2=FAIL` for its
  own reason, and the unplanted expected documents `A2=PASS`: `PLANTED=PASS`.
- `a2-green.txt`: after `--apply`, all three SAME, no ruled line over 120, the map holds (26 quoted clauses found, 0
  not), `A2=PASS`.

**Later.** R375 adds one sentence to T-11b's addition to `docs/trace-format.md` at step 4b; `doc_check.py` learns that
sentence then, so the close's A2 run checks both.

**Not changed:** every other line of the three documents; no code, test, fixture or other document. The suite before
this commit is the record (`suite-step1.txt`).

**UNVERIFIED here:** that the code follows the text (steps 2 to 4 test it).
