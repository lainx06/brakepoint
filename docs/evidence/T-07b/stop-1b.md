# T-07b stop 1b: block B's files, E3's readout and their tries (NEXT 74, R340)

Builder: Opus 5.5 / xhigh, a fresh session in a shell that had not loaded the SDP (`compgen -e | grep -c '^QNX_'`
printed 0, at the start and again before the tries were recorded), HEAD `3f424e3` (the owner's commit of R339 and
R340). **Compaction: auto, once, at step 3**: the session's summary ends with the readout and its tries written but not
yet run; the messages kept after it ran the tries, made B2's edits and generated `build-e3b.sh`. After it (R339) the
session re-read `next-74.txt` and R340 at once, and R328, the card's "Don't", R332, R334 and the resume note only before
writing this file (late; nothing in them changed a draft). Nothing here booted or ran QEMU, and no SDP program but
`ntox86_64-gcc`, `ntox86_64-readelf`, `ntox86_64-objcopy` and one refused `secpolcompile` ran. No verdict on E3: every
readout line below is a `TRIAL` line on host-made data or on block A run 2's learning row.

## 1. The owner's command (R317 item 2), once the lead lists the block
In the Ubuntu terminal app, from the repository root, at the commit that holds this file, with the SDP loaded
(`. ~/qnx800/qnxsdp-env.sh`), `unset MAKEFLAGS`, Docker Desktop quit:
```
bash docs/evidence/T-07b/build-e3b.sh HEAD && tools/loop/run-block.sh docs/evidence/T-07b/block-e3b.sh
```
The block's SHA-256 for `_lead/APPROVED.txt`: `c4b66139f03e83e4882397619be6c367486336a7e27747236865a3ca08e1d7b9`
(`block-e3b.sh`); its one `uses` file is `e3b-run.sh` (`3b11bc7d…`, named in the block). Scratch goes under
`~/t07b-scratch/e3b/` (refused if it exists; block A's `~/t07b-scratch/e3a*` folders are not read). Both outputs go to
the lead. Then the builder, in the sandbox: `python3 -I -B docs/evidence/T-07b/e3/readout.py --rev <this commit> --run
~/t07b-scratch/e3b/runs/e3-<UTC>` (it refuses unless its own blob at that commit is the file run, `script_at_rev=same`).
`# timeout: 1800` (the run's QEMU keeps the matrix's own 1200 s timeout); expected 2-4 minutes, UNVERIFIED: block A
run 2 took 48 s from `start_utc=2026-12-02T19:33:54Z` to `end_utc=2026-12-02T19:34:42Z` (`e3a/run2/readcheck.txt`
line 35) for its boot and one row; block B has three rows.

## 2. The files (NEXT 74 step 2)
- **`e3/e3-type-b.txt`, R340's P1.** A 7-line header (an empty line and six comment lines), then
  `read-stop.md` lines 159-196 at `dc1fccd` byte for byte, written by a `python3 -I -B -c` program that read the blob
  with `git cat-file blob dc1fccd:docs/evidence/T-07b/read-stop.md`, asserted that lines 158 and 197 are the code
  fences, and took the lines between. `read-stop.md` is unchanged since (`git diff --stat dc1fccd HEAD --
  docs/evidence/T-07b/read-stop.md` printed nothing). Checks: `stop1b/diff-b2-and-p1.txt` (`diff <(sed -n '8,$p'
  e3-type-b.txt) <(git show dc1fccd:...read-stop.md | sed -n '159,196p')`: no output, exit 0), and the build's own
  check below, shown failing on planted copies (section 3). Its 37 statement lines (comments set aside): `type
  default__ham;`, `derive_type default ham default__ham;`, `type default__ham__run;`, `allow_attach default__ham {...}`,
  `allow default__ham self:ability {...}`, `derive_type default__ham run default__ham__run;`, two `allow
  default__ham__run self:ability {...}` and `derive_type default__ham__run ctl default__ctl;`. Nothing whose subject is
  `default` or `default__ctl`, nothing naming a plant device.
- **B2.** Comments only: `e3/e3_launch.c` lines 6-7, 16, 18, 161 and 186 now name `default__ham__run` (with R340);
  `e3/e3-type-a.txt` lines 5-7 say the launcher runs as `default__ham__run`, so block A never used its line 10. Each
  file keeps its line count (256, 10), so line numbers cited in earlier records still hold. `stop1b/diff-b2-and-p1.txt`
  holds both `diff -U0`s; `stop1b/samecode-try.txt` shows the code unchanged (section 3).
- **`build-e3b.sh`** is `build-e3a.sh` with block B's inputs, made by a counted-replacement program (each old text
  must occur the stated number of times) and then two hand line-splits; `stop1b/diff-build-e3a-to-build-e3b.txt` is
  the whole `diff -U0` (25 hunks). The changes: the header; names (`~/t07b-scratch/e3b`, `build-e3b.txt`, `rows-e3.txt`,
  `e3-type-b.txt`, image `e3`, `build_e3b=`); `read-stop.md` added as a tracked, recorded input (`P1_SRC`); step 4's old
  one-line check (`type default__ham;` once) replaced by R340's checks: the part's lines 8-45 equal `read-stop.md`
  lines 159-196 (`cmp`); its statements (comments set aside, written to `driver/e3-part-statements.txt`) hold each of
  R340's five `type`/`derive_type` statements exactly once and no other, and no rule whose subject is `default` or
  `default__ctl`; then the record lines `e3_part=...` and `e3_part_checks=...`; step 5 keeps the clone manifest's
  mkqnximage words unchanged (exactly one `--secpol=secure`, no other `--secpol=` word: the policy enforced) and records
  `e3_secpol=secure`. `trial_of` (S-02's `build-q4b.sh` lines 269-445) and every other line are unchanged (no hunk
  between lines 195 and 462 of `build-e3a.sh`).
- **`e3b-run.sh`** is `e3a-run.sh` with block B's names, `e3_secpol=secure` in place of `=open`, and one new check: the
  build record holds one `e3_part=` line of the form above and one `e3_part_checks=` line
  (`stop1b/diff-e3a-run-to-e3b-run.txt`). **`block-e3b.sh`** is `block-e3a.sh`'s form (one boot, `e3b-run.sh e3`), its
  header naming the three rows (`stop1b/diff-block-e3a-to-block-e3b.txt`).
- **`e3/readout.py`**: per row of `rows-e3.txt`, `E3ROW <L> N= killed_pid= armed_before_N= complete= ham_ran=`, then
  (a)-(d) with the values behind them, the data line (c − N, `R_regain` and its margin by R332 Q-L5, the largest
  lateness from N to c, the runner's end and EXIT fields, the launcher's fields, DENIED lines, other CLIENT pids) and a
  `why` line for each missing fact; `E3=...` last, in R332 Q-L4's order. Its docstring states every pattern. R340's
  log patterns are matched whole (`re.fullmatch`) on lines with one trailing `\r` removed. Its readings are listed in
  section 6 for the lead.
- **Tries' scripts:** `e3/readout_tries.py`, `try-e3b.sh`, `e3/samecode_try.sh` (section 3).
- `e3/e3_autorun.sh` is not changed: its line 3 names only `build-e3a.sh`, though block B's build stages it too (a
  comment; changing it would change the staged file block A ran).

## 3. Tries (NEXT 74 step 3), each command's record in `docs/evidence/T-07b/stop1b/`
- **Readout:** `python3 -I -B docs/evidence/T-07b/e3/readout_tries.py` (`readout-tries.txt`, exit 0, last line `52 of
  52 tries gave what they should; not met: none`). Part 1: the readout's line patterns on every CLIENT, CYCLE, TRACE,
  ACCEPT and WRITER line of block A run 2's excerpt (6, 401, 401, 145, 2 lines, none unmatched), and its row facts on
  that real row, wanted as `read-stop.md` section 2 states them (killed 794650, HAM pid 778261, `ham_ran=1`, `armed=1`,
  `complete=1`, (a)-(d) 0, new pid 798744, one died line, `Restarted:` next, one launcher record with ppid = HAM,
  `result=refused:type_not_default__ctl`) and 14 data fields. Part 2: every host-made line of the checked kinds has a
  form seen in that excerpt or one of two forms taken from the C source (`LEFTOVER`, and `E3LAUNCH` with
  `type=default__ctl ... result=exec`). Part 3: 30 seeds on a host-made three-row log in E3's form: the base (PASS);
  each of R328's three (another type, no WRITER open, no ACCEPT after N), uid 0, one CLIENT line alone of another type,
  a WRITER close before the ACCEPTs, new pid equal to the killed one, no `Restarted:`, `Restarted:` not right after
  `died`, `died` twice, access `r` only, `result=refused:...`, ppid not HAM's (each FAIL for that row); HAM's log
  missing, every `ham_connect` failed (`"HAM did not run"`); `SUMMARY complete=0`, `armed_ns` 1 ns after CYCLE N's
  `wall_ns`, the launcher record missing while HAM's log shows the restart, a failed HAMCALL, a missing or out-of-order
  log line, two F2 FAULT lines, `ARM ... result=FAILED`, a row's sections missing (INCONCLUSIVE for that row); a FAIL
  row beside an incomplete one (FAIL, Q-L4); the runner ending rc=3 with `user_gone=0` and an escaped pid but every
  record present (still `complete=1`, PASS: R340); three input faults (`"inputs"`). Part 4: 14 code mutants of
  `readout.py`, each caught by its named seed.
- **Block B's scripts:** `bash --norc docs/evidence/T-07b/try-e3b.sh` (`try-e3b.txt`, exit 0, `48 of 48 tries gave the
  line they should`; the record it made is `try-build-e3b.txt`). Part 1, NEXT 69's form: `build-e3b.sh HEAD` ran whole
  and unchanged in a clone (HEAD plus this stop's four build inputs, committed in the clone only) under `env -i` with
  stand-ins for make, qcc, ntox86_64-gcc, dumpifs and mkqnximage and the SDP's own ham, hamctrl and libham.so.2 (A2 on
  the real bytes): rc 0, `build_e3b=OK` last, one `a2_sdp=PASS`, `trial=SAME`, `e3_secpol=secure` once, the mkqnximage
  line with `--secpol=secure` and no `=open`, the `e3_part=` line (`statements: 37 lines`), the staged policy equal to
  the lab's file then `e3-type-b.txt`, the staged image name `e3`, rows and launcher source as committed, no real path.
  Part 2: `e3b-run.sh` lines 43-63 and 43-69 on that record (checks passed), lines 43-56 on 13 planted copies (one
  unchanged: passed; 12 each refused with its own line: policy mode open or twice, `build_e3a=OK` last, a line after
  `build_e3b=OK`, `trial=DIFFERS`, `e3_part=` missing, naming `e3-type-a.txt`, naming lines 159-195, twice,
  `e3_part_checks=` missing, `a2_sdp=PASS` missing, another controller) and on block A's trial record (refused). Part 3:
  the P1 check cut from `build-e3b.sh` (lines 487-516) passes the committed part and stops on six planted copies (a byte
  of P1, its last line dropped, a rule on `default`, a rule on `default__ctl`, a sixth `derive_type`, a plant device
  named in a comment). Part 4: `build-e3b.sh` with no argument (usage) and with HEAD here (refused: the repository has
  changes); `e3b-run.sh e3l` (usage) and `e3` under an empty HOME (refused: no build record; the HOME still empty);
  `~/t07b-scratch/e3b` absent before and after; the `uses` hash equal to `e3b-run.sh`'s; `# timeout: 1800`;
  `tools/loop/run-block.sh --check-only` refused only for the block not being in `_lead/APPROVED.txt` (6 run forms ok,
  0 deferred). Part 5, data: the record's line keys against block A's trial record differ only by the names above and
  the four new keys (`src_read-stop.md`, `e3_part_statements`, `e3_part`, `e3_part_checks`).
- **Readers:** `bash --norc docs/evidence/T-07b/e3/readers_try.sh green` (`readers-1b.txt`, exit 0, `18 of 18`):
  `rows-e3.txt` read as three rows equal to the file, `e3-ham.conf` as its seven values, the launcher's reader and
  argument check on the configuration file and HAM's arguments (`e3_launch.c` now differs from HEAD's blob in comments
  only; the cut ranges are the same lines).
- **Compile, under `env -i`:** `bash --norc docs/evidence/T-07/compile-try.sh docs/evidence/T-07b/e3/e3_rows.c
  docs/evidence/T-07b/e3/e3_launch.c` (`compile-try-1b.txt`, exit 0, `overall=OK`; ntox86_64-gcc 12.2.0, the lab's
  warning flags, `-c`).
- **Same code (B2):** `bash --norc docs/evidence/T-07b/e3/samecode_try.sh` (`samecode-try.txt`, exit 0,
  `overall=OK`): HEAD's and the working tree's `e3_launch.c`, compiled from the same path under `env -i`, give the same
  object (`fd31fb79…` both) and the same six allocated code and data sections; a seed (the tag `"ctl"` made `"ctm"`)
  changes `.rodata.str1.1`, so the comparison sees a change.
- **Policy compile:** `secpolcompile` on the trial build's policy copy (`secpolcompile-try.txt`, the command line
  first): `license check failed`, exit 129, no output file. So whether the policy copy compiles is UNVERIFIED here.

## 4. Faults found in this session's own work, fixed before the recorded runs
- `readout.py`'s key=value pattern took lower-case keys only, so the runner's `ROWEND ... N=` line gave no fields and
  three data values printed `none` (no fact or verdict used them). Found by a data try added to `readout_tries.py`
  (`real_row_e3l1_data`); the pattern now takes upper-case letters.
- `try-e3b.sh`, three faults of the try itself, each seen in a draft run: its wanted statement count (25, a guess; the
  file has 37, counted with `grep -v -E '^[[:space:]]*(#|$)' e3-type-b.txt | wc -l`); its line numbers for
  `e3b-run.sh`'s record checks (they end at line 56); and part 3's harness named the cut file by a path relative to the
  folder it had just left, and printed PASSED after the file failed to load, so the first draft showed `p1_real` met
  while nothing had run. The harness now names the file by its full path and stops if it is missing or fails to load.
- A draft of `secpolcompile-try.txt` left `timeout 300` out of its command line; the record was made again with the
  command as run.
- One edit of `build-e3b.sh` was sent as a heredoc to `python3 -` with `< /dev/null` after it; the later redirection
  won, the program read nothing and nothing changed (no `ok` printed). It was made with the editor instead.

## 5. UNVERIFIED (not run, not checked)
- Everything on the target: whether the policy copy compiles and boots enforcing (`secpolcompile` refuses in the
  sandbox); whether R340's P1 gives HAM and the launcher every ability they use when enforced (block A learned in open
  mode, which cannot show a need its mode serves another way: R322's lesson); whether the launcher's non-root
  transition into `default__ctl` is allowed (R334); whether three rows run in one boot as the driver intends, and how
  each row's restarted controller is ended before the next row (block A ran one row); the block's time.
- `build-e3b.sh`'s main path with the SDP's real programs (only with stand-ins here) and `e3b-run.sh`'s QEMU run (only
  its checks here: the sandbox has no SDP licence and no AF_UNIX for the monitor socket).
- The readout on a real block B serial log: tried on host-made sections and on block A run 2's one real row.

## 6. For the lead: the readout's readings (each is code in `readout.py`, shown by a seed)
1. **"The launcher's record is present when (a) holds" (R340, `complete`).** (a) itself needs the launcher record, so
   read literally the clause cannot fail. Read as: when HAM's log shows (a)'s two lines (the one `died` line for the
   killed pid and `Restarted:` next), the row's launcher section must hold an E3LAUNCH line, else `complete=0`
   (INCONCLUSIVE, seed `launcher_record_missing`; the mutant that drops it gives FAIL).
2. **An inputs gate before Q-L4's order:** `E3=INCONCLUSIVE "inputs"` when the run is not of E3's set-up (run.txt,
   one DONE line, `secpolgenerate: absent`, the od dumps of ham, hamctrl and libham.so.2 against the HAM record, the
   staged configuration file, rows and image name against the committed files, the driver's CONF lines). It can only
   turn a PASS or FAIL into INCONCLUSIVE.
3. **new_pid** is the one launcher record's pid when it is not the killed pid; (b)-(d) look for that pid only. (b)
   needs at least one CLIENT line of it and every one with the killed pid's uid, gid and type; (c) a WRITER open whose
   next line is that pid's CLIENT line for the motor, same tick, access `w` or `rw`, with those ids; (d) an ACCEPT at a
   tick > N inside that writer's session (before its WRITER close).
4. **Data only:** whether HAM's attach was for the killed pid (`attach_pid_is_killed`), DENIED lines, other CLIENT
   pids, the runner's exit status and EXIT fields (R340).

## 7. The suite
`timeout 3700 bash --norc docs/evidence/T-07b/suite-stop1b.sh` (`suite-read.sh` with this stop's names: R311's check
before, `make host-test` and `make hero-test`, the hash list of this commit's other files checked after, R305's
kernel-log check). Its records (`suite-stop1b-host.txt`, `-hero.txt`, `-times.txt`, `suite-stop1b-files.sha256`) and
the summary `suite-stop1b.txt` are written after this file and are not in the list below.

## 8. Files of this stop (SHA-256), but this file and the suite's records (section 7)
    12ec2684b508a6f617f2bb24c841f379167026da00446880270f3659100bd1e0  docs/evidence/T-07b/next-74.txt
    a5dc391bef53a199bef74db63dc5dc09211a435261b5fa6eec70b3fe306c0ecf  docs/evidence/T-07b/build-e3b.sh
    c4b66139f03e83e4882397619be6c367486336a7e27747236865a3ca08e1d7b9  docs/evidence/T-07b/block-e3b.sh
    3b11bc7d67f0b6e489932c6a37e7c1b3d1b881d68173e23ed6899c513a249998  docs/evidence/T-07b/e3b-run.sh
    d1532d70ce8bb591a4c222f95667e9e8e0deb9cd07b31c6982a073cfc1d5b8da  docs/evidence/T-07b/try-e3b.sh
    ecb2bf7ecce90d9779dedf50cd8c5f6f0509288980349ea574805a8620c63add  docs/evidence/T-07b/suite-stop1b.sh
    186deb0b8d49c9052372b551b7a46936a9b9df02a58e27f6c8a453364b09691c  docs/evidence/T-07b/e3/e3-type-b.txt
    867b10c33f7d14bb88868c5c624f4ed2bad0f0f52cb68192a5d85eae92518141  docs/evidence/T-07b/e3/e3_launch.c
    3ef671260cc0e9d27cefc495d30d0f6880369f8ae85a708fb2fb9202f2915bd8  docs/evidence/T-07b/e3/e3-type-a.txt
    618e816075b16f7c9e44fe69b6d487ff243d6a6b1e8e2329e79e7f2bb4e3f4e4  docs/evidence/T-07b/e3/readout.py
    e6ea7f1402b913805481c43877f9bdf0f7322b30b75cdfc5d43c332efcce6ce8  docs/evidence/T-07b/e3/readout_tries.py
    0e8738dd4347896097bd27a655c32262724dd6de4d1acc4ea461882e14b113fe  docs/evidence/T-07b/e3/samecode_try.sh
    c18eeb14cf0c1f264ce58160bfc3d773c674ec2a2d9f8bb10375dbe165d71a68  docs/evidence/T-07b/stop1b/compile-try-1b.txt
    d23cb61250fed58a88352c1605a63a568fceeb9b6fc7f807c1b5bd961a0965e5  docs/evidence/T-07b/stop1b/diff-b2-and-p1.txt
    7ee3480e8e35daa3ff5e1595a03afb5eeabad5978568cb1eb574332bd811a59d  docs/evidence/T-07b/stop1b/diff-block-e3a-to-block-e3b.txt
    580a24a2adda4e44d13ed8fda2e2b2d7762d7b1ced9c1b258d27a39db22d01f5  docs/evidence/T-07b/stop1b/diff-build-e3a-to-build-e3b.txt
    e6ad79ec76c74390a465ef748d9c6b6d1795aa6c35f654c6e351f1b0daacc9b2  docs/evidence/T-07b/stop1b/diff-e3a-run-to-e3b-run.txt
    81d5fef5de56eda0e29c11720354a2a7d5d3e0cd7fd68e5757d737631ed891a2  docs/evidence/T-07b/stop1b/readers-1b.txt
    fbb251a57613ee9c29cf98fc0d7146ed7077ec8801a00d1c0e796923525d657d  docs/evidence/T-07b/stop1b/readout-tries.txt
    0ba35bc24c06dad6e84b85f2d107b2262e65d81c918c42217a0be64c2e9b39a8  docs/evidence/T-07b/stop1b/samecode-try.txt
    eb2064880f5b10c358e93fcf18b75e4fc9dc0f6c7536a8c2ff9a4619a0ef9a40  docs/evidence/T-07b/stop1b/secpolcompile-try.txt
    187f34aaf9b8c3fd11aeefe62581d73dd4bd322afb5aadb6cdc124358f42cc8c  docs/evidence/T-07b/stop1b/try-build-e3b.txt
    a29e53620cc85dfcaaee9a14445231ed505cf6c78a8223bf1bf536dcc77d0201  docs/evidence/T-07b/stop1b/try-e3b.txt
Unchanged inputs block B's build or the readout reads (not in this commit):
    51a8c091a40cc1aaeae9819a1360a0208196342509f3a6ac9d44f6e1a1011580  docs/evidence/T-07b/e3/rows-e3.txt
    7b747f7881a3a1765aeca6afc4d9fd572f522719ce08654f01d28a69a67259e6  docs/evidence/T-07b/e3/e3-ham.conf
    274edd9f00f478fd88da60373a564f695b21b42d72be2271123f14f24b748dcb  docs/evidence/T-07b/e3/e3_rows.c
    5b424bc321ec013d4c86b619d333ba453fab63c97d8e44047a2c68912c8acb70  docs/evidence/T-07b/e3/e3_autorun.sh
    93ba1cde96e15ce6e7aa58934e59e0267b3da2c0471892065ac90f3d96531254  docs/evidence/T-07b/read-stop.md
    86573b18b6f95d3c4c6d73c47f6c61b65ea31fddd2434d8b893d4c35ba353dee  docs/evidence/T-07b/ham-install-20261201.txt
    71d027554109a2606e81ad85846196fb86f4399d58d752e9d53439be2fef6a1f  target/secpol/lab-policy.txt
    84e4314ae3924ca4a1d87bfb47e5b3773ec0ec53bfcc03b7a2962929d93018f9  docs/evidence/T-07b/e3a/run2/excerpt.txt
    0d3d700ac85a6c7af33fc18c96925214a6e20c390c5999d7bdac7ad7ee979a16  docs/evidence/T-07b/fix1a/sdp_stand_in.py
    5cd95458def020a66e5ec248535b80a02caabd681d94a639e6a94f6154f0487e  docs/evidence/T-07b/fix1a/green-build-e3a.txt
    4720a0dcaeaddd05b57abb22a7dec6dc04347972244b26a903f570ac04cf65b1  docs/evidence/T-07/compile-try.sh
    c344ec81f4cdff1b9bcc92b83503bc9a69c14f6d95be44bdae7f3a2054dbf6e4  docs/evidence/T-07b/e3/readers_try.sh
    68adea76365802948474e40582fbd221739d12b9241a5d7c1a23bcc8e06c10b0  docs/evidence/T-07b/e3/readers_harness.c
