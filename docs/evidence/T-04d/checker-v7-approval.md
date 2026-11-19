# checker-v7: what the owner baselines (R165)

checker-v7 is checker-v6's checker, with the run gate's checker-tag rule of milestone 1 (R165): a matrix run's checker
lines are those of the newest checker tag that reaches its commit. Written at `f60f2b5` (milestone 1's code commit).
The owner's steps are `owner-baseline.md`.

## Hashes (SHA-256, at `f60f2b5`)
| File | SHA-256 | Changed since checker-v6 |
|---|---|---|
| `docs/checker-rules.md` | `9aa6c675f08378d243abe564c730ce72554021fbbaccab51bcaa4bc2708f708f` | yes: the checker-v7 paragraph and one sentence under "The run gate" (text only) |
| `checker/thresholds.json` | `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6` | no |
| `host/a6_check.py` (the run gate) | `1c73646fe5182ccd1fdef03b8f186f83420a34154498af1873ca4379672267d0` | yes: `matrix_manifest_problems`, `checker_tag_expected` (R165) |
| `host/freeze_check.py` (imported by the run gate, guarded since checker-v6) | `adba8576e6713ac477ebca35e1e1a8592ea0f26c7349f282ec5ce1e50e2790f3` | yes: `newest_checker_tag`, `checker_tag_at_head` (R165) |

## The checker itself is unchanged
- `git diff --stat checker-v6 -- checker/` at `f60f2b5`: empty (no output). Every file of `checker/`, `checker/rules.py`
  included, is checker-v6's.
- `git diff checker-v6 -- checker/rules.py | wc -c` -> `0`. K1-K5 are unchanged (R165).
- The thresholds file is unchanged (its hash above is the one in every earlier approval).

## The proposal
`proposed-baseline-v7.json`: `python3 -I -B checker/check.py baseline docs/evidence/T-03c/runs/lab-20261116T222413Z
--rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard
host/baseline_gate.py --guard target/include/lab_judge.h --guard host/freeze_check.py` at `f60f2b5`, every GIT_*
variable removed:
- exit 0; 18 716 bytes; SHA-256 `3c26d9f731946dfc4d3b84168032fbe276e30589f16de37a4bb740039c6b29ff`;
- 55 cells (rows C1-C9, I1, I2 by K1-K5), equal to `tests/baseline/verdicts.json`'s (the checker-v6 baseline,
  `dac28f4`): `rows` compared as JSON, equal;
- `proposal-diff-v7.txt`: it differs from `tests/baseline/verdicts.json` in four places only:
  - the card, `T-04c` -> `T-04d` (from `locks/card`, R132 #4);
  - the hashes of `docs/checker-rules.md`, `host/a6_check.py` and `host/freeze_check.py`.
