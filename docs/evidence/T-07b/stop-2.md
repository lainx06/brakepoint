# T-07b stop 2: the amendment from E3 (NEXT 77, R344)

Builder: Opus 5.5 (NEXT 77 names xhigh), a fresh session, in a shell that had not loaded the SDP (`compgen -e | grep -c
'^QNX_'` printed 0 at the session's start; the suite's own check before its run is in `suite-stop2.txt`). HEAD
`8a91f80` (the owner's commit of R344). **Compaction: auto at step 4**, once (2026-12-03T00:04:51Z, after suite run 1,
while F-S2-1 was being written into section 7); R339's re-read (`next-77.txt`, the card's rulings R340-R344, the
resume note) came before the next step, and the facts after it were read again from the files. `next-77.txt` is
NEXT 77 as `tools/loop/next.sh` printed it, with `<step>` as the raw text has it (the display showed `&lt;step&gt;`);
its SHA-256, `0f8f5c491b6457ac666cd45063bfe1c3fdb6b68ddcf014a4de34f1f6b57095b2`, equals the one next.sh printed. Nothing here booted,
ran QEMU or ran an SDP program; no lab, runner, simd, checker or policy file changed. The only tracked file this
stop changes is `docs/spec-v1.md`, by appending one section.

## 1. The section (NEXT 77 step 2)
- `docs/spec-v1.md`: one section appended at the end, `## Amendments from E3 (T-07b), 2026-12-02`, lines 2511-2692
  (182 lines). The section's bytes (`tail -n +2511 docs/spec-v1.md | sha256sum`):
  `7a9a2e3a6d704404fa80c959b29154662928cf10818952f65fb16af84f174669`. The file: 193592 bytes,
  `b09f0356f1d31d6a91b1d891e829a321c2d5636fb0f59a1aede1e301e0a9087c`; at HEAD (unchanged since SP-02's `555bee9`): 174583
  bytes, `1bfd5e33f8311d7b30930f3b767e372ecbe249b4a194968a2b94b67f0870dd65`.
- Nothing above it is edited: A3's check (0) (`stop2/a3-check.txt`, `a3.above PASS`) finds the file before line 2511
  equal byte for byte to the blob at `8a91f80`, and `git diff --stat` lists `docs/spec-v1.md | 182 +++…`, 182
  insertions, no deletion.
- The form is the SP-02 section's: a dated heading, an opening paragraph (the card, the record and the ruling it is
  written from; "wins over the earlier text"; nothing above edited, so cited line numbers stay true; the
  assumptions every timing statement carries), one bold-opened paragraph per item with `Rules:`, `Change:`, `Why:`,
  `Rulings:` and `Records:`, and a closing UNVERIFIED list. The text was written as one line per paragraph in a scratch
  draft and wrapped at 120 columns by SP-02's scratch reflow script (copied unchanged to `build/t07b/stop2/`), which
  never splits a code span across lines (SP-01's spec check reads spans one line at a time).

The items are R344's, in its order (A3's script lists them from the card at HEAD, `stop2/a3-check.txt`):

| Item | R344's words (the card at `8a91f80`) | Lines | Rulings the paragraph names | Records (each with its command in the paragraph) |
|---|---|---|---|---|
| 1 | D10.1 (a) applies, D10.2 (a) and the SP-02 E3 paragraph no longer do | 2524-2550 | R256, R327, R328, R332, R340-R344 | `e3/run/readout.txt`, `e3/e3.md`, `e3/run/readcheck.txt`, `ham-install-20261201.txt` |
| 2 | K8 exists as D2.8 (a), its regain test `c <= R_regain` and margin `R_regain − c` (R332 Q-L5), graded in T-12 | 2552-2572 | R255, R332, R344 | `e3/run/readout.txt`, `e3/run/rowlines.txt` |
| 3 | F8's grammar (R328 item 3) | 2574-2592 | R253, R256, R324, R326, R328, R344 | `docs/tasks/T-07b.md` (R328), `e3/run/rowlines.txt` |
| 4 | HAM's set-up as E3 ran it (HAM's `-s` launcher, R332 Q-L1 (a) and R334's order; the configuration file our set-up program reads, R332; the lab's policy part as P1 plus R342's two statements, with R342's rule that HAM never opens the motor, checked per run) | 2594-2638 | R327, R328, R332, R334, R340-R344 | `e3/e3-ham.conf`, `e3/e3_launch.c`, `e3/e3-type-b.txt`, `read-stop.md`, `e3/run/readcheck.txt`, `e3/run/readout.txt` |
| 5 | the restarted controller in HAM's process group (read-stop S3) and the runner's end of it, for stop 3 | 2640-2666 | R332, R340, R344 | `read-stop.md`, `e3a/run2/rowdata.txt`, `e3/run/readout.txt`, `e3/run/rowlines.txt`, `target/runner/runner.c` (its header) |
| 6 | what the README must say in plain words (R342's sentence; the launcher named as part of HAM's set-up, never a QNX part) | 2668-2679 | R332, R342, R344 | `docs/tasks/T-07b.md` (R332, R342), `e3/run/readout.txt` |

(Paths without a folder are under `docs/evidence/T-07b/`.) The section's opening paragraph is at lines 2512-2522 and its
UNVERIFIED list at lines 2681-2692.

## 2. A3 (NEXT 77 step 3)
`stop2/a3_check.py` lists R344's items from the card (git's blob at `--rev`: the bullet "Stop 2's amendment", its list
after "states, each paragraph naming its rulings and records: ", split at the semicolons outside parentheses) and finds
each paragraph (`**Item <n>, `). Its checks, (0)-(7) in its docstring: the section appended to the file at `8a91f80`
and ending it; 6 items; exactly one paragraph per item and none for another number; each paragraph names its item's
rulings (the R numbers in the item's own words, R344, and a table of R344's other bullets: R256 and R327 for item 1, R340
for item 5); holds its item's terms (the item's D-names and code spans, and a table of phrases, each checked to be in
the item's words at `--rev`); holds `Change:`, `Why:`, `Rulings:` and `Records:`; names a record path under
`docs/evidence/` and only paths that exist at `--rev`; and holds a command whose script exists at `--rev`.
```
$ /usr/bin/python3 -I -B docs/evidence/T-07b/stop2/a3_check.py --spec docs/spec-v1.md
...
a3: docs/spec-v1.md (read from the file) sha256=b09f0356f1d31d6a91b1d891e829a321c2d5636fb0f59a1aede1e301e0a9087c bytes=193592 spec_at_rev=differs
a3.above PASS: the file before line 2511 is docs/spec-v1.md at base byte for byte (174583 bytes): yes; ...
a3: section lines 2511-2692 (182 lines), sha256=7a9a2e3a6d704404fa80c959b29154662928cf10818952f65fb16af84f174669
...
a3=PASS (6 items: 1 2 3 4 5 6)
(exit 0)
```
(`stop2/a3-check.txt` in full: one `a3.check` line per item, each PASS.) `spec_at_rev=differs` because the record was
made before the commit, on the working tree's file (reading R1 below).

**Seeds** (`stop2/a3_seed.py`, record `stop2/a3-seed.txt`, `a3_seed=PASS (15 cases)`, exit 0): planted copies under
`build/t07b/stop2/a3-seed/`, each run with `--try`, each needing its exit status and its last line exactly. NEXT 77's
three: s1 Item 5's paragraph removed (`a3=FAIL (item 5: 0 paragraphs)`); s2 the ruling R332 removed from Item 2's
paragraph (`missing R332`, `a3=FAIL (item 2)`); s3 a record path made one that does not exist (`absent 1
(docs/evidence/T-07b/e3/run/rowlines-gone.txt)`, `a3=FAIL (item 2)`). And one for each other condition: s4 a paragraph
twice, s5 an `**Item 7, ` paragraph, s6 a term removed, s7 no command, s8 one byte added above the section, s9 a label
changed, s10 a `## ` line after the section, s11 no record under `docs/evidence/`, s12 no section heading, s13 a planted
card whose list has a seventh item (`7 items, 6 expected; item 7: 0 paragraphs`), s14 a planted card where a table
phrase is no longer in its item. s0, the copy unchanged, gives `a3=PASS`.

## 3. The quote check (NEXT 77 step 3)
`stop2/quote_check.py` (SP-02's form): every double-quoted string of the section, word for word (white space made one
space) in its source at `--rev`. A quote right after a ruling's name and a colon must be in the file that holds that
ruling (R255 and R256: the spec above the section; R326: `docs/tasks/T-07.md`; R327-R344: `docs/tasks/T-07b.md`); one
right after "read-stop S<n>: " in `read-stop.md`; any other in the spec above the section, the card, `read-stop.md` or
`e3/e3.md`.
```
$ /usr/bin/python3 -I -B docs/evidence/T-07b/stop2/quote_check.py --spec docs/spec-v1.md
quote_check=PASS (16 quotes, 0 not found)
(exit 0)
```
`stop2/quote-check.txt` names each quote's source: 4 in the spec above the section (one of them also in the card), 11
more in `docs/tasks/T-07b.md` (6 of them after a ruling's name), 1 in `read-stop.md` (after "read-stop S3: ").
**Seed** (`stop2/quote-seed.txt`, `--seed`, exit 1): the first quote after "R342's sentence: " has `supervisor` made
`supervisors`; quote 14 FAILs, the 15 others PASS, `quote_check=FAIL (16 quotes, 1 not found) (TRY: not a record)`.

## 4. SP-01's spec check, as data (NEXT 77 step 3)
`stop2/spec_check_stop2.sh` (SP-02's `spec_check_close.sh` form; record `stop2/spec-check-stop2.txt`, exit 0) runs
`docs/evidence/SP-01/spec_check.py` unchanged, at `--rev HEAD`, on the file with the section and on HEAD's blob without
it, then compares them:
- with the section: every check PASS but PATH-STALE (38 failures) and FINAL (`SKIP not requested`: the file is not
  committed yet, `spec_at_rev=differs`); WORDS PASS (`words=7 allowed=0`: no word CLAUDE.md bans, not even in
  quotation marks), PATH PASS (`paths=497`), PATH-BARE PASS (`bare=0`), HEADING-UNIQUE PASS (`headings=125`);
- without it: the same, with `headings=124` and `paths=455`;
- the CHECK lines that differ: HEADING-UNIQUE's and PATH's counts only; PATH-STALE has 38 failure lines with and without
  the section, `path_stale_new=0` (the section cites no line range of another file). At SP-02's close PATH-STALE had
  32; the 6 more are older than this stop (data, not this card's to change).

## 5. Readings and questions for the lead
- **Q-S2-1 (item 2).** R332 Q-L5 rules the regain test `c <= R_regain` and the margin `R_regain − c`. D2.8 (a) also
  writes `N + R_regain` in its FAIL ("no such command comes by `N + R_regain`") and INCONCLUSIVE ("the run ends before
  `N + R_regain`") clauses. The section reads both as `R_regain`, applying Q-L5's first sentence ("`R_regain` is a
  tick."). Is that the ruled reading?
- **Q-S2-2 (item 4, "checked per run").** The section writes R342's rule as: every F8 run's readout prints
  `ham_motor_open=<0|1>` per row from simd's records (R343's definition), as E3's did. What a 1 does outside E3 (a
  readout line only, or a rule for checker-v8 in T-12) is not written. Should stop 3 or T-12 decide it?
- **Q-S2-3 (the configuration file's path).** The card's scope 2 lists "the configuration file's path"; R344's list
  names "the configuration file our set-up program reads, R332". No lab path exists yet (stop 3 makes the file), so the
  section names E3's committed file (`docs/evidence/T-07b/e3/e3-ham.conf`) and says the lab's file and its set-up
  program are stop 3's, its SHA-256 in every F8 run's manifest. If the spec should name the lab's path now, which?
- **R1 (one commit; the records made on the working tree's file).** NEXT 77 asks for one commit holding the section and
  the records, so A3, the quote check and SP-01's check ran on `docs/spec-v1.md` before the commit (each record prints
  its SHA-256, `b09f0356…`, and `spec_at_rev=differs`). The commit's blob must have that hash
  (`git cat-file blob <commit>:docs/spec-v1.md | sha256sum`), and `python3 -I -B docs/evidence/T-07b/stop2/a3_check.py
  --rev <commit>` (and `quote_check.py --rev <commit>`) then read the committed blob; I run both after the commit and
  give their last lines in the hand-off line (not in this file: UNVERIFIED here).
- **R2 (what the section adds beyond R344's words, each from a ruling R344 names).** Item 1 states how Requirement 10.A
  was met as R327 rules it (including `locks/host-tools.lock` getting no line, where Requirement 10.A item 3 and D10.1
  (a)'s costs speak of a lock entry), and that the traceability row F8-HAM (line 98), which names D10.2, is now decided
  by D10.1. Item 3 spells out what R328 item 3 means for D7.5 (a), OR8, D7.2 (a) and OR1 (b), and leaves the FAULT F8
  line's fields to stop 3's design. Item 5 quotes the plan's Q-P3 outline for stop 3 as an outline, not a rule. The lead
  may strike any of these.
- **R3 (left out by "exactly the items R344 lists").** R344's "Carried to stop 3" list (R333 F1, the F-1 rule, R343
  reading 4) is not in the section; R340's `complete` reading is named once, in item 5, as carried. HAM's thread
  priorities (read-stop S6) are only in the UNVERIFIED list. No README text is written here (item 6 says what it must
  state).
- **Q-S2-4** (the suite's rerun after a failure in a test this stop does not touch) is in section 7.

## 6. UNVERIFIED (not run, not shown)
- Every fact the section states about E3 is read from the committed records it names (E3's readout, read checks, row
  lines, e3.md, the read stop); nothing was rerun here, and the section is no more than those records show.
- The checks read text: A3 shows each item has its paragraph with its rulings, terms, labels, existing records and a
  command; the quote check shows each quote is in its source. Neither shows that a paragraph's prose is right; the lead
  reads it.
- The section's look as rendered markdown (tables, lists): not viewed; it is plain text in SP-02's form.
- The post-commit checks of R1.

## 7. The suite: run 1 FAIL in a scratch-repository test (F-S2-1), run 2
The suite (NEXT 77 step 4): `timeout 3700 bash --norc docs/evidence/T-07b/suite-stop2.sh` (R311's check before, `make
host-test` and `make hero-test`, the hash list of this commit's other files checked after, R305's kernel-log check).

**Run 1** (2026-12-02T23:46:02Z-23:57:39Z; records `suite-stop2-run1-host.txt`, `-hero.txt`, `-times.txt` and its hash
list `suite-stop2-run1-files.sha256`, all made before this section was written): R311's check 0; host-test FAIL, `Ran
1628 tests`, `FAILED (failures=1)`, `host-test exit=2`; hero-test PASS (56 tests, 0 skipped); the 14 listed files OK;
R305: 499 kernel log lines, 0 fault lines. Because `tests/host` failed, make stopped before the
`docs/evidence/*/tools` folders: run 1 did not run them.
- **F-S2-1.** The one failure: `test_malformed_files_are_refused (test_sim_image.KtraceRowsImageTest...)`, the subtest
  `text='L2\n'` (the 10th of its 14 texts). The test builds its own scratch git repository in a temporary folder,
  writes the text into that repository's `locks/ktrace`, runs `git add` and `git commit`, and expects `make image` to
  refuse with the ktrace message. Instead `make image` refused earlier, with `refusing: 1 tracked file(s) differ from
  HEAD (T-01e scope 2; build/image-tracked.txt): locks/ktrace DIFF`. That check compares file contents with HEAD's
  blobs (`host/src_stamp.py`, `cmd_tracked`), so the scratch commit had not recorded `L2\n`. It involves none of this
  stop's files (the scratch repository is made by the test), and in E3's suite (`suite-e3-host.txt`, line 1106) the
  same test passed.
- **Tried alone** (`stop2/one_test.py`, record `stop2/flake-try.txt`): `python3 -I -B
  docs/evidence/T-07b/stop2/one_test.py test_sim_image.KtraceRowsImageTest.test_malformed_files_are_refused 10`,
  2026-12-03T00:02:03Z-00:03:44Z: `0 of 10 runs failed`. (Twelve earlier runs in this session, before the script was
  committed, also passed; their output is not recorded.) It did not reproduce.
- **Reading (UNVERIFIED).** The previous subtest wrote `c6\n` into the same file: same size, same inode. If the
  rewritten file's time stamps came out equal to the ones git had stored for `c6\n` (at the precision git compares)
  and git had written its index after them, `git add` takes the file as unchanged, and the test's `git commit
  --allow-empty` commits nothing new. That needs the clock to step back between the two writes, as this host's clock
  has done: R340's F-P03-1 (tar's time-stamp lines after a host clock step), and two `systemd-journald` lines "Time
  jumped backwards, rotating." in this boot's kernel log (`stop2/kernel-tail.txt`). That log has one line more than
  E3's suite counted (498 then 499): `Adjusting tsc more than 11% (3540278 vs 4442394)`, at kernel time 24297.78 s.
  When any of these was in UTC, and whether one is related, is UNVERIFIED (kernel-log times map to UTC only from the
  journal's boot list, which was not read).
- **Q-S2-4.** As at the read stop (R340 accepted its rerun), the suite was run a second time with nothing changed but
  this section, `one_test.py`, `flake-try.txt` and `kernel-tail.txt`. Both runs are recorded, and this commit rests
  on run 2. Is the rerun accepted? Making the test's scratch commits hold up under a clock step would be a test change
  for another card; none is proposed here.

**Run 2**: its records (`suite-stop2-host.txt`, `-hero.txt`, `-times.txt`, `suite-stop2-files.sha256`) and the summary
`suite-stop2.txt` (both runs, with each record's SHA-256) are written after this file.

The commit holds `docs/spec-v1.md` and files under `docs/evidence/T-07b/` only (NEXT 77 step 4), by explicit path:
- `docs/spec-v1.md`; `docs/evidence/T-07b/next-77.txt`; this file;
- `docs/evidence/T-07b/stop2/`: `a3_check.py`, `a3_seed.py`, `quote_check.py`, `spec_check_stop2.sh`, `records.sh`
  (the five scripts) and `a3-check.txt`, `a3-seed.txt`, `quote-check.txt`, `quote-seed.txt`, `spec-check-stop2.txt`
  (the records, made by `bash --norc docs/evidence/T-07b/stop2/records.sh`, each with its command line first and its
  exit status last); `one_test.py`, `flake-try.txt` and `kernel-tail.txt` (F-S2-1);
- `docs/evidence/T-07b/suite-stop2.sh` and both runs' records. In run 1's host record, the traceback's one line with
  the repository's absolute path has that path written `<repo>/`; `suite-stop2.txt` gives both hashes.
Run 2's hash list (`suite-stop2-files.sha256`) is made before run 2 starts and checked after it.
