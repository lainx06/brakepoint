# Codex round T-07-r2: triage (R333, 2026-12-01; lead)
Round T-07-r2 at `b4932ed` (`docs/evidence/reviews/raw/T-07-r2/`, codex exit 0, model gpt-6-sol with Daybreak Blue; the
report's heading says "T-07-r1" because the prompt named it so). Round T-07-r1 failed before any work: the server
refused Daybreak for `gpt-6.1-sol` (`raw/T-07-r1/codex-events.jsonl`); the owner set `~/.codex/config.toml` back to
`gpt-6-sol`, the model of every earlier round. Each finding was checked by the lead against `target/runner/runner.c`
and `target/include/run_faults.h` at `b4932ed` (mirror). Rule: R317 item 6 (fix now only a wrong verdict, a broken
judge path or a false published claim).

| ID | Codex | Lead's check | Ruling |
|---|---|---|---|
| A1 | CONFIRMED: the runner's F7 reader accepts files simd refuses (an unknown key after the F7 set, `f7_priority=35`, 4097 bytes, a NUL line) | True. No wrong run: the runner starts the hog only after simd has attached its devices, which simd does only after its own parse accepted the file (runner.c: `rf_read_f7` first, then simd, the device wait, then the hog); Codex saw no hog run | **Accepted, hardening, not now.** T-11 (which rewrites the v5 grammar in both readers) makes the runner's reader refuse every file-level and F6/F7/F8 key rule simd refuses, with host tests sharing A1's attack files |
| A2 | SUSPICION: the scenario file swapped between the runner's read and simd's could give the hog other values than simd records | True as a window; not reachable by the controller under test, which is spawned after both reads; only another root process could swap it. Evidence would show it: the hog's record and FAULT F7 disagree | **Accepted, hardening.** T-11: the runner hands simd a private, read-only snapshot of the bytes it parsed (one read, two readers). T-12: the checker refuses a row whose HOG line and FAULT F7 line disagree (INCONCLUSIVE) |
| F1 | SUSPICION: the hog spawn ignores the setters' results and goes on without `settypeid` | True, and the controller's spawn has the same pattern since T-03b (R86, runner.c 381-385: "does nothing when no policy is in force"). No wrong verdict: simd's CLIENT lines and the hog's own record carry the type the kernel gave (T-07's A5 checked `default__hog`) | **Accepted, hardening, stricter only.** T-07b stop 3 (which changes the runner and adds HAM's spawn): every restricted spawn (controller, hog, HAM's set-up) checks each setter's return and refuses the row (exit 2, before it runs) when the image enforces a policy and the type setter is missing or fails; red then green |

Also noted, no finding: R331's text is not at `b4932ed` (it came after, `83f770d`); four host-test failures in Codex's
sandbox came from its refusal of `PTRACE_TRACEME` (the 1628-test group passed).
Nothing here changes T-07's close (R331). Next ruling number: R334.
