# T-20, NEXT 141: R424 items 1-4 (plan and step record)

NEXT 141 (`next-141.txt`, sha256 `4ff07242...`, equal to next.sh's print), on `plant-2d` at `20ae538` (the owner's
commit of R423 and R424 into `docs/tasks/T-20.md`). Same session as NEXT 140 (its one compaction was before NEXT
141). Records of this NEXT: `docs/evidence/T-20/r424/`.

## Plan (one commit for items 1-4, then the close addendum's commit)
1. **Item 1 (note 16).** `replay_page.py`: `ROWS = ["C6", "C7"]`. The page then opens on the normal log, and its
   stacked view shows the normal log on top, the slow log below.
2. **Item 2 (note 17).** `replay_page.py` lets the generator write its page, unchanged, to `build/t20/` (the build),
   then makes two replacements in memory, each an exact text with the count it must have in the build (1 each):
   the `<title>` and the header's name, the two places `host/hero_page.py` writes "Crash-Test Lab" (lines 1251 and
   777). It also checks that the build holds "Crash-Test Lab" exactly as many times as the two texts together (2), and
   the page none. It prints each replacement with its count and writes nothing if a count differs. The README's
   Limits line on the generator gets "and the page's name".
3. **Items 1-2, checks.** `page_check.py` states the order itself (C6 then C7: data rows; the stacked view's top and
   bottom names as the page's script draws them; the Results cards) and the name (the `<title>`, the header name the
   script draws in every view, no "Crash-Test Lab" left). `test_t20_replay.py`: the order, the name, and planted
   reds (a build with a third "Crash-Test Lab", a build without the `<title>` text).
4. **Item 3 (note 8).** "the lab's driving checks" becomes "the lab's collision and braking checks" in README.md,
   `docs/readme-top.md` and `docs/voice-lines.md` L2. The index's rows for the claim and for L2 name their rule
   (K1, K2 or K3) and keep their cited lines; rows for K2 (`M2.md` line 33, both versions) and, for L2, K2 and K3
   are added so that K1-K3 are each shown for both versions. The index's note on that claim keeps its K4 fact.
   `claims_check.py` accepts a README row's claim cell as `"claim" (a note)`; the quoted claim must still be in the
   README.
5. **Item 4 (note 9).** `docs/voice-lines.md` L12 becomes R424's text; the index's L12 row gets it, citing
   `docs/device-contract.md:3`; the index's L12 note goes.
6. **Close addendum** (item 5): `report.md` gets a short addendum: claims_check, page_check, words_check, `make
   host-test` (serial), `git fsck --full`, `lab_paths.sh a13864e`, each with its command and output.

## Step records
- **Items 1-4** (one commit): `replay_page.py` builds with `--rows C6,C7` and renames the page in memory
  (`r424/replay-page.txt`: the build `build/t20/replay-build.html` sha256 `55f7ac0b...`, the same bytes as note 16's
  scratch build; each name text 1 time in the build, 0 "Crash-Test Lab" left; the page sha256 `27235f60...`).
  `page_check.py` states the order and the name itself (`r424/page-check.txt`: 24 PASS, `A2=PASS`; the stacked view's
  top "Normal log" and bottom "Slow log" in all 117 sampled frames; the header drawn as "Brakepoint" 353 times).
  README, `docs/readme-top.md`, `docs/voice-lines.md` L2: "the lab's collision and braking checks"; L12 as R424
  gives it; the README's replay line says "(the normal log on top)" and its Limits line "and the page's name". The
  index: the claim's and L2's rows name their rule; L12's row has the new text; the L12 note is gone; the replay
  line's rows cite `r424/page-check.txt` (`r424/claims-check.txt`: 178 checks, 0 FAIL, `A1=PASS`;
  `r424/words-check.txt`: `HITS=0`, `A3=PASS`). Tests: `test_t20_replay.py` 10, `test_t20_claims.py` 18 (37 in the
  folder).

## Notes for the lead
1. **The claim cell's note.** For R424 item 3's "rows ... name K1-K3", `claims_check.py` now reads a README row's
   claim cell as `"claim" (note)`, one note at most; the quoted claim must still be in the README (two tests: the old
   wording in a README copy turns the claim's 7 rows red; two notes in one cell is refused).
2. **Rows added.** Each version's K2 (`M2.md` line 33) was shown by no row; it has one now, for the README's claim and
   for L2, and L2 has K3 rows too: K1-K3 are each shown for both versions. The rows that were there keep their cited
   lines.
3. **The index's note on the claim** stays, with its K4 fact; its last sentence now says the claim names K1-K3, not K4.
4. **NEXT 140's records** under `step4/` describe the page as it was then (C7 first, "Crash-Test Lab"); they stay as
   that NEXT's history. The README and the index cite `r424/`.

## The close addendum
- `8ca0a11` (items 1-4; suite r1: host-test PASS 2657, hero-test PASS 56). At `8ca0a11`: `r424/close/` holds
  claims_check (`CHECKS 178, FAILED 0`, `A1=PASS`), page_check (24 PASS, `A2=PASS`), words_check (`HITS=0`,
  `A3=PASS`), `lab_paths.sh a13864e` (`LAB_PATHS_UNCHANGED=YES`), `git fsck --full` (exit 0). Then `report.md`'s
  close addendum and the serial `make host-test` on the staged addendum.
