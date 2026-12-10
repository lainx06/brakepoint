# T-12b stop 10: Requirement 5.A's line kinds and rule 9's two comparisons
Builder, 2026-12-10 (New York), on `plant-2d` after `0a79750` (plan step 9). NEXT 119 item 4 and the card's Don't
list ("decide a case the spec and the rulings do not cover (stop instead)"): plan step 10's Requirement 5.A sentence
can be read two ways on today's rule 9, and one of them makes a run-gate check weaker. Nothing of step 10's code is
written; R386 item 2's pre-scan has run (section 1). Next ruling number: R400.

## 1. Done: R386 item 2's pre-scan (`step10/prescan.txt`)
`docs/evidence/T-12b/step10_prescan.py` (sha256 046e416e) runs `host/a6_check.py`'s rule-10 recompute (SUMMARY's
`max_lateness_ns` from the TRACE wall-time gaps less 10 ms, `contact` from the first 13-field TRACE with `contact=1`,
its CONTACT lines exactly one at that tick; the same lines as `host/a6_check.py:341-354`) on every committed-form simd
section where a6's own run of it is skipped (F-S2-a: `host/a6_check.py:342` checks the SUMMARY line's form with that
line alone, and a T-03a-form SUMMARY, with `log=` and `fault=`, fails that check), with the section's form checked
whole. It reads git's tree and blobs at HEAD `0a79750`: the 134 committed `serial.log` files under `docs/evidence/` and
the 53 tracked excerpt files that hold a simd section (of 57 files, not .py, with "excerpt" in the name; line prefixes
taken off as `tests/host/test_t12b_witness.py`'s `excerpt_sections()` does). Its record:

    PRESCAN files=187 sections=1334 committed_form=1260 a6_recompute_ran=339 a6_recompute_skipped=921 recomputed_here=911 new_form=74 other_form=0
    PRESCAN refused=0

No committed section is refused by the recompute, so R386 item 2's change can go in as planned. The 10 skipped
sections not recomputed (`NOT_RUN` lines: T-03a `lab-m16-20261113T150254Z` C2-C8, T-03b `lab-20261115T170509Z` and
`lab-m23-20261115T214900Z` I1, T-03c `lab-m23-20261116T232547Z` I1) have no single SUMMARY line, so a6's own rule 10
does not recompute them either. All 74 new-form sections are in excerpt files; no committed `serial.log` holds one (a
first run over the logs alone: `new_form=0`), so the new-form branch of rule 9 has not run on a committed run folder.

## 2. The question
**Q-10-1: which of rule 9's comparisons is Requirement 5.A's?**

Facts:
- **The claim** (`docs/spec-v1.md:1274-1281`, Requirement 5.A): for the same scenario file and accept log, every TRACE
  field but `wall_ns` is identical, every CONTACT and FAULT line is identical, and the replay's WRITER, ACCEPT, LOG and
  FAULT F2/F3 lines equal the log; STALL lines, `wall_ns`, SUMMARY's `max_lateness_ns`, SCENARIO's `mode`, LAUNCH,
  CYCLE, DENIED, CLIENT and REJECT may differ and are not part of the claim.
- **The plan** (`docs/evidence/T-12b/plan.md:196-199`): "`host/a6_forms8.py`'s rule 9 compares exactly the claim's line
  kinds (...) and leaves out exactly STALL, `wall_ns`, `max_lateness_ns`, `mode`, LAUNCH, CYCLE, DENIED, CLIENT and
  REJECT: a host test per kind, with a mutant that compares one excluded kind and one that drops one compared kind."
- **Rule 9 today** replays each section twice, after checking that its accept-log lines are its replay source:
  1. *under the run's recorded wall times*: the committed form (`host/a6_check.py:486-497`) compares every line of the
     kinds in `REPLAYED` (`host/a6_check.py:195`: TRACE whole, `wall_ns` included; CONTACT; STALL; SUMMARY whole; WRITER
     in its plain form; ACCEPT; LOG; FAULT); the new forms (`host/a6_forms8.py:336-340`, `411-424`) the same kinds and
     LAUNCH, SUMMARY without `reject_total`. Left out: SCENARIO (its `mode` is rule 8's, `host/a6_check.py:240`),
     REPLAY, CYCLE, DENIED, CLIENT, REJECT.
  2. *under a perfect 10 ms clock*: `A6.plant()` (`host/a6_check.py:422-424`): TRACE without `wall_ns`, and CONTACT.
     Left out: FAULT, WRITER, ACCEPT, LOG and the rest.
- Neither comparison is the claim's set. The first compares more than the claim (STALL, `wall_ns`, `max_lateness_ns`
  and LAUNCH, which the claim lets differ between runs; given the run's own wall times they are determined). The
  second compares less (no FAULT; WRITER, ACCEPT and LOG are checked by the first
  comparison and the accept-log check, not under the perfect clock).
- Read on the first comparison, the plan's sentence takes STALL, `wall_ns`, `max_lateness_ns` and LAUNCH out of a
  check that holds today: a weaker run gate. Read on the second, it adds FAULT (and WRITER, ACCEPT, LOG) to the
  perfect-clock comparison: stricter. Whether every committed section's FAULT lines are the same under a perfect clock
  is UNVERIFIED: not run here. FAULT F8's line carries `pgid=` and `sent=`, values of the live run.
- A search of `tests/host/*.py` for `REPLAYED`, `REPLAYED8`, `.replayed(` and `.plant(` finds only the build-chain
  tests' own `plant()` (another function): no test names these by name. The tests that run rule 9 on made-up sections
  were not listed for this stop (UNVERIFIED which of them either reading would move).

Options:
- **(a), recommended:** the first comparison stays as it is (nothing removed); the second becomes exactly the claim's
  kinds (TRACE without `wall_ns`, CONTACT, FAULT, and the replay's WRITER, ACCEPT, LOG and FAULT F2/F3 lines against
  the log) and leaves out exactly the listed kinds; the host test per kind and the two mutants on the second
  comparison; before the change, a pre-scan of the new second comparison over every committed section rule 9 replays
  (a refusal is a stop), with FAULT F8's live fields as the ruling says (compared, or left out by name).
- **(b):** the plan's sentence on the first comparison: it compares exactly the claim's kinds and leaves out STALL,
  `wall_ns`, `max_lateness_ns` and LAUNCH (weaker than today); the second unchanged.
- **(c):** no change to rule 9's kinds: tests pin both comparisons as they are, a test per kind, and the rules document
  and the report state how each differs from the claim.

**Q-10-2 (order):** plan step 10 is one commit. May R386 item 2's change (section 1's recompute in
`host/a6_forms8.py`'s rule 10 on the committed forms, with the planted SUMMARY edit on a T-03a section red first) go in
as its own commit before the ruling on Q-10-1, as step 7 was split into 7a, 7b and 7c? Recommended: yes, step 10a, with
Requirement 5.A as step 10b after the ruling.

## 3. State
Committed with this note: `step10_prescan.py`, `step10/prescan.txt`, `step10/lists.txt` (R388 item 2: only
`host/a5-check.sh:76`, A5's scan of every tracked text file, takes the new files), this note and the suite `stop10`. No
checker, reader or test file changed since `0a79750`. Compactions this session: 3, all automatic
(`step9/compactions.txt`; none since). Hand-off line: "compaction: auto at step 8 (before its commit) and twice at step
9 (3)".
