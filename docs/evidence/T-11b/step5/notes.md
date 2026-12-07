# T-11b step 5: the recomputation, the probe, the fixtures and the block's scripts (NEXT 105 item 4)

Plan section 10 step 5 and section 6 ("The recomputation", "The block"); R370 (images built in the owner's command,
no block runs `make`), R372 (one block command at a time). Builder's notes; the records named here hold the results.
The stop for the owner is `../stop-5.md`.

## Files
- `../recompute.py`: scope 4's recomputation, `recompute.py SCENARIO SECTION` (or `--try`). It imports
  `tests/host/sim_model.py` read-only (the model's `scenario_check`, `parse_scenario`, `is_allow`, `log_delay`,
  `ages`, `f6_on`), computes each write's d_n and each tick's L_k apart from simd's C, and compares them with the
  section's LOG and TRACE lines by the rules of `docs/trace-format.md`'s T-11b addition ("Each value used, from the
  records"). One line per kind with its counts (`shown`, `bounded`, `unused`, `F6`, `mismatch`) and the first
  mismatch; last line `RECOMPUTE=SAME`, `RECOMPUTE=MISMATCH` or `RECOMPUTE=INCOMPLETE` (no mismatch, but SUMMARY
  missing, `lost` above 0 or `complete` not 1).
- `recompute-try.txt`: `recompute.py --try` (made-up sections from `fixtures-t11b/b-1d.scn`'s own values: the
  consistent section, one LOG done tick moved, one `rep_tick` moved, one TRACE line dropped, one LOG line dropped, an
  `end` write that could have been replied, an F6 run): each case gives the expected word and names its kind.
- `recompute_host.py`, `recompute-host.txt`: `recompute.py` on sections that simd's own core printed on the host
  (`tests/host/t11b_host.c live`, the fake clock, no QNX) for the block's four scenarios, with scripted log writes
  every 10 ticks: each `RECOMPUTE=SAME` with every write shown (`HOST=PASS`).
- `target/tests/reject_probe.c`: the flood row's controller, written from the contract only (its head lists its
  cases r00-r06). `compile-try.txt`: compiled with the SDP's `ntox86_64-gcc` and headers in the sandbox (step 4's
  `compile-try.sh`, unchanged): exit 0. It is not run on the host: T-11's probe shim (`tests/host/t11_probe_host.c`)
  answers the motor and the scan only, not the log or the lidar.
- `target/tests/fixtures-t11b/` (`b-1d.scn`, `b-2d.scn`, `b-flood.scn`; no suite test walks the folder, plan section 9
  F): `fixtures_check.py`, `fixtures-check.txt`: each file taken by simd's parser, the runner's reader and the model
  (`FIXTURES=PASS`), with its form as the model reads it (b-1d and b-2d allowance files, b-flood a fixed-latency
  contract-5 2D file).
- `../t11b_autorun.sh`, `../build-t11b.sh`, `../t11b-run.sh`, `../block-t11b.sh`: the block's scripts, made from
  T-11's (`t11_autorun.sh`, `build-t11.sh`, `t11-run.sh`, `block-t11-2d.sh`). `build-t11b.sh` and `t11b-run.sh` were
  made from T-11's files by a list of replacements, each matching its text once; the matrix images (T-11's step 5),
  the kernel traces and the m-<name> checks are left out. The autorun runs the plan's six rows, the flood row's runner
  in the background with simd's memory sampled every second (information).
- `../try-t11b.sh`, `try-t11b.txt`, `try-build-t11b.txt`, `guest_stand_in.py`: the try with stand-ins (T-11's
  `docs/evidence/T-11/step4/sdp_stand_in.py` unchanged; `guest_stand_in.py` is T-11's with the label that sleeps changed
  to `flood`). `try-t11b.txt`'s last line gives its count; part 3 shows `build-t11b.sh`'s mkqnximage_cmd and policy
  lines byte for byte equal to `build-t11.sh`'s (T-11's try ran those on planted inputs) and the trial block's sha256
  equal to S-02's.

## Faults found in the tries (my own inputs, fixed before the records)
- `recompute.py --try`, first run `TRY=FAIL`: the try's own section maker gave two writes with d_n = 0 the endings
  `unblocked` and `closed`, which the rules do not allow (a write with d_n = 0 is replied in its own handler, so
  `tick <= done < tick + 0` has no solution). recompute.py was right to report them; the maker now gives those endings
  only to writes with d_n of 1 or more. The recorded run is the second.
- `recompute_host.py`, first run `HOST=FAIL` on b-flood: its script made 40 writes, the 40th at tick 400, which is
  b-flood's `ticks_total`; the section held 39 LOG lines (`RECOMPUTE=SAME`, but not the "40 writes shown" the script
  asked for). Why the core printed no LOG line for that write was not looked into (UNVERIFIED); the script now makes
  as many writes as come before `ticks_total` (39 for b-flood). The recorded run is the second.
- `try-t11b.sh`: its first run (under `build/`, not kept) gave 87 of 87; the recorded run is the second, after
  removing the first run's copy of the record (the script refuses an existing one).

## Not shown here (UNVERIFIED)
- The QNX build of `reject_probe` with qcc (the owner's `make target`), the image, the policy's compile in it, and
  everything the guest prints: the block is the first run of the probe, the fixtures and the autorun on QNX.
- Whether a 0-byte `write()` reaches simd on QNX 8.0 (plan section 11, A10): reject_probe's r01 line and the section's
  REJECT lines will show which.
- `pidin`'s real output and simd's memory figure (information only).
- The run time (block-t11b.sh's head gives an estimate from T-11's record, not a measurement).
