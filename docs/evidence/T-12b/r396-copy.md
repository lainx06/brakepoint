# T-12b R396 item 3: the T-07 and T-07b run records copied (NEXT 116 item 2, first commit)

## 0. NEXT 116
`docs/tasks/T-12b.md`'s R396 is the stop-3 ruling (HEAD `04cbf6d` when this work began, the owner's commit of R396).
NEXT 116 was printed by `tools/loop/next.sh` in the owner's own terminal, not in this session; the owner pasted its
header line and its text into this session. The header gave: NEXT.md number 116 (previous 115), sha256
`647f9c4fd608eeea9910fb5f1bf9b42bda045857c876cd3b5e2fd6f526126e4a`, print 1 of 12 on 2026-12-09 (New York). The text is
saved verbatim as `docs/evidence/T-12b/next-116.txt`; its sha256 (1774 bytes, `sha256sum`) is the header's,
`647f9c4fd608eeea9910fb5f1bf9b42bda045857c876cd3b5e2fd6f526126e4a`. Checks of its item 1: `git branch --show-current`
printed `plant-2d`; `git rev-parse --short master` printed `2ac2596`; HEAD was `04cbf6d` ("lead: T-12b stop-3 ruling
(R396)").

## 1. What R396 item 3 asks
"A committed script copies the seven files into `docs/evidence/T-12b/t07-records/`, refusing any file whose sha256
differs from the committed record that names it; T-07's manifest and `run.txt` are copied only if T-07's build record
names their hashes, else T-07's rows stay as they are. The script's record lists each file, its hash, the committed line
that names it, and that the A5 searches find nothing in it."

## 2. The script and its record
`docs/evidence/T-12b/t07_copy.py` finds, for each file, the one committed line that names it (by the file's own path in
that line) and takes the hash from that line; it reads the source from the owner's scratch folder under `~` and copies
it only when the hashes are equal. `docs/evidence/T-12b/r396_copy_record.sh` made the three records (each names the
sha256 of both scripts and of `host/a5-check.sh`):
| Record | What | Result |
|---|---|---|
| `r396/copy-red.txt` | the script in a clone of HEAD, HOME a planted home whose T-07b build record has its first byte changed | `t07_copy=FAIL` naming that file, its sha256 `61d24f55...` against `readout.txt:13`'s `98839181...`; exit 1 |
| `r396/copy-green.txt` | the script in the working tree, its copies removed first, the real HOME | `t07_copy=OK (5 copied)`; exit 0 |
| `r396/a5.txt` | `host/a5-check.sh` with the copies staged | each content search PASS; `A5_COPIES=NONE_NAMED` |

The five files copied, each with the committed line that names its hash:
| Copy (`docs/evidence/T-12b/t07-records/`) | sha256 | Named by |
|---|---|---|
| `t07b-build-t07b.txt` | `98839181...` | `docs/evidence/T-07b/stop3/run/readout.txt:13` (`build_record=...`) |
| `t07b-clone-ref-deploy-manifest.txt` | `018e04bb...` | `docs/evidence/T-07b/stop3/run/readout.txt:13` (`manifest=...`) |
| `t07bn-20261203T191251Z-run.txt` | `98271301...` | `docs/evidence/T-07b/stop3/run/readout.txt:11` |
| `t07bt-20261203T191421Z-run.txt` | `20ec06eb...` | `docs/evidence/T-07b/stop3/run/readout.txt:12` |
| `t07-build-t07.txt` | `48507ce0...` | `docs/evidence/T-07/readout/readcheck.txt:2` |
Full hashes, sizes and lines are in `r396/copy-green.txt`.

**T-07's pair is not copied.** T-07's build record names its manifest's hash (`5d9a9b12...`, its line 24: the clone's
`build/deploy-manifest.txt`) but not the `t07n` run's `run.txt` (`ea727b0f...`): a build record is written before its
run. R396 item 3's "only if T-07's build record names their hashes" is read as both hashes; under either reading (both,
or each) T-07's rows cannot be tied to their build without the run's `run.txt`, so they stay as they are (the
calibration list keeps f7p50t2, f7p20t2 and f7p33t2 INCONCLUSIVE for want of a record).

**A5.** With the copies staged, `host/a5-check.sh` gives PASS on every search of file contents and names (absolute
paths, login name, git e-mail; home folder and login in trace files; licence and key file names); no line of its output
names a copy outside the "git status --porcelain is empty" item, which fails because the copies are staged and not yet
committed. "No tracked file is identical to an SDP file" needs the SDP loaded and reports `QNX_HOST not set` here:
UNVERIFIED in this session (the owner's `make a5-check` with the SDP loaded runs it). A substring scan for the login
name also matches the word "porcelain" in that record (the T-01c lesson); a whole-word scan finds nothing.

## 3. What reads the copies
Nothing yet. The calibration list's additions for R396 items 1, 2 and 4 come in the next commit, which also reads
T-07b's block rows through these copies (NEXT 116 item 2).

## 4. Files, index and suite
Committed by path (hash list `docs/evidence/T-12b/r396copy-files.sha256`): this file, `next-116.txt`,
`t07_copy.py`, `r396_copy_record.sh`, the three records in `r396/`, `r396/lists.txt` (T-12's lists search over the
staged files) and the five copies. The index check and the suite's summary are `index-r396copy.txt` and
`suite-r396copy.txt` beside them.
