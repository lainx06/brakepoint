## SP-01 report

The v1.0 spec, `docs/spec-v1.md` (R184), with every decision ruled: R253 (sections 1, 6, 7, 8), R255 (sections 2-5),
R256 (sections 9-14). The spec is for the owner's approval; it is not the freeze (R184). This card changed no lab,
checker, threshold, scenario, image, contract, controller, test-baseline or run-script file, `CLAUDE.md` or `.claude/`;
it ran no QEMU and built no target code. Nothing is pushed.

| Step | Exit code | Result |
|---|---|---|
| Plan (`66e1d33`; NEXT 4) | 0 (suite) | accepted with Q1-Q7 answered (R250, R251) |
| Stop 1 (`15833d0`; NEXT 5): skeleton, sections 1, 6, 7, 8; `spec_check.py` and 62 hermetic tests | 0 (spec_check, red/green, suite) | 37 decisions, ruled by R253 |
| Stop 2 (`5534cca`; NEXT 7, a fresh session by R254): R253 applied; sections 2-5 | 0 (spec_check, red/green, ruled_diff, suite) | 29 decisions, ruled by R255 |
| Stop 3 (`4740b3e`; NEXT 8): R255 applied with D8.5's amendment; sections 9-14; traceability completed | 0 (spec_check, red/green, ruling_diff red/green, suite) | 16 decisions, ruled by R256 |
| Close, part A (`8a98038`; NEXT 9): R256 applied | 0 (ruling_diff red/green, suite) | no ruling pending |
| Close, part B (the commit that adds this file): acceptance and this report | 0 (acceptance.sh, suite) | below |

Acceptance (every command from the repository root; the whole output of A1-A4 is `acceptance-close.txt`, made by
`bash docs/evidence/SP-01/acceptance.sh` at `8a98038`, exit 0):
- **A1 PASS:** `python3 -I -B docs/evidence/SP-01/spec_check.py docs/spec-v1.md` -> exit 0, `spec_check: PASS`, every
  check PASS (FINAL SKIP): INPUT `allowances=21 ids=45 guard=7 words=7`; TRACE-IDS `required=45 rows=66 extra=21`;
  HEADING-UNIQUE `headings=123 decisions=82`; S01-2-ROWS `pairs=4`; PATH `paths=414`; PATH-LINE and PATH-STALE
  `ranges=397`; PATH-BARE `bare=0`; BLOCK `decisions=82 pending=0`; WORDS `words=7 allowed=0`. Red/green:
  `bash docs/evidence/SP-01/redgreen.sh` -> exit 0: the spec as is exit 0; a copy without the heading row R205-A names
  exit 1 with only `CHECK TRACE-HEADING FAIL`; a copy with one cited path made missing exit 1 with only
  `CHECK PATH FAIL`.
- **A2 PASS:** `grep -c 'Ruling: pending' docs/spec-v1.md` -> `0`. `grep '^Ruling:' docs/spec-v1.md | grep -vc
  '^Ruling: R[0-9][0-9]*: '` -> `0` of 82 Ruling lines (37 R253, 29 R255, 16 R256). `python3 -I -B
  docs/evidence/SP-01/spec_check.py docs/spec-v1.md --final` -> exit 0, `CHECK FINAL PASS spec_at_rev=same` at
  `8a98038`. Red: the same command on stop 3's committed spec (`4740b3e`, 16 pending) -> exit 1, `CHECK FINAL FAIL`.
- **A3 PASS:** spec_check's ALLOW -> `CHECK ALLOW PASS allowances=21 mapped=21 v5_clause=17 excluded=4`.
- **A4 PASS:** `git status --short` -> only `?? docs/evidence/SP-01/acceptance-close.txt` and
  `?? docs/evidence/SP-01/acceptance.sh` at the run. `git show --name-only --format=` of each builder commit from
  `66e1d33` (every commit whose subject does not start with `lead:`): 5 commits (`66e1d33`, `15833d0`, `5534cca`,
  `4740b3e`, `8a98038`), each listing only `docs/spec-v1.md` and paths under `docs/evidence/SP-01/`. Red: the same path
  filter on the lead's commit `a847c96` finds `docs/tasks/SP-01.md`. This commit (part B) adds only files under
  `docs/evidence/SP-01/`; the owner's re-run of `acceptance.sh` after it lists it as the sixth.
- **A5 PASS:** the full suite before part A (`suite-closeA.txt`): `make host-test` exit 0 (host-test PASS 1368 tests, 0
  skipped; the tools folders P-01 56, P-01b 35, SP-01 62, T-04b 42, T-04d 7, each PASS); `make hero-test` exit 0 (PASS,
  56 tests). Before this commit the suite ran again with every file of this commit final, this file included; its
  record is `suite-close.txt`, read before the commit, which came in a separate step.
- **A6:** this file.

Also shown at the close:
- `bash docs/evidence/SP-01/scripts/ruling_redgreen_close.sh HEAD` (at `a847c96`, `ruling-diff-close.txt`) -> exit 0:
  sections 1-14 differ from HEAD only in the 16 R256 lines, each equal to R256's table; a copy with one R256 line
  changed and a copy with one non-ruling line of section 12 changed each exit 1.
- `git diff -U0 HEAD -- docs/spec-v1.md` at `a847c96` (`spec-diff-close.txt`): 21 lines removed and 22 added, which
  are the 16 ruling lines and the header's status and rulings-applied paragraphs (outside sections 1-14).

Tests: the suite at every builder commit of this card passed, each exit 0 (`suite-plan.txt`, `suite-stop1.txt`,
`suite-stop2.txt`, `suite-stop3.txt`, `suite-closeA.txt`, `suite-close.txt`). spec_check's own 62 hermetic tests run in
`make host-test`; they plant one defect per check, ALLOW and FINAL included.

Tool versions and exact command lines:
- Host: WSL2, `Linux 6.18.58.1-microsoft-standard-WSL2`; Python 3.12.3 (`/usr/bin/python3`); git 2.43.0
  (`/usr/bin/git`, run with every `GIT_*` variable removed and `--no-replace-objects` by spec_check and the scripts).
- No QNX SDP tool, QEMU or qcc was used (a spec card). The QNX header `secpol/secpolev.h` of the installed SDP 8.0 was
  read for D12.1's facts; no code from it is copied.
- Every command line is in the evidence file it produced (each file's first lines).

Hashes (SHA-256):
- `docs/spec-v1.md` (the approved candidate): `b1e904feb6c109d331231c387f96eb6bb2dd50ab632fed1f87f7c7e8f3ad3f9d`
- `spec_check.py`: `934f9068d5234ca9207d371c4d98d60ccecfc4dc6612e578f259268f3dd4efb4` (unchanged since stop 1);
  `tools/test_spec_check.py`: `077949c905a8f9a090fcb97b1d428268c5f10116f1178fb11f4ad3c9ba35af7a`;
  `redgreen.sh`: `c36ba855d1a6d0d319636e9861e087ebe7dc01d114a3878b5a9624e61cf62b6d`
- `acceptance.sh`: `cfe9e70a86deaf1df8b298769651259af35a39d868c748eb1a725839f9a73efe`
- `scripts/runs_doubts.py`: `b69d82e3f07eacc38b73546a66809d181784cd01bbfbafb51333d7df489ffeea`;
  `scripts/ruled_diff.py`: `17086bc075155dd3337c903458a31bba99eb46906279bf6e832dffb0beda1f6f`;
  `scripts/ruling_diff.py`: `4081e3e10c5264b99d0f142e1978b72900a3d060eb80dc5c34303fc211b883f3` (at stop 3:
  `2e233b20f901c2f14587636bba514bdf9d26aa145cd06c32a26230724ee9022c`);
  `scripts/ruling_redgreen.sh`: `671bf70baec21a911cfc7aaf7ef11e398d340a0b470263c4a3c42183a2ae2d25`;
  `scripts/ruling_redgreen_close.sh`: `622d92a19993e2f0ffdf90467d45ad7528d7a154e215c52068ed63e7ee9a88ff`
- Every other evidence file is hashed in the suite record of its commit.

Commit: `8a98038` (part A) and the commit that adds this file (part B), not pushed.

Model / effort used, and any escalation: Opus 5.5 / xhigh throughout, no escalation. Stop 1's session used one helper
agent (Opus 5.5) to write `spec_check.py` and its tests from the builder's brief; the builder read and owns all of it
(R253 allowed this). That session ended in an automatic compaction, which its hand-off did not say (R254). Stops 2 and
3 and the close ran in one fresh session with no compaction.

Assumptions every verdict depends on: the card gives no verdict on any controller or run. The spec's facts rest on the
committed files at its read-at commit (`19158a1`), and its counts on listings made for this card (`runs-doubts.txt`,
from git's tree at `5155eb0`). Every timing figure in it is "in emulation, under these assumptions", with Requirement
4.A's list. Whether any design in it works is for S-02 (R186).

UNVERIFIED (not run or not checked):
- **The helper agent's mutant claim** ("51 one-place mutants of the checker, 0 survived"): its records are in
  `build/sp01/agent/`, uncommitted, and the builder did not re-run it (R253).
- **spec_check's stated limits (R253):** a path word ending in `:`, `?` or `!` is neither checked nor flagged bare; a
  Markdown link target is not read as a path; the placeholder count includes shell words in fenced blocks.
- **The spec's own lists** "UNVERIFIED and not measured" for stops 1, 2 and 3 (its last three sections), among them:
  everything about turning motion and the 2D C core; every v8 verdict beyond what the timing gate and the doubts decide
  (T-12); `a_max`, `D_job`'s factor in practice and `R_regain`; the witness; the tracing overhead, the one-CPU stall's
  cause and the virtual CPU speed; GUARD beyond the lead's notes; HAM's install list and restart behaviour; libsecpolev
  in the image.
- **acceptance.sh's own conditions** were each shown failing only where a red is named above (A1's red/green, A2's
  `--final` on stop 3's spec, A4's path filter); A3's failure is shown by the hermetic tests, not by this script.

Deviations from the card and open questions:
1. **Two close commits.** `--final` requires the checked spec to equal the committed one (`spec_at_rev=same`), so the
   spec was committed first (part A) and A2 ran at that commit; the suite ran before each commit.
2. **The header changed at the close:** the status paragraph and the rulings-applied line, outside sections 1-14
   (`spec-diff-close.txt`). The title still says "(draft)" until the owner approves.
3. **`scripts/ruling_diff.py` changed after stop 3:** an optional last-section argument (default 8, so stop 3's command
   is unchanged; checked against `19158a1`: 0 problems). Its stop-3 hash is recorded above and in
   `ruling-diff-stop3.txt`.
4. **The read-at commit moved twice** (`a8af9bf` → `5155eb0` → `19158a1`), each time over an append-only change of the
   card (stop 2 and stop 3 notes).
5. **Scripts under `docs/evidence/SP-01/scripts/`** that the plan did not list (the listing and the ruling diffs);
   A4 allows them.
6. **Additions to earlier rulings, each ruled:** D2.4 continues D1.6's path past the stop point (R255); D3.4 amends
   D8.5's REJECT line with `pid=` (R255); D5.4 covers 35 runs, not G3's 19 (R255); D9.6 and D9.8 add to the GUARD
   rulings of 2026-11-19 (R256).
7. **For the lead and the owner, from the rulings:** Requirement 10.A's HAM step after this card and before the freeze
   card (R256 on D10.2); D12.1's S-02 experiment first (R256); T-12's two duties from R255 on D2.6 (separable rows; every
   committed verdict v8 changes, listed with its reason).
8. **The hand-off route:** `tools/loop/handoff.sh` refuses `SP-01`; every stop used R250's route (P-01c scope 9).
9. **Found, not touched:** an untracked, empty `docs/evidence/T-03b/runs/.claude/.cc-writes` folder (a harness folder,
   not in git). The owner may remove it.

Mistakes this round:
- **Stop 1:** its session's automatic compaction was not reported in the hand-off; the lead wrote NEXT 6 as "same
  session" without knowing it (R254). The helper agent's mutant records were left uncommitted, so the claim stays
  UNVERIFIED.
- **Stop 2:** the first listing script walked the working tree and met the untracked folder above (fixed to git's
  tree); two option blocks put Costs after a table, which spec_check's BLOCK refused (fixed before the recorded run);
  D2.4's first draft would have loosened K2 by up to the margin (caught on re-reading, then ruled).
- **Stop 3:** `ruling_diff.py`'s first try took the wrong backticked span as the line to insert (caught by its own
  output); D13.1's first draft planned a red test on a serial log that is not committed (caught by a listing).
- **Close:** none found.

Lessons for CLAUDE.md (owner applies):
- R254's: "A hand-off says whether an automatic compaction happened; the lead can't see the stop marker (SP-01 R254)."
- A check that a file must equal its committed copy (`--final`'s `spec_at_rev=same`) can pass only after the commit:
  plan the close as two commits, with the suite before each (SP-01 close).
- A ruling applied "word for word" is copied by script from the committed file and checked by a diff that allows only
  the ruled lines, shown red on a planted copy (SP-01 stops 2, 3 and the close).
- A listing of committed records reads git's tree and blobs, never the working tree: an untracked folder sat under a
  `runs` folder (SP-01 stop 2).
- Before planning a test on a committed record, list that the record is committed (SP-01 stop 3: S-01's R1 serial log
  is not).

The owner's first step: type `! tools/loop/lead-sync.sh` in the builder's window and say "check" with the line the
builder gives; after the lead's close ruling, approve `docs/spec-v1.md` (and, if wanted, re-run
`bash docs/evidence/SP-01/acceptance.sh` in the Ubuntu terminal app, where A4 also lists the close commit).
