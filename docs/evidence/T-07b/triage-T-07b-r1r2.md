# Codex rounds T-07b-r1 and T-07b-r2: triage (R352, 2026-12-03; lead)
Both rounds at `806a35b`, model gpt-6-sol with Daybreak Blue at xhigh (`docs/evidence/reviews/raw/T-07b-r1/`,
`raw/T-07b-r2/`). **Round 1** ran about 12 minutes and ended before its report (codex exit 1): the server flagged a
step that stat'ed set-uid programs of the host, outside the clone; its interim notes (`codex-events.jsonl`) are the
record. **Round 2** (prompt `_lead/t07b-r2-codex-prompt.md`, `8754d74d…`: stay inside the clone, keep a running
findings file, confirm or reject round 1's four leads) was flagged after A1's swap demonstration (exit 1); its
`findings.md` survived. Target E was then run by the owner in an interactive Codex session in the same clone, scoped to
process cleanup; its `report.md` covers A, B and E. Each finding was checked by the lead against the source at
`806a35b` (mirror). Rule: R317 item 6 (fix now only a wrong verdict, a broken judge path or a false published claim).

| ID | Codex | Lead's check | Ruling |
|---|---|---|---|
| B1-B4 | CONFIRMED: the runner's F8 reader accepts files simd refuses: a NUL byte, over 4096 bytes, no final newline, `f8_at_tick` 0 or equal to `ticks_total` | True: `rf_read_f8` scans a NUL-ended string (`run_faults.h:152-165`); the runner reads up to `MAX_FILE` 16 MiB (`runner.c:128, 273`); no final-newline or range check. No wrong run: simd refuses each file before any motion, so the row ends with simd's refusal | **Accepted, hardening, not now.** It is R333 A1 (runner reader parity). T-11 with P2D-4 makes the runner refuse every file-level and F6/F7/F8 key rule simd refuses, with B1-B4's four files among its host tests, red then green |
| A1 | CONFIRMED: the restart path's file replaced between the launcher's checks and `execv` runs another program, and the record says `result=exec` | True as a window (`ham_launch.c:228`, `execv` by path). Not reachable in the lab: `/data/crashlab/bin` and its files are uid 0, mode 755 (`Makefile:511-515`); the controller runs as uid 1000; both demonstrations wrapped `getuid` or a symlink in a scratch folder to make the swap | **Rejected** as an attack on the lab (only root could swap the file). The README card's "what this does not show" states the assumption: the image's programs are owned by root and read-only to the controller |
| C (round 1 lead) | a configuration with another `restart_line` parses | By design: `ham_conf.h` checks the form; the runner refuses unless `restart_line` equals `--controller` (`runner.c` after 950); the manifest records the file's hash; the file is uid 0, mode 444 | **Rejected:** working as designed |
| D (round 1 lead, by host stub) | the spawn read-back accepts a different nonzero type id, and extra spawn flags | True by reading: `lab_spawn.h:104` checks that the flags set are present, not that no others are; `:139-140` checks the type id is nonzero, not that it is the one asked for. Weaker than its own header ("compared with what was set"). On the target only the lab's code fills the attributes | **Accepted, hardening, stricter only.** T-11 with P2D-4: the flags compared exactly, and the type id compared with the id of the type asked for (looked up before the spawn), red then green |
| E1 | CONFIRMED (host harness): with more than 64 earlier launcher records, `launch_list` keeps the first 64 and drops the new one silently; if `reap_user` then also fails, the restarted controller outlives the runner and EXIT says `restarted_pid=none` | True: `launch_list` (`runner.c:624-647`) counts every record but keeps `LAUNCH_MAX` (64), and its callers (1156, 1289) do not check the count. Needs both a 65th record in one boot and a failure inside `reap_user` (the harness injected EMFILE). The EXIT line does not claim the controller gone | **Accepted, hardening.** T-11 with P2D-4: a count above the kept list prints `restarted_pid=overflow` and the runner exits nonzero (incomplete cleanup). T-12: an F8 row whose EXIT has `restarted_pid=none`, `overflow` or a restarted or user process not gone is INCONCLUSIVE (missing evidence) |
| F | round 1: the policy's T-07b part equals the ruled text byte for byte | — | Nothing found |

No finding is fixed now: none gives a wrong verdict, breaks the judge path or makes a published claim false (R317
item 6). The two Daybreak stops are recorded, not retried: both came at program-swap or host set-uid steps, which the
round-2 prompt and the interactive scope excluded.
- Next ruling number: R353.
