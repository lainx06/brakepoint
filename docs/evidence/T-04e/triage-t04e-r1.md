# t04e-r1 triage (R266, R267, 2026-11-23; lead, on 7b5f35d)
Destination: `docs/evidence/T-04e/triage-t04e-r1.md`. Raw output: `docs/evidence/reviews/raw/t04e-r1/` (7b5f35d).

## R266 The round and its four findings
- Reviewed commit `8b44c09` (`commands.txt`), the T-04e close; prompt `docs/evidence/T-04e/codex-prompt-t04e-r1.md`
  (`cb7e0db2…`, the lead's draft). Codex 0.169.0, memories off, `--ephemeral`, the real repository outside Codex's
  trusted folders. Scrub: no home-folder path in the raw files. The mirror is not a git repository, so the lead could
  not run `verify.sh` there; each finding was checked against the code at 7b5f35d, and R1's mechanism was run.

| ID | Codex | Lead | Level | Where |
|---|---|---|---|---|
| R1 run list without a final newline: the last run is skipped, exit 0 | CONFIRMED | **Accepted** | high | T-04g |
| R2 a report changed after the helper read it | CONFIRMED | **Rejected as a defect**; a stated limit | - | T-04g (help text) |
| R3 a pre-positioned generator clone is reused | CONFIRMED | **Accepted** | low | T-04g |
| R4 a newline in `run.folder` prints forged lines (T04e-O1) | CONFIRMED | **Accepted** | low | T-04g |

- **R1 (accepted, high):** `verify.sh` 105 reads the run list with `while read -r ...; done < "$RUNS"` (172). bash's
  `read` returns non-zero on a final line with no newline, so that line is never checked. The lead ran the same loop
  over a three-line file without a final newline: 2 of 3 lines read. Codex's run: the last run's report changed to
  "Counted: valid." and `verify.sh, evidence-only: 7 committed run(s) were checked again`, exit 0. The only visible
  change is git's "\ No newline at end of file". Today's `docs/verify-runs.txt` ends with a newline (16 lines), so no
  committed result is affected.
- **R2 (rejected as a defect):** `host/verify_report.py` 275-287 reads each report file once and every check uses
  those bytes (`rep_bytes`, `md_bytes`). Codex's watcher rewrote the file on disk after that read. A check speaks
  about the bytes it read; a file changed afterwards is a later state, which no check can cover. It becomes a
  sentence in verify.sh's help: it checks the files as they are when it reads them, so it is run on a checkout no other
  process is writing.
- **R3 (accepted, low):** `make_clone` (`host/verify_report.py` 120-132) reuses `WORK_DIR/<generator>/repo` when its
  `.git` exists and its HEAD is the generator commit, without checking the clone's files. Codex placed a prepared clone
  there from a second process during the run (verify.sh's own temporary folder); exit 0 with altered subjects. It needs
  a concurrent same-user writer, but the fix is small and makes reuse safe.
- **R4 (accepted, low):** `host/verify_compare.py` 96 prints the report's `run.folder` as is. With newlines in it,
  standalone lines `FAKE: verdicts EQUAL  replay SAME` and a forged summary line were printed, while the real summary
  said `1 of 8 run(s) differ` and the exit was 1: misleading output, not a wrong pass.
- **Tried without a finding (Codex, not re-run by the lead):** same-value JSON in other bytes, a duplicate key, CRLF,
  a symlinked report, single-byte record changes, a git template hook, injected `GIT_*`, a read-only checkout, a small
  file-size limit.

## R267 Follow-up card T-04g (drafted, for the owner's approval)
R1, R3, R4 and R2's help sentence go to one card, **T-04g** (`docs/tasks/T-04g.md`), approved by the owner
(2026-11-23: "Approve, after T-01c"). Order: T-01c, T-04g, T-04f, so T-04f's doc sync describes the final verify.sh.
Until T-04g closes, a change to `docs/verify-runs.txt` is reviewed for its final newline (`tail -c1 | od -c`).
Next ruling number: R268.
