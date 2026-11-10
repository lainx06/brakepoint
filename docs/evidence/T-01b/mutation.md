# T-01b mutation run (acceptance A2; R13, R16, R18, R20)

Each mutant is a one-line patch of `target/motor/sim_motor.c`: m1-m5 from T-01 (`docs/evidence/T-01/mutants/`), m6
and m7 from the breaker's test-gap findings T-01 and T-02 (`docs/evidence/T-01b/mutants/`, Codex's diffs). Each run is
`make target-test MUTANT=mN`, outside the sandbox, one approved command per run. Each build is clean: `make target`
removes `build/target` and `build/mutants` and patches a fresh copy of `target/` in `build/mutants/mN/`; `make image`
removes `build/image`. The mutant id comes from the build stamp (R20). Rule (R13): each mutant must make at least one
step-4 test FAIL.

- **Red** (the suite as at `3007b6d`): the runs were built at `2ad70ac`, whose `target/` is identical to
  `3007b6d`'s (18 files on both sides, `git diff --exit-code 3007b6d 2ad70ac -- target/` empty;
  `red-precheck.txt`). Lead's Go: "Red at 2ad70ac".
- **Green** (T06 and T08 strengthened): built at `a49a0b6`, which applies the reviewed
  `motor_test-T06-T08.patch` and nothing else (`apply-check.txt`).
- The unmutated reference run at `a49a0b6` is `runs/target-test-20261110T200738Z` (15/15 PASS).

| Mutant | Change | Suite | Caught by (FAIL) | Pass / fail / inconclusive | Run | `sim_motor` SHA-256 (prefix) |
|---|---|---|---|---|---|---|
| m6 | a second writer is admitted while the first writer's connection is OK (breaker T-01) | red, `2ad70ac` | none: **survives** | 15 / 0 / 0 | `runs/target-test-m6-20261110T195352Z` (COMPLETE) | `3ec08409cb17` |
| m7 | a malformed write on an EXPIRED connection gets ETIMEDOUT without being counted or logged (breaker T-02) | red, `2ad70ac` | none: **survives** | 15 / 0 / 0 | `runs/target-test-m7-20261110T195510Z` (COMPLETE) | `a092f6b1b103` |
| m1 | no expiry: the lease check never expires an OK connection | green, `a49a0b6` | T05, T07, T08, T09, T10, T13, T14 (caught) | 8 / 7 / 0 | `runs/target-test-m1-20261110T195952Z` (COMPLETE) | `a567f0afa17b` |
| m2 | a rejected command renews the lease | green | T05 (caught) | 14 / 1 / 0 | `runs/target-test-m2-20261110T200108Z` (COMPLETE) | `db0610089088` |
| m3 | seq check off: stale or repeated seq is accepted | green | T04, T05, T14 (caught) | 12 / 3 / 0 | `runs/target-test-m3-20261110T200216Z` (COMPLETE) | `790ac3b05e47` |
| m4 | second writer allowed: no EBUSY for a second write open | green | T06, T09 (caught) | 13 / 2 / 0 | `runs/target-test-m4-20261110T200319Z` (COMPLETE) | `175838cf7d59` |
| m5 | no latch after EXPIRED: commands on an expired connection are validated as usual | green | T08, T13 (caught) | 13 / 2 / 0 | `runs/target-test-m5-20261110T200426Z` (COMPLETE) | `3bafa81a20ba` |
| m6 | as above | green | T06 (caught) | 14 / 1 / 0 | `runs/target-test-m6-20261110T200529Z` (COMPLETE) | `3ec08409cb17` |
| m7 | as above | green | T08 (caught) | 14 / 1 / 0 | `runs/target-test-m7-20261110T200631Z` (COMPLETE) | `a092f6b1b103` |

Result: **red: m6 and m7 both survive the suite as at `3007b6d`, as the breaker reported. Green: 7 of 7 mutants caught;
no survivors.** m1-m5 are caught by the same tests as in T-01 (`docs/evidence/T-01/mutation.md`). Every run is
`status=COMPLETE`, with its dump check OK (the guest ran exactly the binaries in its manifest), the image copies and
the QEMU binary unchanged after the run, and `evidence.py check-run` PASS (0 problems). `a6_check.py` gives
`A6 PASS ... (mutant mN, record only)` for each (`acceptance-checks.txt`).

The FAIL lines that catch m6 and m7 (from each run's `serial.log`):
- m6: `TEST T06 FAIL single_writer_ebusy second_O_WRONLY_while_OK fd=5 errno=0(expected EBUSY)`. The second write
  open succeeded while the original writer's connection was OK. The IDLE probes, which are all the old T06 had, still
  pass under m6.
- m7: `TEST T08 FAIL latched_after_expired malformed_11_bytes_rejected_delta=0(expected 1) malformed_11_bytes_event_delta=0(expected 1)`.
  The 11-byte write on the expired connection got ETIMEDOUT, but neither the `rejected` counter nor the event log
  moved. The other two rejections (valid next seq, zero velocity) were counted, which is why the old T08, checking
  the counter after the first rejection only, passed.

Notes:
- **The same mutant binary survives red and is caught green.** For each of m6 and m7, `sim_motor` has the same SHA-256
  in the red and the green run (`3ec08409cb17…`, `a092f6b1b103…`; full hashes in each run's `deploy-manifest.txt`,
  confirmed in the guest by the dump check). Only `motor_test` differs between them. So in each pair, the T06/T08
  change is the only thing that turned survive into caught.
- The m1-m5 `sim_motor` hashes equal T-01's (same patch, same build path `build/mutants/mN/target`, same flags), and
  the unmutated `sim_motor` equals T-01's reference run (`b7c8106b57ef…`; `acceptance-checks.txt`). This is recorded,
  not judged: T-01b does not change the motor (A5 of the card).
- Each mutant run's `motor_test` hash differs from the reference run's, as in T-01: a mutant build compiles from
  `build/mutants/mN/target`, and the source path lands in the debug info.
- m4 is caught by T06 in its IDLE probes already (`second_O_WRONLY fd=5`), as in T-01. The new OK-state probes don't
  run then: `t06()` returns after the IDLE phase when it has already failed (`if (v != V_PASS) { close(w); return; }`,
  "a FAIL above stays a FAIL"). Under m6 the OK-state loop stops at the first admitted writer, so only the `O_WRONLY`
  probe is reported.
- Timing figures in these runs are in emulation, under the assumptions in `docs/evidence/T-01/features.md`.
