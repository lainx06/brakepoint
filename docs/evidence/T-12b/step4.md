# T-12b plan step 4: the reader keeps what the gates need
Builder, 2026-12-09 (New York), on `plant-2d` after `e77be9c` (NEXT 117 item 2; plan sections 2.5, 2.6 and 8 step 4).
Every result below is from `timeout 7200 bash --norc docs/evidence/T-12b/step4_record.sh`. Its records are in
`docs/evidence/T-12b/step4/`. The change and the test were tried once in a scratch clone first.

## 1. The change (`checker8/evidence_in.py`)
The row gate (`read_row`) now returns four more things. It judges none of them: plan steps 5 and 6 read them.
- `cycles`: every CYCLE line's values, `(k, deadline_ns, wall_ns, done_ns, msgs)`, in order. Before, it kept only
  their count. The check "one CYCLE line for each of ticks 0 .. `ticks_total`" stands; it now counts the list.
- `manifest`: `{"git_commit", "policy_blob"}`. These are the deploy manifest's one `git_commit=<40 hex>` line and its
  one `stage_blob <40 hex> target/secpol/lab-policy.txt stage/policy.txt ok` line. Each is None unless exactly one line
  of its kind exists in the whole form (D5.1 (a); R394 items 8 and 9). A missing value leaves a doubt open; it is never
  a refusal.
- `exit`: the runner's EXIT line, all of its fields, or None unless there is exactly one (K8 and the doubts read
  `restarted_pid`).
- `i1_report`: lab_test's I1 descriptor report (T-04b R141 #2), read from the `boundary_probe.I1` section in its report
  form. It holds the rc of each `fd_open`, `fd_scan` and `fd_scan_check` line (None for `not_attempted`), the number of
  lines of no report form, and whether the section is clean and ended rc=0. It is None when the run has no such
  section (a matrix run).

A comment's first wording named checker-v7's run gate, and `tests/host/test_t12_independence.py` refuses that name in
`checker8/` (T12-I-holds). The trial found it, and the comment now names the report's form in
`docs/trace-format.md` instead.

## 2. Red, then green
`tests/host/test_t12b_reader.py` has 9 tests. Its sections come from T-12's harness: the core prints a committed
fixture's section, and the test puts it in a made-up one-row run.
- red (`step4/red.txt`): a clone of HEAD `e77be9c`, with the test copied in and staged. Every `test_red_*` FAILs, 8
  tests and 12 failures with the subtests (CYCLE values kept, a changed `wall_ns` kept, commit and policy kept, the
  five malformed manifests giving None, the EXIT line kept whole, two EXIT lines giving None, the I1 report kept, and
  `not_attempted` with no section). The control passes: a section short of one CYCLE line is still refused.
- green (`step4/green.txt`): the working tree. The 9 tests pass. All 160 tests of T-12's and T-12b's test files
  (`tests/host/test_t12*.py`, run by discovery from `tests/host` with HOME set, as the suite sets it) pass.

Two faults of the trial's own were found before the record ran. Run by path, `test_t12b_a5.py` cannot import its
helper `scratch_repo`. Without HOME it stops at "HOME: unbound variable" in `host/a5-check.sh`, as step 1b's notes
found. The record runs that test by discovery and with HOME, and prints HOME as `~`.

## 3. A4 again (`step4/a4.txt`)
`docs/evidence/T-12/a4_compare.py` is unchanged. It compares checker-v8-pre in the working tree with checker-v7 from a
clone at the tag `checker-v7`, and gives `DIFF=0 LISTED=0` and `DIFF_V7=0` (30 records, 48 run folders, 1024 recorded
cells, 2394 unrecorded). The reader keeps more, and no rule reads it yet.

## 4. Requirement 4.A's per-run assumptions (`step4/assumptions.txt`)
Plan section 2.5 asks for a script at this step that lists which record holds the QEMU version, the vCPUs and the host
for each run folder. It is `docs/evidence/T-12b/step4_assumptions.py`, facts only, from HEAD's blobs. It reads every
run folder checker-v8-pre judges, 48 in all: those A4 reads, `docs/evidence/*/runs/lab-*` and `matrix-*` with a
`serial.log`.
- QEMU version: `env.txt` `qemu_version=`, 48 of 48.
- Accelerator: `env.txt` `accelerator=`, with the QEMU command's `-accel` in `commands.txt`, 48 of 48.
- vCPUs: the QEMU command's `-smp` in `commands.txt`, 48 of 48 (`-smp 2` on every folder).
- Host: `env.txt` `host_os=` and `host_kernel=`, 48 of 48. Two host kernels occur, 6.18.54.1 and 6.18.58.1, as data.
- `-icount`: the command, 48 of 48 (none in any).
- Kernel tracing: `ktrace.txt`'s `ktrace_rows=`, 38 of 48. The other 10 folders have no `ktrace.txt`, so their value is
  "not recorded".

The report (plan step 9) reads these records. The virtual CPU speed stays UNVERIFIED (Requirement 4.A).

## 5. Files, index and suite
Staged by path (`build/t12b/step4-paths.txt`): `checker8/evidence_in.py`, `tests/host/test_t12b_reader.py`,
`docs/evidence/T-12b/{step4_record.sh,step4_assumptions.py,step4.md}` and `docs/evidence/T-12b/step4/*.txt`. The
tests' lists were searched for them (`step4/lists.txt`). Then the hash list `step4-files.sha256`, `index-step4.txt`
(`index_matches_tree=YES`) and the suite `step4` (`suite-step4*.txt`). Next: plan step 5 (the timing gate).
