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
