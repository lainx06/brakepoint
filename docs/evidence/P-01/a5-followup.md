# P-01 follow-up (R219 deviation 2) and the S-01 part 1d readout

Builder hand-back, 2026-11-22. §1 and §2 were first handed back at HEAD 28050b6, uncommitted:
- §1: the A5 path fix, stopped before any edit, with the file and hash list R219 asks for;
- §2: part1d.md's "After the run".

§3 (added after R220) is the work R220 chose. It is committed with this note.

This note never spells A5's search strings, so a committed copy can't add a hit. Where it has to name one, it says
"the slash-home-slash string".

## 1. A5 item 4: the six files. No edit made (S1: the ruling's premise doesn't hold)

Input: `build/a5-check.txt` (the owner's outside-sandbox run). A5 item 4 fails on six S-01 files, 54 lines in all.

Command (sandbox, read-only), with the same pattern A5 item 4 uses (`host/a5-check.sh:138`), run once per file:
`grep -nIE <A5's abs_path pattern> <file>`. Per-file counts equal `build/a5-check.txt`'s: 3, 1, 2, 5, 20, 23.

**Finding: none of the 54 lines is an absolute path.** Each one is one of these:
- **A fake HOME inside a trial tree** (50 lines): a folder named `home` under `<trial>`, `<qtrial>`, `<qtrial>/t1`,
  `<qtrial>/t2`, `build/s01/qtrial/t1` or `~/dev/crashlab/build/s01-1b/trial`, followed by `s01-scratch/...`. These are the sandbox trials' own `HOME` folders under `build/`, already written with `~` or `<trial>`. A5's
  pattern matches the slash-home-slash string anywhere in a line, so a folder named `home` in the middle of a path
  counts as a hit.
- **Code that searches for the slash-home-slash string, and its output** (3 lines): `s01-1c-readout.py` lines 200
  and 202 (the "no home folder left in the copies" check and its message), and `readout-1c.txt` line 53, which is
  that message as printed.

So there is nothing to replace with `~` or `<the mirror folder>`. Replacing the matches anyway would:
- write `~` where the run's HOME was the trial folder, not the real home, in records of command output;
- change a committed script's code (the check would then search for something else), and leave `readout-1c.txt` no
  longer what that script printed.
Both go against "never change an expected output to match an observed one" and the evidence rules, so I stopped
here, as S1.

### The list R219 asks for (old hash = HEAD 28050b6; no file changed, so there is no new hash)

| File | Lines | SHA-256 now | Hash recorded elsewhere |
|---|---|---|---|
| `docs/evidence/S-01/part1b/qtrial/word-diffs.txt` | 3 | `4476f34f8cb2187b5a9cfb99d07cf617f08b66b47ca639debb792c7f71f0c3d8` | none found |
| `docs/evidence/S-01/readout-1c.txt` | 1 | `702fcda7f6063e85392380b81f9448bbf963c505807e6fc5b5f9a633d148ea00` | none found |
| `docs/evidence/S-01/scratch-copies/s01-1c-readout.py` | 2 | `414d0a03ffaa11cdf2baf70225ba28d8e2ed25ebee69f1079aef4e5974b8f002` | **yes: `docs/evidence/S-01/report.md:120`** |
| `docs/evidence/S-01/scratch-copies/s01-1c-trial.sh` | 5 | `b5d2eb5be39e4ace2fb7cd51e5ad01a4d37b97136ec00cbb44f10ccf9d5e6e66` | none found |
| `docs/evidence/S-01/trial-1b.txt` | 20 | `cc4da86105b988b8a348e4775c87f1e3a6cd07f965c1d2b5cbbc6ad4d198da53` | none found |
| `docs/evidence/S-01/trial-1c.txt` | 23 | `6370d896c5156367f82fe17da1faed82ed73532b181968d4668bc658bacb8622` | none found |

Commands for the last column: for each file, `sha256sum <file>`, then `git grep -n <full hash>` and
`git grep -n <first 12 hex digits>`. The only hit was report.md:120 (the S-01 script list). "None found" covers
committed files only. It does not cover the mirror, the owner's notes, or any hash list that lists a folder's files
without the full or 12-digit hash. Those are UNVERIFIED.

### For the lead to decide (I make no edit until then)
- **(a) Rewrite the 50 trial-path lines** so the folder isn't spelled with a leading slash: for example
  `<trial-home>/s01-scratch/...` in place of `<trial>`, then the `home` folder, then `s01-scratch/...`. That touches word-diffs.txt, s01-1c-trial.sh,
  trial-1b.txt and trial-1c.txt. s01-1c-trial.sh is a script: lines 63 and 36 are code, so its edit changes what it
  runs. The other three are records of its output.
- **(b) Rewrite the check in s01-1c-readout.py** (build the string from HOME, as the new `s01-1d-readout.py` does),
  plus readout-1c.txt line 53. This changes a hashed script (report.md:120) and makes readout-1c.txt differ from
  what the committed script printed.
- **(c) Exact exemptions** in `host/a5-exemptions.txt` (six `4 abs_path <n> <path> <reason>` lines). R219 says
  "fixed, not exempted", and `host/` may be a lab path under P-01's Don't list, so this is for the lead only.
- **(d) Not proposed: narrowing A5's pattern** (for example, matching only where a path starts). That would make the
  check looser, and an unrequested change may only make checks stricter.

My recommendation: (a) for the four trial files and (b) for the readout pair, each with its old and new hash in a
note beside report.md's list, and report.md:120 updated with a stated reason. Once you name the edit, I'll make it,
list the new hashes, and run A5's search again (the owner's outside run is the one that counts).

## 2. S-01 part 1d: after the run (R217)

Run: the owner's approved `tools/loop/run-block.sh docs/evidence/S-01/part1d/block-1d.sh` (unsandboxed, through the
permission prompt, R219 deviation 6). Block SHA-256 `707ec1ea…71f0c64`. `run-block: block exit=0`. Log:
`build/run-block/707ec1ea…-20261122T164023Z.log`; console `~/s01-scratch/console-block-1d.txt`.

Readout (sandbox, after QEMU had ended; it checks /proc for QEMU first):
`python3 -I -B docs/evidence/S-01/part1d/s01-1d-readout.py > build/s01/1d/readout-1d.txt`, exit 0, 266 lines,
copied to `docs/evidence/S-01/part1d/readout-1d.txt`. The script is new and throwaway: part 1c's readout with
part 1d's names, and a home-folder check that doesn't spell a path. The small records are in
`docs/evidence/S-01/part1d/records/` (six step folders, `listing.txt` with the size and SHA-256 of every scratch file,
`console/` with the seven console files and the run-block log, HOME written as `~`). The readout reports
"copied files still naming HOME's parent folder or the user name: 0", and A5's pattern and the login search find
nothing in `part1d/`.

Inputs checked (readout §1-2): `~/s01-scratch/bin/s01-rr-1d.sh` = committed `b990699c…` EQUAL; `s01-1b.py`
`2958bd0a…` EQUAL; block-1d.sh = the log's hash; ifs.bin, disk-qemu.vmdk, disk-qemu and the qcow2 copy EQUAL to their
setup hashes after the run.

### Results, in emulation, under these assumptions
Assumptions: QEMU 8.2.2 TCG, `-icount shift=2`, one CPU, 1 GB, record/replay with `rrsnapshot=init` on the qcow2
copy; one recording (Sn2q) and its replays; WSL2 host, unpinned; checker-v7 via the R212 driver with the run gate (a6)
not run. These verdicts are never cited as evidence of any verdict (R212). They only compare runs.

| Item | Result (readout section) |
|---|---|
| Boots, records, replays | Sn2q record exit=0 stopped_by=guest 135 s; Qn2q replay exit=0 stopped_by=guest 628 s (§4) |
| Compare Sn2q / Qn2q | `compare=IDENTICAL`: raw serial, serial.log, M5.kev and all 13 sections (§4) |
| Decode | `result=ok`, on_tick_vaddr 0x2ee4f1c880, first8 0x56415741e5894855 (§4) |
| TEST lines | Sn2q and Qn2q: M1-M4 PASS, M5 FAIL, row verdicts equal N1's (Snautoq at auto: NO) (§5) |
| R212 driver | reproduce: matrix.json BYTE-IDENTICAL, 25/25, rules equal, PASS. Sn2q 25/25 and Qn2q 25/25 cells equal N1's and Rn2's (Snautoq/Qnautoq 18/25) (§9) |
| **G (R213 rule)** | **PASS**: hit 1 rip=0x2ee4f1c880 icount=2990552953; after reverse-continue rip=0x2ee4f1c880 (= on_tick = decode's on_tick_vaddr) icount=2990552953 (= hit 1's). hit2 − hit1 = 2,499,124 instructions (§8) |
| **Health** | **FAIL on both limit sets** (§6), see below |
| Cost | record 1.09× N1; replay 5.07× N1; G 419 s; recording 241,770,928 B; RSS about 0.5 GB (§7) |

**Health, Sn2q (`health-Sn2q/summary.txt`), as you noted:**
- frozen: H0 PASS; H1 FAIL (max lateness 57,481,026 ns in M3, limit 5,000,000; 10-tick window 158,513,603 ns, limit
  105,000,000); H2 FAIL (2 STALL lines: M3 tick 471 67.481 ms, M5 tick 448 33.119 ms); H3 PASS.
- select: H1 FAIL (57.48 ms > 38.95 ms; 158.5 ms > 140.1 ms); H2 FAIL (2 > 1; 67,481 µs > 48,947 µs).
- Tests still pass=4 fail=1, the same row verdicts as N1, and the driver cells equal N1's. So in this one run, the
  stalls didn't change any verdict. That is one run, not a general result.
- For comparison (same readout §6): Rn2 (shift 2, no snapshot, part 1c) passed select with 0 STALLs, and N1 and N1b
  each had 1 STALL (40.5 ms, 48.9 ms). One run each. Whether the snapshot causes Sn2q's stalls, or one late tick in
  emulation does, is **INCONCLUSIVE**: nothing here separates the two (CLAUDE.md T-02 S5 lesson).
- Under R214's condition on R213 item 3, this recording does **not** meet the frozen limits.

**Block summary hides the health FAIL (finding, block-1d.sh).** The block's last section prints
`health: H0[frozen] PASS ...`, because it uses `grep -m1 -E 'H[0-3]|PASS|FAIL'`, which takes the first line. The
H1/H2 FAILs and `health_frozen=FAIL` are only in the step's own output above it. The block is committed and approved
by hash, so I haven't changed it. Proposal for any later block: print the `health_frozen=` and `health_select=` lines.
A test for that would need a fixture where H0 passes and H1 fails.

### Not done / UNVERIFIED
- The A5 recheck of the new part1d files is my sandbox grep only. The owner's `make a5-check` outside the sandbox is
  the check that counts.
- Nothing is committed; the full suite hasn't run for these files yet (it runs before the commit, as a separate step).
- S-01's A1 table and report.md aren't updated with part 1d. R217 says the result is added to S-01's evidence. Where
  it goes in report.md is the lead's call.

New, untracked files: `docs/evidence/S-01/part1d/s01-1d-readout.py`, `readout-1d.txt`, `records/` (in
`docs/evidence/S-01/part1d/`), and this note.

## 3. R220: (a) and (b) done (2026-11-22, on HEAD 6cb7ed7)

### (a) The four trial files: each trial HOME prefix written as `<trial-home>`
- **Tool:** `docs/evidence/P-01/a5-fix/subst.py` (`b988e932…`), run from the repository root in the sandbox. Its
  output is `a5-fix/subst-apply.txt`.
  - `python3 -I -B build/a5fix/subst.py check` (writes nothing): every check passed.
  - `python3 -I -B build/a5fix/subst.py apply`: exit 0, "written: 4 files".
- **Rule:** in each file, replace every occurrence of each trial HOME prefix that A5 counted there, with or without a
  following slash, and nothing else. `$W/home2` in the trial script is another HOME, never counted, so it is left as
  it is.
- **The substitution line:** each file gets one first line (in the script, one comment line after the shebang). It
  states the date and the substitution, names every original prefix, and, where a file had more than one trial
  HOME, the lines that carried each one. No information is lost.
- **Checks per file, all passed:**
  - the original is rebuilt byte for byte from the new file plus the recorded lines;
  - A5's abs_path search (pattern read from `host/a5-check.sh`) counts 0 lines;
  - no prefix is left.

| File | Lines changed (+1 substitution line) | Old SHA-256 | New SHA-256 |
|---|---|---|---|
| `docs/evidence/S-01/trial-1b.txt` | 20 | `cc4da86105b988b8a348e4775c87f1e3a6cd07f965c1d2b5cbbc6ad4d198da53` | `40020f4c0f1ba2a201f0823c525d14e9ec54c4aed048278231cb65a64523fbc0` |
| `docs/evidence/S-01/trial-1c.txt` | 24 | `6370d896c5156367f82fe17da1faed82ed73532b181968d4668bc658bacb8622` | `1df0cb17eeae9efc8f6aa7bbd75b612640a0185fdf5727f2f0ac35dd7ad60369` |
| `docs/evidence/S-01/scratch-copies/s01-1c-trial.sh` | 9 | `b5d2eb5be39e4ace2fb7cd51e5ad01a4d37b97136ec00cbb44f10ccf9d5e6e66` | `5de5a36df66ebb187529fdd5b082da07c569a0def46132e601f0886c1c304812` |
| `docs/evidence/S-01/part1b/qtrial/word-diffs.txt` | 3 | `4476f34f8cb2187b5a9cfb99d07cf617f08b66b47ca639debb792c7f71f0c3d8` | `859d4fd8e8c8fc26fd98f06150c12dcf3fa43786470e6347366a7238d8c8c030` |

- trial-1c.txt has 24 changed lines, not 23: its line 169 holds the part-1b qtrial t1 HOME without a following slash,
  which A5 doesn't count. The other three files change exactly the lines A5 counted.
- The trial script's `<trial-home>` lines are no longer valid bash. Its substitution line says so: it is a record of
  what ran.
- **Recorded hashes:** no committed place records any of these four files' hashes. Checked with
  `git grep -n <first 12 hex digits of the old hash>` per file: no hits.
- **Line numbers:** `docs/evidence/P-01/audit-commands.txt` lines 211-216 give per-file counts (`file:count`), not
  line numbers, so the inserted first line breaks no reference.

### (b) The readout pair
- **`s01-1c-readout.py`:**
  - The check now builds the folder that holds HOME at run time, as `os.sep + basename(dirname(HOME)) + os.sep`.
  - `python3 -I -c` showed that the built string equals the old literal: `True`.
  - Same search as before. Only the message changed, to "copied files still naming HOME's parent folder or the user
    name".
  - Old `414d0a03…f002`, new `c191d24c5c4c19874553b6c7dd309c1562f085779902ba798beda786f08b5fc9`.
- **The rerun on the same folders:**
  - `git clone -q --no-local . build/a5fix/clone`, then `git -C build/a5fix/clone checkout -q 8951508`. That is the
    HEAD the committed readout's line 1 names, so line 1 can match.
  - Then the new script copied in (same SHA-256 in both places), and, from the clone's root,
    `timeout 1800 python3 -I -B docs/evidence/S-01/scratch-copies/s01-1c-readout.py > ../readout-1c-new.txt`:
    exit 0, 647 lines.
- **The line-53-only diff check:**
  - both files exist and are non-empty: old 52,995 B, 647 lines; new 53,009 B, 647 lines;
  - `diff` rc=1, with one hunk, `53c53`;
  - the changed-line list (old numbering) is `53` only. Record: `a5-fix/readout-diff.txt`. It gives the old line by
    hash, because it spells the string.
  - So the new readout replaced `docs/evidence/S-01/readout-1c.txt`. Old `702fcda7…ea00`, new
    `e24822fcc0300c09ef956293110559e6724add0c7891fb033003522d06c29cc1`. No committed place records the old hash.
- **Extra check (stricter than asked):** the rerun also wrote `part1c/` in the clone.
  `diff -r docs/evidence/S-01/part1c build/a5fix/clone/docs/evidence/S-01/part1c` gave rc=0: 164 files and 204,473
  bytes on each side (`a5-fix/part1c-diff.txt`).
- **`report.md:120`:** now gives the new hash, the old one, and the reason. `report.md` itself is `3c680692…8487`
  → `43defb22…b09b`, and no committed place records its hash.

### The sandbox recheck (the owner's outside run is the one that counts)
- **The search:** A5 item 4's abs_path search, pattern read from `host/a5-check.sh`, over every tracked file except
  that script and every untracked new file.
- **The result:** 3 hits, the three T-04b `notes.md` files. Each has 1 line, and each has an exact count-1
  exemption in `host/a5-exemptions.txt`. The login-name, e-mail and `$HOME` searches over the same files: no hits.
- Expected from the owner's `make a5-check` after the commit: `A5 PASS`. UNVERIFIED until it is run.

### Suite and commit
- The suite record is `docs/evidence/P-01/suite-a5.txt`. It was written after the suite printed its result, and
  committed in a separate step.
