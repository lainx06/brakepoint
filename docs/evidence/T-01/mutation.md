# T-01 mutation run (R13, R16, R18, R20)

Each mutant is a one-line patch of `target/motor/sim_motor.c` (`docs/evidence/T-01/mutants/mN.patch`), built from
a clean tree into `build/mutants/mN/` by `make target-test MUTANT=mN` (clean rebuild per mutant; the mutant id comes
from the build stamp, R20) and run against the unchanged step-4 tests. The unmutated reference run is
`runs/target-test-20261110T020917Z` (15/15 PASS). Rule (R13): each mutant must make at least one step-4 test FAIL.

| Mutant | Change | Caught by (FAIL) | Pass / fail / inconclusive | Run | `sim_motor` SHA-256 (prefix) |
|---|---|---|---|---|---|
| m1 | no expiry: the 5 ms lease check never expires an OK connection (R13 m1) | T05, T07, T08, T09, T10, T13, T14 (caught) | 8 / 7 / 0 | `runs/target-test-m1-20261110T021124Z` (COMPLETE) | `a567f0afa17b` |
| m2 | a rejected command renews the lease (R13 m2) | T05 (caught) | 14 / 1 / 0 | `runs/target-test-m2-20261110T021228Z` (COMPLETE) | `db0610089088` |
| m3 | seq check off: stale or repeated seq is accepted (R13 m3) | T04, T05, T14 (caught) | 12 / 3 / 0 | `runs/target-test-m3-20261110T021324Z` (COMPLETE) | `790ac3b05e47` |
| m4 | second writer allowed: no EBUSY for a second write open (R13 m4) | T06, T09 (caught) | 13 / 2 / 0 | `runs/target-test-m4-20261110T021417Z` (COMPLETE) | `175838cf7d59` |
| m5 | no latch after EXPIRED: commands on an expired connection are validated as usual (R13 m5) | T08, T13 (caught) | 13 / 2 / 0 | `runs/target-test-m5-20261110T021509Z` (COMPLETE) | `3bafa81a20ba` |

Result: **5 of 5 mutants caught; no survivors**, so no new test or justification was needed. Every mutant run
is `status=COMPLETE` with its dump check OK (the guest ran exactly the mutant binaries in its manifest).

Notes:
- m2 is caught by T05 only. In T14 the rejected command arrives under 1 ms after the accepted one, so m2's renewal
  moves the expiry too little to show; T05 sends rejected commands for the whole 100 ms and does catch it.
- Each mutant run's `motor_test` and `motor_client` hashes also differ from the reference run, although their source
  is unchanged: the mutant build compiles from `build/mutants/mN/target`, and the source path lands in the debug
  info and so in the GNU build-id. Checked in the sandbox with `ntox86_64-gcc` (same flags, two source paths):
  `.text`, `.rodata` and `.data` identical; whole files identical once debug info and `.note.gnu.build-id` are
  removed. That `qcc` behaves the same is an inference (it drives the same compiler), UNVERIFIED.
- Timing figures in these runs are in emulation, under the assumptions in `docs/evidence/T-01/features.md`.
