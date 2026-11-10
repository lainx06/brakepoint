# T-01 M1: fixes a, b, c and the R24 accelerator switch, red then green (2026-11-10)

All runs inside the sandbox, against the fake QEMU (`tests/host/fakeqemu.py`). No real QEMU, no qcc. Shell and
Python only, so there is no build to clean.

## Red: new tests on the pre-fix code
Scratch copy: `host/` and `tests/host/` from the working tree, then `host/qemu-run.sh`, `Makefile` and
`docs/evidence/T-01/accel` replaced by their versions at `6ea580a` (`git show HEAD:<path>`), the commit before these
changes. Pre-fix `qemu-run.sh` SHA-256 prefix `acf9923bccfe`; pre-fix lock file `kvm`.

Command, from the scratch copy's `tests/host/`:
```
python3 -s -E -m unittest \
  test_qemu_run.TestDiskExtents.test_changed_disk_data_is_refused \
  test_qemu_run.TestKvmUsable.test_no_kvm_in_misc_is_refused \
  test_qemu_run.TestDumpSkipped.test_no_serial_log_reports_dump_check_skipped \
  test_qemu_run.TestCardAccelerator.test_lock_file_says_tcg \
  test_qemu_run.TestCardAccelerator.test_makefile_pins_tcg
```
Output (assertion lines):
```
FAIL: test_changed_disk_data_is_refused
AssertionError: 0 != 1 : qemu-run: COMPLETE (end marker seen; guest shut QEMU down; all dumps match the manifest); ...
FAIL: test_no_kvm_in_misc_is_refused
AssertionError: 'KVM not usable: no kvm entry' not found in 'qemu-run: no read/write access to /dev/kvm (...)\n'
FAIL: test_no_serial_log_reports_dump_check_skipped
AssertionError: Tuples differ: ('INCONCLUSIVE', 'empty serial log', '0') != ('INCONCLUSIVE', 'empty serial log', 'skipped')
FAIL: test_lock_file_says_tcg
AssertionError: 'kvm' != 'tcg'
FAIL: test_makefile_pins_tcg
AssertionError: Lists differ: ['override ACCEL := kvm'] != ['override ACCEL := tcg']
Ran 5 tests in 3.275s
FAILED (failures=5)
```
What each shows: (a) changed disk data with an unchanged descriptor ran to COMPLETE; (b) a KVM request on a
machine with no kvm entry got only as far as the device-file check; (c) a run with no serial log said
`dump_check_rc=0`; (R24) the card was still pinned to kvm.

## Green: the same five tests on the working tree
Same command from `tests/host/` of the real tree: `Ran 5 tests in 1.189s` / `OK`.

## Full suite
`make host-test` → `host-test: PASS (73 tests, 0 skipped)`.

## Real image check (read-only, inside the sandbox)
`cd build/image && python3 -I ../../host/vmdk_extents.py output/disk-qemu.vmdk` → `output/disk-qemu`, exit 0, on the
image built by the first `make boot-test` (descriptor line `RW 300937 FLAT "disk-qemu" 0`; data file 154079744 bytes
= 300937 × 512).
