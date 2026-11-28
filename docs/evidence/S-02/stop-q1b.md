# S-02 stop Q1b: build-q1.sh's listing step (R302)

Builder: Opus 5.5 / xhigh. Card `docs/tasks/S-02.md` with R302 (the owner's first step-B run). Instruction: NEXT.md
number 42. Same session as stops H and Q1; compaction: none. Every file of this note is under `docs/evidence/S-02/`;
`locks/card` stays `T-04f`. Nothing was built and no QEMU ran at this stop.

## 1. What stopped (R302)
The owner's first run of `q1/build-q1.sh` at `aa37e32` made the clone, ran the lab's `make target` and
`make image PROFILE=none` and the trial's mkqnximage (each rc 0), then stopped at step 3:
`dumpifs -V - output/ifs.bin` printed the table's header entries down to `proc/boot/procnto-smp-instr` and then
`dumpifs: qcrypto_digest_request() failed: library not initialized`, rc 1 (the record
`~/s02-scratch/records/build-q1.txt` and its log `build-q1-logs/dumpifs-V-clone.txt`, read in the sandbox). From the
same record, as data: the clone's and the trial's `ifs.bin` have the same size (10912236 bytes) and different bytes
(SHA-256 `9ccfac1b...` and `348db51c...`); their `disk-qemu.vmdk` descriptors are equal and their `disk-qemu` files
differ. The trial design already compares bytes as data only (`trial_bytes`).

## 2. What the SDP says (read, not run)
- The usage text built into the SDP's host dumpifs (its `QNX_usage` section, read with
  `objcopy -O binary --only-section=QNX_usage ~/qnx800/host/linux/x86_64/usr/bin/dumpifs /dev/stdout`):
  `%C [option...] image_file_system_file [name...]`, with `-V file  Output a comma-separated listing of the IFS
  content`, `-m  Display MD5 Checksum`, `-x  Extract files ...`, `-d dir`, `-b`, `-f file`, `-u file`, `-v`, `-r`,
  `-z`. No option turns a digest off.
- The QNX 8.0 Utilities Reference, dumpifs (`~/qnx800/target/qnx/usr/help/eclipse/plugins/com.qnx.doc.neutrino.utilities/topic/d/dumpifs.html`):
  the same options; its example, `dumpifs shell.ifs` with no option, prints the Offset/Size/Name table and a
  `Checksums: image=... startup=...` line; "This program uses the OpenSSL library for cryptography services"; and
  dumpifs "checks for a valid QNX license key before performing any operation".

## 3. The change (commit `0fa1520`): the listing step only
- The three listings (clone, trial, E1) are the plain form, `dumpifs output/ifs.bin`, which names neither `-V` nor
  `-m`; the steps are renamed `dumpifs-list-*`.
- The trial's listing comparison (t1) leaves out the listing's `Checksums:` line, which sums the image's bytes: the
  bytes differ between the two builds (section 1) and are already compared as data. The two Checksums lines are
  recorded as data (`trial_ifs_checksums`). Any other difference still makes `trial=DIFFERS`, and the diff of the two
  listings is kept as `~/s02-scratch/trial-cmp/list-diff.txt`. The E1-against-clone listing (data) is compared the
  same way.
- A record line says the digest check was not run, and why: `digest_check=not_run reason=dumpifs -V asked the SDP's
  qcrypto library for a digest, which is not set up on this host (...); -m is not used either`. The files' contents
  are compared, as before, by the SHA-256 of what `dumpifs -x` extracts (t2), and the build files by t3.
- Unchanged: `dumpifs -x` (step 3), every other step, the block `q1/block-q1.sh` (`6c0cedc9...`, still listed, R302)
  and its `uses` file `q1/e1-run.sh` (`baa7b821...`). `e1-run.sh` and `e1_readout.py` read only `trial=SAME` and
  `build_q1=OK` from the record (grep, this session), so the renamed steps and lines change nothing for them.
- `bash -n` passes. The whole diff (`q1b/build-q1.diff`, GNU `diff -U0`, 34 changed lines; build-q1.sh is now SHA-256
  `369709fa9693590378f28219f0b1df1a602782f4c3fdf95c938478a2e65285b0`):

```
# S-02 NEXT 42 (R302): GNU diff -U0 of docs/evidence/S-02/q1/build-q1.sh, committed at 88fa041 (sha256 76a418997e944973e4a3ee8d177dda534098d349c6cc48ac96ce662a55642a46) against this change (sha256 369709fa9693590378f28219f0b1df1a602782f4c3fdf95c938478a2e65285b0)
# $ diff -U0 --label build-q1.sh@88fa041 --label build-q1.sh@R302 <committed copy> docs/evidence/S-02/q1/build-q1.sh
--- build-q1.sh@88fa041
+++ build-q1.sh@R302
@@ -24,2 +24,3 @@
-# The trial (plan section 2.2): TRIAL=SAME when, between clone/build/image and image-trial, (1) `dumpifs -V -` of
-# ifs.bin prints the same listing, (2) every file `dumpifs -x` extracts has the same SHA-256 and the same file list,
+# The trial (plan section 2.2): TRIAL=SAME when, between clone/build/image and image-trial, (1) `dumpifs ifs.bin`,
+# the plain listing, is the same but for its Checksums line (R302, step 3 below), (2) every file `dumpifs -x`
+# extracts has the same SHA-256 and the same file list,
@@ -186,2 +187,10 @@
-run_in "$C/build/image" dumpifs-V-clone mki "$DUMPIFS" -V - output/ifs.bin
-run_in "$T" dumpifs-V-trial mki "$DUMPIFS" -V - output/ifs.bin
+# R302: the plain listing, not `-V -`. In the first run (at aa37e32) `-V -` printed the table's header entries and
+# stopped at the image's first file with "dumpifs: qcrypto_digest_request() failed: library not initialized" (rc 1):
+# the comma-separated listing asks the SDP's qcrypto library for a digest, which is not set up on this host. The plain
+# form names no listing or checksum option (the SDP's dumpifs usage text: "%C [option...] image_file_system_file
+# [name...]"; -V "Output a comma-separated listing", -m "Display MD5 Checksum"; the QNX 8.0 Utilities Reference,
+# dumpifs, whose example prints the Offset/Size/Name table and a Checksums line). That Checksums line sums the
+# image's bytes, which differ between two builds and are compared as data below (trial_bytes): it is left out of the
+# comparison and recorded as data. Any other difference makes trial=DIFFERS, with both listings and their diff kept.
+run_in "$C/build/image" dumpifs-list-clone mki "$DUMPIFS" output/ifs.bin
+run_in "$T" dumpifs-list-trial mki "$DUMPIFS" output/ifs.bin
@@ -203 +212,4 @@
-[ -s "$L/dumpifs-V-clone.txt" ] && [ -s "$L/dumpifs-V-trial.txt" ] || stop "a dumpifs listing is empty"
+nock() { grep -v '^Checksums:' -- "$1" > "$2"; }   # a listing without its Checksums line (R302)
+nock "$L/dumpifs-list-clone.txt" "$X/list-clone.txt"
+nock "$L/dumpifs-list-trial.txt" "$X/list-trial.txt"
+[ -s "$X/list-clone.txt" ] && [ -s "$X/list-trial.txt" ] || stop "a dumpifs listing is empty"
@@ -205 +217,2 @@
-t1=$(same "$L/dumpifs-V-clone.txt" "$L/dumpifs-V-trial.txt")
+t1=$(same "$X/list-clone.txt" "$X/list-trial.txt")
+[ "$t1" = same ] || diff -- "$X/list-clone.txt" "$X/list-trial.txt" > "$X/list-diff.txt"
@@ -208 +221,3 @@
-rec "trial_ifs_listing=$t1 (dumpifs -V -, $(wc -l < "$L/dumpifs-V-clone.txt") lines)"
+rec "trial_ifs_listing=$t1 (dumpifs ifs.bin, the plain listing without its Checksums line, $(wc -l < "$X/list-clone.txt") lines)"
+rec "trial_ifs_checksums clone=[$(grep '^Checksums:' "$L/dumpifs-list-clone.txt" | tr '\n' ' ')] trial=[$(grep '^Checksums:' "$L/dumpifs-list-trial.txt" | tr '\n' ' ')] (data, not decisive: they sum the image's bytes)"
+rec "digest_check=not_run reason=dumpifs -V asked the SDP's qcrypto library for a digest, which is not set up on this host (the first run at aa37e32: qcrypto_digest_request() failed: library not initialized; R302); -m is not used either; the files' contents are compared by the SHA-256 of what dumpifs -x extracts (trial_ifs_files)"
@@ -255,2 +270,3 @@
-run_in "$E" dumpifs-V-e1 mki "$DUMPIFS" -V - output/ifs.bin
-rec "e1_ifs_listing_vs_clone=$(same "$L/dumpifs-V-clone.txt" "$L/dumpifs-V-e1.txt") (data: e1's files are on the disk, not in the IFS)"
+run_in "$E" dumpifs-list-e1 mki "$DUMPIFS" output/ifs.bin
+nock "$L/dumpifs-list-e1.txt" "$X/list-e1.txt"
+rec "e1_ifs_listing_vs_clone=$(same "$X/list-clone.txt" "$X/list-e1.txt") (data: e1's files are on the disk, not in the IFS; both listings without their Checksums line)"
# diff exit=1
```

## 4. Tries
- **dumpifs in the sandbox: not possible** (`q1b/dumpifs-try.txt`): the plain listing on the first run's
  `~/s02-scratch/clone/build/image/output/ifs.bin` (read-only, an environment built for it) printed "You don't have a
  valid license for this product ... license check failed", rc 129. The sandbox does not give dumpifs the licence, and
  CLAUDE.md lets nothing but a listed block run unsandboxed, so neither the plain listing nor `-x` could be tried.
- **The new comparison** (`q1b/compare-try.sh`, record `q1b/compare-try.txt`): `nock()` and `same()` read from
  `build-q1.sh` itself, on two synthetic listings in the first run's table form: listings that differ only in their
  Checksums line give `t1=same` and no diff; one changed row gives `t1=differ` and the diff kept: `compare-try=PASS`.
- **UNVERIFIED until the owner's run:** that QNX 8.0's plain listing asks for no digest; its exact lines (any line
  other than Checksums that differs between two builds makes `trial=DIFFERS`, and the run stops with the listings and
  their diff kept); that `dumpifs -x` needs no digest either (if it does, the run stops at `dumpifs-x-clone`).

## 5. The owner's second run
In the Ubuntu terminal app (not VS Code's: R43), at the repository root, with a clean tree at HEAD (this note's commit
or a later ruling commit), one command at a time:
1. `mv ~/s02-scratch ~/s02-scratch-try1` (the first run's folder is kept, R302; then `ls ~/s02-scratch` must print
   "No such file or directory").
2. `. ~/qnx800/qnxsdp-env.sh`
3. `unset MAKEFLAGS` (`qnxsdp-env.sh` sets it and the build refuses it; R301)
4. `bash docs/evidence/S-02/q1/build-q1.sh HEAD` (step B as `stop-q1.md` section 3 says). It should end with
   `trial=SAME` and `build_q1=OK`; if it stops or prints `trial=DIFFERS`, please send its last lines and, if it exists,
   `~/s02-scratch/trial-cmp/list-diff.txt`.
5. `tools/loop/run-block.sh docs/evidence/S-02/q1/block-q1.sh` (step Q, unchanged; it refuses to boot unless the
   record says `build_q1=OK` and `trial=SAME`).
Then the builder: `python3 -I -B docs/evidence/S-02/scratch/e1_readout.py --rev 88fa041 --run
~/s02-scratch/runs/e1-<UTC>` into `e1/readout.txt`, with the run and build records in `e1/records/`; the report names
`~/s02-scratch-try1` (R302).

## 6. Suite
- Before `0fa1520`: `suite-q1b1.txt` (host 1560 + tools, hero 56, 0 skipped, exits 0).
- Before this note's commit: `suite-q1b2.txt` (its lines are in the commit message).
