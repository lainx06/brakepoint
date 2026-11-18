# checker-v6: what the owner baselines (R149)

checker-v6 is checker-v5's checker with the fixed run gate of milestone 1 (R147 F-1, F-8 and the accepted S1-S3,
R154 Q2). Written at `cbe21ae` (milestone 1's code commit). The owner's steps are `owner-baseline.md`.

## Hashes (SHA-256, at `cbe21ae`)
| File | SHA-256 | Changed since checker-v5 |
|---|---|---|
| `docs/checker-rules.md` | `6ce97e70d142ff60fa062ac3aace2a1881b203a2a644ce71e8f507083929bda9` | yes: the checker-v6 paragraph and one sentence under "The run gate" (text only) |
| `checker/thresholds.json` | `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6` | no |
| `host/a6_check.py` (the run gate) | `605be65994e744171deecce9b8343f354b88186b85da7028fe4d642845e15271` | yes: `matrix_record_problems` (F-1, F-8, S1-S3) |
| `host/freeze_check.py` (imported by the run gate from checker-v6, S2) | `1dbb1f8b9ef814b41ebf33d585cc84e77c072aacdb9d45652356c51143036296` | yes: F-2; newly guarded |

## The checker itself is unchanged
- `git diff --stat checker-v5 -- checker/` at `cbe21ae`: empty (no output). Every file of `checker/`, `checker/rules.py`
  included, is checker-v5's.
- `git diff checker-v5 -- checker/rules.py | wc -c` -> `0`. K1-K5 are unchanged (R149).
- The thresholds file is unchanged (its hash above is the one in every earlier approval).

## The proposal
`proposed-baseline-v6.json`: `python3 -I checker/check.py baseline docs/evidence/T-03c/runs/lab-20261116T222413Z
--rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard
host/baseline_gate.py --guard target/include/lab_judge.h --guard host/freeze_check.py` at `cbe21ae`, every GIT_*
variable removed:
- exit 0; 18 716 bytes; SHA-256 `89055e3d8ad57096f1f1efbc9e95d62c6de8c723ac6eeed227419ffeb1fc46c8`;
- 55 cells (rows C1-C9, I1, I2 by K1-K5), equal to `tests/baseline/verdicts.json`'s (the checker-v5 baseline, `60132b2`):
  `rows` compared as JSON, equal;
- `proposal-diff-v6.txt`: it differs from `tests/baseline/verdicts.json` in four places only:
  - the card, `T-04b` -> `T-04c` (from `locks/card`, R132 #4);
  - the hashes of `docs/checker-rules.md` and `host/a6_check.py`;
  - one added guarded file, `host/freeze_check.py` (S2: the run gate imports its path lists).
