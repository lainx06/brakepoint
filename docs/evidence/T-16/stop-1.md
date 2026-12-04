# T-16 stop 1 (NEXT 87 item 4; plan section 7 step 1): a source-guard test is anchored on the 1D position line

Read at HEAD `474395e` (R357). No core code is written; `target/` is unchanged (`git diff --quiet 2ac2596 -- target/`).

## Facts
1. The plan's position and heading step (plan section 2, from `docs/scenario-format.md:325-333`; approved by R357)
   replaces `sim_rule_tick`'s 1D line `        s->x_um += s->v_um_s / 100;` (`target/include/sim_core.h:940`) by the
   section's `x_k = x_(k−1) + tdiv(d × cos φ, 2^30)` and its y and θ lines. No correct 2D step holds that 1D line;
   keeping it needs a 1D-form branch, a second position rule beside the text's.
2. That line is the anchor of the second case of `TestWallFreeGuardFails.test_codex_edit_and_its_variants`
   (`tests/host/test_simd_source.py:616-619`): it plants `s->last_wall_ns` into the position line and expects the
   guard's message `sim_rule_tick (a rule, or a function a rule calls) has wall time in its body: 'last_wall_ns'`. Its
   `mutated()` asserts that the anchor occurs exactly once (`:607-609`).
3. My plan missed it: section 0 fact 5 named three anchors "among them" and said new code repeats no anchor line; it
   did not list the anchors on lines the plan removes.
4. `anchors.py` (record `anchors.txt`, its command on the first line) lists the 30 test literals that occur in the core
   headers. This is the only one on a line the plan changes. The others are on the wall side (`sim_note_wall`,
   `sim_stamp`, `sim_tick`, `sim_cmd_apply`), on kept lines (`sim_rule_lease`'s signature and its call in
   `sim_rule_tick`), in the printers, and in the parser's text; the plan edits none of them.
5. On an in-memory copy of today's core with that line replaced by a stand-in 2D line, the test, unchanged, fails:
   `AssertionError: 0 != 1 :         s->x_um += s->v_um_s / 100;`. Re-anchored on the stand-in line, the same plant
   gives the same needle (`needle found: True`); the copy without the plant has 0 guard problems (`anchors.txt`).

## Question Q-S1
- **A (recommended):** change that one case's anchor to the 2D position line of `sim_rule_tick` as the green commit
  writes it, with the same planted field and the same needle; and, stricter, two more cases that plant the same field
  on the y line and on the θ line, each expecting the same needle. The position lines stay in `sim_rule_tick` itself,
  not in a helper, so the needle names `sim_rule_tick` as today. Shown red (today's test on the new core: the count
  assertion of fact 5) and green, both recorded from clean builds. The guard's code (`wall_free_problems`,
  `WALL_TOKEN`, `RULE_FIELD` apart from the plan's stricter names) is not changed.
- **B:** keep the 1D line in a 1D-form branch beside the 2D rule. No test is edited, but it is a second position
  rule beside the text's, against R357 item 1's one rule; R357 item 2's one-rule, two-paths test would not cover it.
  Not recommended.

## In this commit
`next-87.txt` (sha256 `9d3c81b2…`, equal to next.sh's), `anchors.py` and `anchors.txt`, this note, and the suite's
records (`suite-stop1*.txt`, `stop1-files.sha256`). Nothing else is changed.

## UNVERIFIED
- That no other existing test fails on the 2D core: this note lists the tests that match the core by text; the suite on
  the 2D core is plan step 1's.
