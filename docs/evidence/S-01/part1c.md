# S-01 part 1c: the vmdk snapshot fix, the sleep=off finding, and the F3/F4 pre-run (R216)

Builder: Opus 5.5. This record covers:
- the F1 + F2 results (`part1b-finish.md`);
- the qcow2 fix for the snapshot steps;
- the three 120 s trials that found the `sleep=off` cause (R216);
- the correction to `prerun-part1b.md` §1;
- the new throwaway copy `s01-rr-1c.sh`, its sandbox trial, and the owner blocks F3 + F4.

Every trial below is labelled "trial, not evidence". Command outputs are in the files named next to each claim, with
`$HOME` written as `~`.

## 1. F1 + F2 (records in `part1b/f2/`; every file listed with its size and SHA-256 in `part1b/f2/listing.txt`)
| Step | exit | wall | serial | What happened |
|---|---|---|---|---|
| Rs2p (shift 2, `sleep=off`, 900 s cap) | 124 | 843,596 ms | 0 bytes | `replay.bin` 67,612 bytes; stderr `terminating on signal 15 … (timeout)` |
| Ssauto (auto, `sleep=off`, vmdk-backed overlay) | 1 | 1,023 ms | 0 | stderr: `The vmdk format used by node '#block360' does not support live migration` / `Could not create snapshot for icount record` |
| health-Ssauto | — | — | — | H0 FAIL (no serial log); H1-H3 INCONCLUSIVE |
| Qsauto | 1 | 1,009 ms | 0 | `Snapshot 'init' does not exist in one or more devices` / `Could not load snapshot for icount replay` |
| compare-Ssauto-Qsauto | — | — | — | INCONCLUSIVE (logs missing) |
| decode Ssauto | refused | — | — | "Ssauto has no ktrace/M5.kev"; no folder made |
| G Ssauto | refused | — | — | "run decode Ssauto first (no simd base)"; the folder holds an overlay copy and no summary |

`stopped_by=guest` on these steps means only "QEMU had already ended" (`part1b-finish.md` §2). Rs2p ended at 94% of
its cap; Rs0 and Rs1 ended at 95% and 94% of theirs. The cause is UNVERIFIED.

**R216:** every part-1b fixed-shift result (Rs0, Ps0, Rs1, Rs2p) is confounded by `sleep=off` (§3) and is not
evidence about fixed shift.

## 2. The qcow2 fix for the snapshot steps
**The disk.** `qemu-img info --backing-chain` on Ssauto's overlay showed the chain: the qcow2 overlay, then
`disk-qemu.vmdk`. The vmdk is a `monolithicFlat` descriptor with one extent, `RW 302329 FLAT "disk-qemu" 0`, over the
154,792,448-byte raw data file.

**What the installed QEMU 8.2.2 confirms:**
- `strings qemu-system-x86_64` holds the message template `The vmdk format used by node '%s' does not support live
  migration`. The same template exists for vdi, qcow, vhdx, vpc, vvfat (rw) and Parallels; qcow2 and raw are not
  among them.
- `images.html`, "VM snapshots": "you must have at least one non removable and writable block device using the
  qcow2 disk image format" (the overlay met that).
- `replay.html`, "Snapshotting": "snapshot flag of the disk image must be removed to save the snapshots in the
  overlay".

**UNVERIFIED:** that savevm refused because the vmdk node blocks migration. This is inferred from the order of the
two messages.

**The fix** is `scratch-copies/s01-rr-1b-q.sh`, SHA-256 `9402ad11b5af4c23aceb1c0158e4210ec48227c333cd9b547d3fe4bfcf774db1`.
Its full diff against `s01-rr-1b.sh` (`c3278523…`) is in `part1c-diff-q.txt`. The new step `qsetup`:
- converts the vmdk to `~/s01-scratch/image-q/disk-qemu.qcow2`;
- passes only if all of these hold:
  - the extent check;
  - `qemu-img compare` exits 0 and prints `Images are identical.`;
  - the virtual sizes are equal;
  - the raw contents' SHA-256 equals the SHA-256 of `disk-qemu`;
- records `qemu-img compare -s` but does not judge it;
- writes the copy's hash only if everything passed.

The snapshot steps put their overlay on that copy, check its hash before and after each run, and list
`qemu-img snapshot -l` in `snapshots.txt`.

**The sandbox trial** (`part1b/qtrial/sandbox-trial-raw.txt`, `part1b/qtrial/sandbox-qsetup-setup.txt`):
- **`qsetup=OK`:**
  - `Images are identical.`;
  - both virtual sizes 154,792,448;
  - the raw contents' SHA-256 `cc1cca6c…5a559` equals that of `disk-qemu`;
  - strict mode reported `Offset 4096 block status mismatch!`, an allocation difference, recorded only;
  - the qcow2 copy is 68,550,656 bytes, SHA-256 `6338a670…1bca`.
- **Ssautoq could not start QEMU in the sandbox:** `-monitor unix:…: Failed to create Unix socket: Operation not
  permitted`. The sandbox refuses AF_UNIX sockets; a one-line Python `socket(AF_UNIX)` fails the same way. The
  builder's own notes already recorded this limit, so proposing a sandbox QEMU trial was the builder's error.

## 3. The three owner trials (120 s each; records in `part1b/qtrial/`)
Each trial ran from a copy in `part1b/qtrial/scripts/`, in its own fake HOME under `build/s01/qtrial/`. Each copy
differs from the one before only as stated.

| Trial | Script (SHA-256) | Only change | `-icount` | Result |
|---|---|---|---|---|
| owner `sleep=off` | `s01-rr-1b-q-trial120.sh` (`c1c34cc2…`) | `s01-rr-1b-q.sh` with Ssautoq's `tmo=3600` → `tmo=120` | `shift=auto,sleep=off,rr=record,…,rrsnapshot=init` | exit 124 at 110,897 ms; serial 838 bytes `4feb59dd…`, `cmp` identical to Rs1's; `replay.bin` 25,208,070; snapshot `init` created; `image_after=OK` |
| T1 | `s01-rr-1b-q-trial120-nosleep.sh` (`7d18558b…`) | `sleep=off` removed (record and replay lines; `env.txt` label) | `shift=auto,rr=record,…,rrsnapshot=init` | exit 124 at 111,020 ms; serial 1,690,802 bytes `9299ffa4…`. Boot passed the disk (`Path=0 - Intel 82371SB`, line 11) and reached `=== CRASHLAB BEGIN lab_test`. TEST M1 FAIL, M2 FAIL, M3 PASS, M4 FAIL before the cap. `replay.bin` 37,308,786; max RSS 515,048 KB; `image_after=OK` |
| T2 | `s01-rr-1b-trial120.sh` (`7a791571…`) | `s01-rr-1b.sh` with the Rs records' `tmo=3600` → `tmo=120` | `shift=auto,sleep=off,rr=record,…` (part 1's R1 line plus `sleep=off`) | exit 124 at 112,908 ms; serial 838 bytes `4feb59dd…`, as Rs1 (`Unable to access /dev/hd0`); `replay.bin` 25,503,492 |

Notes on the table:
- **T1's QEMU line** equals the owner trial's except for the one word `sleep=off`. **T2's** equals part 1's R1
  `command.txt` except for the added `sleep=off`. Both were checked word by word on the runs' own `command.txt`
  files, in `part1b/qtrial/word-diffs.txt`, which also holds the serial hashes and T1's boot and TEST lines.
- **T1's four TEST lines** have the same verdicts as part 1's R1 and R2 recordings (M1 FAIL, M2 FAIL, M3 PASS,
  M4 FAIL). They are a trial cut at 120 s, not evidence of any verdict.
- **R216:** `sleep=off` alone stops this image finding its disk. The mechanism is UNVERIFIED.

**The two `init` entries.** In the owner trial and in T1, `qemu-img snapshot -l` lists ID 1 `init` with 13 MiB of
VM state and ID 2 `init` with 0 B, both at ICOUNT 0 and the same second.
- A possible reading: the QEMU line has two `-drive`s ending in the same qcow2 file, `img-direct` and the
  `img-blkreplay` filter, and `images.html` says the VM state goes to the first qcow2 writable device while a disk
  snapshot is made "in every disk image". One savevm would then leave one entry with the VM state and one without.
  This reading is UNVERIFIED.
- Whether the replay's loadvm picks the right entry is decided by F3's Qnautoq (R216).

## 4. Correction to `prerun-part1b.md` §1 (not edited; R216)
`prerun-part1b.md` §1 says, from the man page, that "the default if icount is enabled is sleep=off" and "Part 1
therefore ran with sleep off". **That is wrong for this binary.** The evidence:
- **The man page** (`man qemu-system-x86_64`, `-icount`) says "With sleep=on, the virtual time will jump to the next
  timer deadline instantly … The default if icount is enabled is sleep=off. sleep=on cannot be used together with
  either shift=auto or align=on."
- **The binary's strings** say the opposite: `align=on and sleep=off are incompatible` and
  `shift=auto and sleep=off are incompatible`. No string pairs `sleep=on` with an incompatibility. QEMU still
  accepted `shift=auto,sleep=off` without that message; why is UNVERIFIED.
- **Behaviour:** T1 and T2 show `sleep=off` is not what part 1 ran with. Part 1's R1 had no sleep option and booted;
  the same line with `sleep=off` does not.

What the default actually is cannot be settled from the installed files (UNVERIFIED). From here on no QEMU line has a
`sleep` option (R216).

## 5. The new copy `s01-rr-1c.sh`
**The file:** `scratch-copies/s01-rr-1c.sh`, SHA-256 `d338fc19d4e4ebf1fdd55c5a2aa302e2372d356453c8f23bc746089e6fab37b4`.
Its full diff against `s01-rr-1b-q.sh` (`9402ad11…`) is in `part1c-diff-1c.txt`.

**What changes**, and nothing else:
1. **No sleep option.** `sleep=off` is gone from the record line and the replay/gdb line. `env.txt` writes
   `sleep_option=none`.
2. **New step names** ("n" for no sleep option):
   - F3: `Snautoq`, `Qnautoq` and `G Snautoq`, on the qcow2 copy (`qsetup` unchanged).
   - F4: records `Rn0`, `Rn1`, `Rn2` (and `Rn<S>b`, `Rn<S>c`) with the 3600 s cap; replays `Pn…` with 7200 s.
   - Every s-named step (Rs, Ps, Ss, Qs, Ssautoq, Qsautoq) is refused ("unknown step"), and so are `Rnauto` and
     `chain`. G accepts only `Snautoq`.
3. **`completed STEP`.** Complete means the summary's `end_marker_lines=1`, `TEST M1`…`M5` each exactly once (CR
   stripped), and exactly one `TESTS total=5` line. It prints the reason and returns 0 only when complete.
4. **`sweep` (F4) in place of `chain`.** For shifts 0, 1 and 2:
   - it runs the record `Rn<s>`;
   - only if `completed Rn<s>` says complete, it runs the replay `Pn<s>` and `compare Rn<s> Pn<s>`; otherwise the
     summary line says why the replay was skipped;
   - then `health Rn<s>`.

   Then `s01-1b.py select` with the committed HEALTH-LIMITS line goes into `runs/select-1c`; a skipped replay has no
   compare summary, which select reads as MISSING, not eligible. Then B3 for the candidate: `Rn<c>b`, `Rn<c>c`, each
   replayed only if complete. One line per step goes to `runs/sweep/summary.txt`.

   Like the chain, it refuses with a GIT_* variable set, without the committed limits line, or when folders of an
   earlier sweep exist. B4 is not in the sweep: F3 is B4. The two-CPU item stays "not attempted"; the builder reports
   it.

The messages still begin `s01-rr-1b:` and say "chain step". Those are inherited labels, left unchanged to keep the
diff small.

**The sandbox trial** is `trial-1c.txt`, from `bash docs/evidence/S-01/scratch-copies/s01-1c-trial.sh`
(SHA-256 `b5d2eb5b…`). No QEMU booted: every QEMU step fails at once on the socket in the sandbox.
- §3: the only `sleep=` left in the code is the refusal text for `chain`.
- §4-5: dry runs of every new step; the refusals listed above.
- §6, the QEMU lines word by word:
  - Snautoq equals the owner's T1 line (folder name mapped), with no difference;
  - Rn1, Pn1, Rn2 and Pn2 differ from part 1's R1, P1, R2 and P2 only in `shift=auto` → `shift=1` / `shift=2`.
- §7, `completed` on real folders:
  - complete: N1, N1b, R1, R2, P1;
  - not complete: Rs1 and G (no end marker), Rs0 (no serial log), T1 (no end marker), and a missing step.
- §8, `completed` on seeded copies of N1, each with one change:
  - unchanged: complete;
  - a duplicated M3, a missing M5, two TESTS lines, `TESTS total=4`, or no end marker: each not complete;
  - CRLF line ends: complete.
- §9, the sweep end to end in a fake HOME:
  - every record fails at once (exit 1, socket);
  - every replay is skipped with its reason; every health is H0 FAIL;
  - `select-1c` gives `candidate=none`, all `compare=MISSING`; B3 is skipped;
  - every record's `-icount` has no sleep option;
  - a second sweep refuses (folders exist); a sweep with `GIT_TRIAL=1` refuses and makes no folder.
- §10: the sweep's dry run with no candidate and with candidate 1. The second shows B3 = Rn1b, Pn1b, compare,
  health, then Rn1c, and so on.

**Not tested in the sandbox: the replay branch after a complete record.** No record can complete there. The branch
calls the same function as `completed`, which §7-8 test. UNVERIFIED until F4.

**Seen, cosmetic, inherited:** a step whose QEMU leaves no serial log prints
`serial.raw.log: No such file or directory` (the `2>/dev/null` comes after the `<` redirect); `tests=none` is still
correct.

## Owner block F3 + F4, check first (about 1 minute)
In the Ubuntu terminal app, from the repository root:
```
cd ~/dev/crashlab
git log -1 --format=%h; git status --short | head
env | grep -o '^GIT_[^=]*'
pgrep -a qemu-system
ls -d ~/s01-scratch/image-q ~/s01-scratch/runs/Snautoq ~/s01-scratch/runs/Rn0 2>&1
cp docs/evidence/S-01/scratch-copies/s01-rr-1c.sh ~/s01-scratch/bin/s01-rr-1c.sh
sha256sum ~/s01-scratch/bin/s01-rr-1c.sh ~/s01-scratch/bin/s01-1b.py
```
- **Expect:**
  - the commit that holds this file;
  - nothing from `git status`, the GIT_* grep or `pgrep`;
  - three "No such file or directory" lines from `ls`;
  - the hashes `d338fc19…` and `2958bd0a…`.
- **Stop if** anything differs.

## Owner block F3 + F4, the runs (one paste; each line runs even if the one before failed)
```
cd ~/dev/crashlab
. ~/qnx800/qnxsdp-env.sh
S=~/s01-scratch/bin/s01-rr-1c.sh; C=~/s01-scratch
bash $S qsetup 2>&1 | tee $C/console-qsetup.txt
bash $S Snautoq 2>&1 | tee $C/console-Snautoq.txt
bash $S health Snautoq 2>&1 | tee $C/console-health-Snautoq.txt
bash $S Qnautoq 2>&1 | tee $C/console-Qnautoq.txt
bash $S compare Snautoq Qnautoq 2>&1 | tee $C/console-compare-Snautoq-Qnautoq.txt
bash $S decode Snautoq 2>&1 | tee $C/console-decode-Snautoq.txt
bash $S G Snautoq 2>&1 | tee $C/console-G-Snautoq.txt
bash $S sweep 2>&1 | tee $C/console-sweep.txt
```
**What each step needs before it runs:**
- the snapshot steps refuse without `qsetup=OK`;
- `decode` refuses without a matching M5 `.kev`;
- `G` refuses without the decode;
- `sweep` refuses with a GIT_* variable set and starts its own steps, one QEMU at a time.

**Time (UNVERIFIED):**
- F3: part 1 measured about 2.5 minutes per `auto` record and 7 per replay; G was 10-30 minutes.
- F4: the fixed-shift speed without `sleep=off` is unknown, because the part-1b runs are confounded. The caps bound
  it:
  - 3600 s per record;
  - 7200 s per replay, run only after a complete record;
  - up to 5 records and 5 replays, so at most about 15 hours, if every step ran to its cap.

**Disk:** a few GB (part 1's recordings were about 134 MB; the T1 snapshot overlay was 22.8 MB after 120 s). The
script refuses below 10 GiB free.

**Memory:** one QEMU at a time, about 0.5 GB.

## Expected readings
- **`qsetup`:** `qsetup=OK`, with `Images are identical.` and equal contents hashes. The qcow2 copy's own hash may
  differ from the trial's.
- **Snautoq:**
  - `exit=0`, `end_marker_lines=1`, a `TESTS total=5` line, `image_after=OK`;
  - `snapshots.txt` lists `init`, probably twice as in T1;
  - health against both limits, reported as it comes out.
- **Qnautoq:** no `Snapshot 'init' does not exist` and no loadvm error; `compare` gives IDENTICAL, DIFFERENT or
  INCONCLUSIVE, whichever it is.
- **`decode`:** `result=ok` with `on_tick_vaddr`.
- **`G`:** `reverse_step=PASS|FAIL|INCONCLUSIVE` by R213's rule.
- **`sweep`:** one line per step; `select-1c` says `candidate=` a shift or `none`; B3 only for a candidate.

## After the owner's runs (builder)
- **Read every new folder** and copy the small records to `docs/evidence/S-01/part1c/`.
- **The R212 driver** on each recording with a serial log, labelled "checker-v7 rules, run gate not run".
- **The two-CPU line:** "not attempted", with its quote.
- **A1 table and `report.md`**, including:
  - the confounded part-1b results and the lesson R216 states;
  - this correction;
  - the trials, labelled "trial, not evidence".
- **Then the suite, and the commit in a separate step.**
