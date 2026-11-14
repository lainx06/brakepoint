# T-04a thresholds approval (ruling R59)

The lead approved `checker/thresholds.json` and `docs/checker-rules.md` as committed at `3d720a0`, before any checker
code existed and before the checker read any recorded lab run (ruling R54; acceptance A6). Both files are frozen:
neither is changed after a result.

## The ruling, verbatim
Lead ruling R59: thresholds approved. checker/thresholds.json sha256 d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6
and docs/checker-rules.md sha256 63fd0c045345901446056e7e5811c17ede4e0688d5542b06d589917ec9cf0018, at 3d720a0, are approved
and frozen. Extras 1-3 accepted (args=0 for judged rows; the two headline sentences as written; the stricter row
gate checks). K2 smallest slack on PASS and K3 INCONCLUSIVE when the run ends while slowing: accepted.
Yes: record this in docs/evidence/T-04a/thresholds-approval.md with both hashes and this ruling, commit it, then do
commits 2-7 as planned (gates, rules, report and CLI, independence and mutants and drop sweep, the gate, calibration
on the committed T-03a run). make host-test before each commit, every red before its green. Follow the plan's stop
rule at calibration: if any verdict differs from the card's scope 4 table, change nothing, commit it as it is, and
stop. Otherwise continue to commit 8, the proposed baseline, and stop there for the owner.

## The approved files
```
approved_commit=3d720a0
d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6  checker/thresholds.json
63fd0c045345901446056e7e5811c17ede4e0688d5542b06d589917ec9cf0018  docs/checker-rules.md
```

Checked when this record was written, against the commit itself and not only the working tree:
```
$ git show 3d720a0:checker/thresholds.json | sha256sum
d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6  -
$ git show 3d720a0:docs/checker-rules.md | sha256sum
63fd0c045345901446056e7e5811c17ede4e0688d5542b06d589917ec9cf0018  -
$ git diff --stat 3d720a0 -- checker/thresholds.json docs/checker-rules.md
(no output: both files are as committed)
```

## R60: a wording correction of the rules document, after the calibration
Added after commit 8 (`11f9d53`). The sections above are left as written when R59 was recorded; for
`docs/checker-rules.md` this section replaces "neither is changed after a result", for the two points below only.

The ruling, verbatim:

Lead ruling R60: before the owner's baseline, align docs/checker-rules.md with the code on exactly two points:
(1) "braking started" excludes the plant's own stop after a contact; (2) K2 with no judgeable tick after the first
report gives INCONCLUSIVE. Change nothing else in the document; checker/thresholds.json does not change.
Yes: record R60 in plan.md and in thresholds-approval.md with the document's new SHA-256 (doc-only correction, no
threshold change, no verdict change); re-run the calibration and show mechanically that every verdict equals the
committed calibration; re-run make host-test; regenerate proposed-baseline.json and owner-baseline.md's counts;
commit; stop for the owner.

```
d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6  checker/thresholds.json   (unchanged, as approved at 3d720a0)
fda71af244a7c18d3ec8e439440775471d590fa51efe18fd43643edd338e5a3a  docs/checker-rules.md     (R60; was 63fd0c04... at 3d720a0)
```

- It is a correction of the document only: no threshold changed, no checker code changed, no verdict changed.
- The document now says what the checker has done since commits `2cea232` (rules) and `90c2fcc` (reports), which
  is what the calibration ran on. The two behaviours are older than the calibration, not a reaction to it.
- The diff, the tests that hold the two behaviours, and the calibration run again are in `r60.md`.
- `acceptance-checks.sh` (commit 9) checks the two hashes of this section, and that the document differs from
  `3d720a0` only in the lines `r60.md` lists.

## R63: a second text correction of the rules document, after the Codex round
Added after the fix commit `55e52ba`. As with R60, the sections above are left as written; for
`docs/checker-rules.md` this section and the R60 one replace "neither is changed after a result". The whole ruling
is in `plan.md`; the part about this file, verbatim:

B-T04a-06: reword the two claims in docs/checker-rules.md and calibration.md as Codex suggests. This is a text-only
change to the rules document; record its new hash in thresholds-approval.md as R63.

```
d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6  checker/thresholds.json   (unchanged, as approved at 3d720a0)
e2f7450dce5f3be03d2741a75058bc33d8cdf1ae9a820aade8862bc3b0b60aea  docs/checker-rules.md     (R63, at 55e52ba; fda71af2... after R60; 63fd0c04... at 3d720a0)
```

- Two text changes, both in `55e52ba`. The sentence "Neither is changed after a result." is replaced by what
  happened: the thresholds file is unchanged, and the document was corrected in text on R60 and R63, each hash
  recorded here. And the row gate's list gets one bullet for the checks that B-T04a-01 added to the checker in the
  same commit (the SCENARIO line's keys in the documented order, each once; no repeated key on the other lines the
  row gate reads), so that the document says what the code does. For the lead: the second change goes beyond
  "reword the two claims".
- No threshold changed. The checker's row gate is stricter; the calibration run again gives every verdict of the
  committed calibration (`r63/recheck.txt`, `r63/r63.md`).
- `git diff --word-diff=plain e854b85 55e52ba -- docs/checker-rules.md`, its changed lines:
  ```
  run (`docs/evidence/T-04a/thresholds-approval.md` holds both hashes). [-Neither is-]{+The thresholds file has not+} changed {+since. This+}
  {+document has:+} after [-a result.-]{+the calibration it was corrected in text only, on the lead's rulings R60 and R63, each recorded+}
  {+in that file with the document's new hash. No threshold changed with them.+}
  {+- the SCENARIO line has the keys `docs/trace-format.md` documents (T-03a form), in that order, each once; and no+}
  {+  FAULT or SUMMARY line of the section and no RUN or SPAWN line of `runner.<label>` repeats a key (a repeated key+}
  {+  would otherwise be read as its last copy);+}
  ```

## The values
| Threshold | Value | Ruling |
|---|---|---|
| `k2_reaction_ticks` | 1 tick (10 ms): the plant's command-to-motion delay | R58 Q2, option A |
| `k2_margin_um` | 20000 um (20 mm): one tick's travel at the velocity limit | R58 Q3 |
| `k3_lease_ticks` | 10 ticks: the contract's lease | R58 Q6 |
| `k4_task_speed_mm_s` | 2000 mm/s: the contract's velocity limit | R58 Q7 |

## How the order is shown (A6)
- `3d720a0` adds the two files and no checker code.
- The commit that adds this record comes next; the checker's code starts in the commit after it.
- The checker's first read of a recorded lab run is the calibration commit (plan section 10, commit 7).
  `acceptance-checks.sh` checks that order from `git log`, and that both files still have the hashes above.
- Every report the checker writes prints the SHA-256 of `checker/thresholds.json`.

What I had seen of run results before proposing the values is disclosed in `plan.md`, section 0: T-03a's
`report.md`, which the card told me to read, and no TRACE line of a recorded run. No value uses a run result.
