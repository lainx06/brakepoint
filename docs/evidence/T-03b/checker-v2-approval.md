# checker-v2: what the lead approved, and the files it was built as (T-03b, rulings R88 and R100)

The lead approved checker-v2's rules in R100 (plan.md, "Lead ruling R100"), from the plan addendum committed at
`3237675`: K5's exact rule, the PASS-sentence change (B-T05-01) with "This rule held in this run." (Q-M3-4), both of
R85's windows (Q-M3-2), a same-type wrong-uid/gid writer INCONCLUSIVE (Q-M3-3), and the gate's `--previous` with the
baseline on the enforcing run (Q-M3-5). K5's text was written after its author had read the recorded T-03b runs; it was
fixed in that plan before any checker-v2 code read them, and it was not changed after (plan.md M3.1 against
`docs/checker-rules.md`, "K5 Second process refused").

checker-v2 was committed at `89ac9b308f3e6d201af453e206512fd5bd947057`. Its files there, SHA-256 (`git show
89ac9b3:<path> | sha256sum`):

| File | SHA-256 |
|---|---|
| `docs/checker-rules.md` | `85b0d0dc13fc114c4733f23d7b07bbffd70a966772630ad533a6dfa13de2d9fe` |
| `checker/thresholds.json` | `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6` |
| `checker/check.py` | `3d2070541ea0f0cfce104aabd7f9d029fc6d5a1b471ca143dcd4b94edebbd9af` |
| `checker/evidence_in.py` | `8f4b2e945eccdfcb262839041a5f13c191c9a829ef1cf2ae24df4151ad241f3b` |
| `checker/report.py` | `8a44c68e1c6394bcfd34b17c17beeac6a3566f8252bfa117d5f3fae8db2c6790` |
| `checker/rules.py` | `8465cd760d61510c5b4506d037cebdd36e0d12b3962e437e22672cff727bef28` |
| `host/baseline_gate.py` | `6c17eb7f89f059b215981cdf614fa63da37b0dace70278065a78f6d57be1359d` |
| `host/evidence.py` | `2ddb22cb4e3428b2527f4d26f3e14dc38c01214e7a34752ebb20c87e6883573d` |
| `host/a6_check.py` | `742422667d3fb48ea9d994eb5026e58e12c8b9a75e0051e95aa87ed441cc628f` |

Unchanged since the tag `checker-v1`: `checker/thresholds.json` (`git diff --exit-code checker-v1 89ac9b3 --
checker/thresholds.json` prints nothing; its hash above is the one T-04a's `thresholds-approval.md` records), and the
code of K1-K4 and every helper they call (`tests/host/test_checker_rules.py`, class `FrozenSinceV1`, compares their
source with the tag's, byte for byte).

The tag `checker-v2` is the owner's to make, after the owner's baseline step (`owner-baseline.md`).

## R101 (after the lead accepted Milestone 3)
R101 #1 (F-M3-2) changed two of these files, and only how a run's files are listed for the baseline and the gate (every
file below the run folder, subfolders included); no file that decides a verdict changed (`git diff --stat 4e4336c
183c142 -- checker/rules.py checker/report.py checker/evidence_in.py checker/thresholds.json` prints nothing;
`r101-redgreen.txt`). Their hashes at `183c142` (`git show 183c142:<path> | sha256sum`):

| File | SHA-256 |
|---|---|
| `checker/check.py` | `16e86c1d44c0fc4d7bd1d6cec9c9fca407ba620f1c95c8846146fb63f98e98ee` |
| `host/baseline_gate.py` | `28003d30a42250da587d40d109f962c4be5a7c6bb82ca844d33a2d6868545b8c` |

The other hashes above are unchanged at `183c142`.
