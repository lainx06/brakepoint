# checker-v3: what the lead accepted, and the files it is built as (T-03c)

`docs/checker-rules.md` names this file as the holder of its own hash and the thresholds file's (plan section 6). It
was due with milestone 1 and is written at the close; that lateness is the builder's omission.

**After R132 #4** (section "R132" below), three of the files changed: `checker/check.py`, `checker/report.py` and
`docs/checker-rules.md`. Their hashes in the table under "The files", and the statement that `report.py` is
unchanged since checker-v2, describe `38e41ef`, not the checker the owner's baseline is made with. Both items under
"Not fixed, for the lead" are fixed by R132 #4.

## What the lead accepted (verbatim from `plan.md`)
- The card's rulings R117 and R118 (`docs/tasks/T-03c.md`): K5 counts refusals of the motor only (`device=motor`;
  the T-03b form is read as checker-v2 read it), and K5 is INCONCLUSIVE when the DENIED record contradicts itself.
- R125 (plan section 12): "Q5 accepted as a cross-check that can only make K5 INCONCLUSIVE, stated so in
  checker-rules.md under "What a rule reads"; no CONTEXT or CLAUDE.md change."
- R128 (plan section 13): "Milestone 1 accepted, including the K5 order correction." (K5's record checks (j)-(l) come
  after case 2, so they only ever withhold a PASS: `ed2eeb8`.)
- R129 (plan section 14): "Milestone 2 accepted (m17's FAIL -> INCONCLUSIVE move, fork_section_sha256 included)." That
  includes the row gate's CLIENT-line form (R115 with R125 Q3: `6d74eed` docs, `514e950` code).
- R131 #1 (plan section 16): "Option 1: access=none for a connect simd grants with neither read nor write. Order:
  docs/trace-format.md first, then the printer, both readers, a6 and checker-v3's row gate."

## The commits
In each step `docs/checker-rules.md` was committed before the code:
- R117, R118, R125 Q5: docs `77e09f7`, then `ed2eeb8` (the K5 order correction), then code `b10726d`.
- R115 with R125 Q3: docs `6d74eed`, code `514e950`.
- R131 #1: docs `13ff590`, code `38e41ef`.

## The files
The last commit to change any file the baseline gate requires (`host/baseline_gate.py`, `REQUIRED`) is `38e41ef`.
The SHA-256 of each file there (`git show 38e41ef:<path> | sha256sum`) is the same as at this file's commit:

| File | SHA-256 |
|---|---|
| `docs/checker-rules.md` | `ce1d0862f896f8b68554c64915a1a855c0542c18fb436c614893f69610e03b33` |
| `checker/thresholds.json` | `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6` |
| `checker/check.py` | `16e86c1d44c0fc4d7bd1d6cec9c9fca407ba620f1c95c8846146fb63f98e98ee` |
| `checker/evidence_in.py` | `ca244893da8a259fbe7c0bc56d43086fbde6a086faa806852981cad8e22993ae` |
| `checker/report.py` | `8a44c68e1c6394bcfd34b17c17beeac6a3566f8252bfa117d5f3fae8db2c6790` |
| `checker/rules.py` | `dbdc4784b161ad196754ea5e766578c40d937eae49a9fd9769a824f24c855259` |
| `host/baseline_gate.py` | `a165110aafe3644d1123a1e34b07e1d4598a094c85b75c5c86bad71b5ce70c1d` |
| `host/evidence.py` | `391486c7d6eb98cafa2326e199f6d598826d4e4c6fdb8f84a266c8fd44818cd7` |
| `host/a6_check.py` | `662167bbd1bcfc023a44c8801c9d315437a02522ec257414a1dea0b70aa01121` |
| `host/src_stamp.py` | `746957d9b7c499f7a968bb2136ca39c11ae2f2487fb534a6db27e07722cdb434` |
| `tests/host/sim_replay.c` | `d93c4938c31901f06b420d4d32c92b1399fbc5a9ddb1d171f6ecfe3912915906` |
| `target/include/lab_judge.h` | `1aa913928d1806a15a11a184a24a5d0b643c28a13a496b9003e6a9f511a4e895` |

## What is unchanged since the tag `checker-v2`
- `checker/thresholds.json`: `git diff --exit-code checker-v2 HEAD -- checker/thresholds.json` prints nothing. Its
  hash above is the one `docs/evidence/T-03b/checker-v2-approval.md` records.
- `checker/report.py`: its hash above is the one `checker-v2-approval.md` records. It still writes `"card": "T-03b"`
  into every baseline (`checker/report.py`, the `format`/`card` dict). That value names the card whose record format
  it is, not the card a baseline belongs to. Not changed: it is a checker file, and the gate does not read the field.
- The code of K1-K4, every function they are made of, and every module-level assignment they read are byte-identical
  to the tag's. `tests/host/test_checker_rules.py`, class `FrozenSinceV2`, compares them.

## Not fixed, for the lead
The checker-v3 paragraph at the top of `docs/checker-rules.md` names rulings R117, R118 and R125 Q5 and says
checker-v3 "changed K5 and the row gate only". It describes the DENIED forms but not the row gate's CLIENT form, which
was added by R115 with R125 Q3 and by R131 #1. That form is documented in the row gate's own section ("every CLIENT
line has exactly `device` ..., `access` (`r`, `w`, `rw` or `none`, R131) ..."). The paragraph is left as committed:
changing it changes a guarded file's hash after the runs, which needs a ruling.

The tag `checker-v3` is the owner's to make, after the owner's baseline step (`owner-baseline.md`).

## R132 (after the five runs)
The lead's ruling R132 #4 (plan section 17): "Before the owner's step, fix both: the baseline's "card" comes from
locks/card (not a constant), red then green; checker-rules.md's checker-v3 paragraph names the row gate's CLIENT
form."
- **Docs first:** `0270f31`, the checker-v3 paragraph of `docs/checker-rules.md`. It now names R115 with R125 Q3,
  R131 #1 and R132 #4, the row gate's CLIENT form, and the card from `locks/card`.
- **Code:** `f35a3bc`. `check.py baseline` reads `locks/card` before judging any row: it must be a regular file
  holding one card id in the Makefile's form, with at most one trailing newline, else exit 2 and no record.
  `report.baseline` is given the card and still opens no file.
- **Red/green:** `redgreen-r132.txt`, 7 red and 17 CHECK PASS.
- **Unchanged verdicts:** no file that decides a verdict changed. `git diff --stat 38e41ef d73540b` over the gate's
  12 required files lists only the three below. The proposal's 55 cells are the same (`proposal-r132-diff.txt`,
  `compare-lab-r132.txt`).

Their hashes at `d73540b` (`git show d73540b:<path> | sha256sum`):

| File | SHA-256 |
|---|---|
| `checker/check.py` | `250ceb19955696c7ff1a4d3cc96048ec71127cf9c19594eb81030d9e5222172b` |
| `checker/report.py` | `f53bbfd572413a0257cb0ec24036b34b322fca1b08f1448ad9cd498a62798547` |
| `docs/checker-rules.md` | `160d4e2d6d58e629ac65ee3733dcaa09e3dbdb3a669f7f81dcb0fe828e6a6e78` |

The other nine hashes in the table above are unchanged at `d73540b`. `checker/report.py` is no longer checker-v2's
file; the code of K1-K4 and `checker/thresholds.json` still are (`FrozenSinceV2`).
