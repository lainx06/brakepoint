# t01d-r1 triage (R280, R281, 2026-11-24; lead, on a07a1ab)
Destination: `docs/evidence/T-01d/triage-t01d-r1.md`. Raw output: `docs/evidence/reviews/raw/t01d-r1/` (a07a1ab).

## R280 The round and its findings
- Reviewed commit `1c4db42` (`commands.txt`), the T-01d close; prompt `docs/evidence/T-01d/codex-prompt-t01d-r1.md`.
  Codex 0.169.0, model recorded as `gpt-6-sol`, `--ephemeral`, the real repository outside Codex's trusted folders;
  memories off (the owner's `~/.codex/config.toml` lines 32-34, read right after the round). Scrub: no home-folder path
  in the raw files. The owner ran the round without the dry run and outside tmux; it finished with exit 0. Every attack
  used GNU Make 4.3, scratch repositories and the fake SDP; no QEMU.
- How the lead checked: each finding against the code at a07a1ab (T-01d's code), and B1's and C1's mechanisms run in
  a scratch folder in the lead's VM (GNU Make 4.3, bash).

| ID | Codex | Lead | Level | Where |
|---|---|---|---|---|
| B1 a child make found on the caller's PATH runs in `deploy` and the run targets | CONFIRMED | **Accepted** | low | T-01e |
| B2 `make target image -o target`: the manifest describes the tree at `make target` time | CONFIRMED | **Rejected as a false stamp; accepted as hardening** | low | T-01e |
| C1 shell text in a committed `locks/card` runs in `card-check` | CONFIRMED | **Accepted** | low | T-01e |
| D1 shell text in the repository's folder name runs through `$(CURDIR)` | CONFIRMED | **Accepted** | low | T-01e |
| E1 a `QNX_TARGET` the caller chose supplies an unchecked traceprinter | CONFIRMED | **Accepted** | medium | T-01e |
| E2 an executable PT_LOAD of zero bytes, entry outside it, passes elf-check | CONFIRMED | **Accepted** | low | T-01e |

- **B1 (accepted, low):** GNU make sets `MAKE` to its own `argv[0]`. The lead ran `/usr/bin/make` with `argv[0]`
  `make` and a fake `make` first on PATH: `MAKE=make origin=default`, and `$(MAKE) child` ran the fake; run as
  `/usr/bin/make`, `MAKE=/usr/bin/make` and the real child ran. make-caller checks `MAKE`'s origin, not which file it
  names; `deploy` (Makefile 486-489) and the run targets keep the caller's PATH. It needs a parent make started by a
  name that PATH resolves to another file, so the level is low; it is wider than T-01c's planted-make limit (the
  planted file runs after the Makefile's checks).
- **B2 (rejected as a false stamp; accepted as hardening, low):** `make image` (322-332) checks the stamp's commit
  against HEAD and the programs against the stamp's hashes, then copies the stamp. In Codex's run the programs staged
  are the ones built from the clean tree at HEAD, so the stamp's lines are true of the build that made them; the same
  happens without `-o` (`make target`, edit, `make image`). What is missing is a check that the tree is still HEAD's
  when the image is made (the files `make image` stages from the repository are already compared with HEAD's blobs).
  T-01e adds it: `make image` refuses a tracked file that differs from HEAD. `make -o target target` exits 0 with no
  stamp: make skips the recipe and nothing is recorded (rejected).
- **C1 (accepted, low):** `CARD` is `locks/card`'s text (53) pasted into `card-check`'s double-quoted test (213), so
  `$(...)` in it runs before the test. The lead ran the same test with `T-02$(touch cmark)`: the marker was made and
  the test matched. It needs shell text committed in `locks/card`, visible in the tree.
- **D1 (accepted, low):** the GIT_GUARD text (172) pastes `"$(CURDIR)"`; make-caller checks QNX_HOST and QNX_TARGET
  but not CURDIR. It needs a checkout folder named with shell text.
- **E1 (accepted, medium):** the trace profile copies `$(QNX_TARGET)/x86_64/usr/bin/traceprinter` after checking only
  that it is non-empty (357-360); `manifest-check`'s traceprinter exception accepts it; `QNX_TARGET` is checked for
  its characters only. A program the caller chose is staged and run on the target.
- **E2 (accepted, low):** `elf_problem()` (`host/build_tools.py` 171-) needs an executable PT_LOAD but not that it maps
  any byte, nor that `e_entry` lies in one. It needs a qcc that writes such a file, and qcc is checked against the SDP
  descriptor.
- **Tried without a finding (Codex, not re-run):** `MAKEFLAGS=QCCFLAGS=...` and `MAKEFLAGS=-e`/`GNUMAKEFLAGS=-e`
  refused; `MAKEOVERRIDES` changed nothing; a BASH_ENV file ran nothing; an extra file in `build/target/x86_64/` was
  refused by `make image`.

## R281 Follow-up card T-01e (approved by the owner, 2026-11-24)
The five accepted findings and B2's hardening go to one lab card, **T-01e** (`docs/tasks/T-01e.md`, draft
`_lead/T-01e.md`): Makefile, `host/build_tools.py` and tests; no CHECKER_PATHS file, and no baseline-guarded file
expected (the plan checks). The owner approved the card and the order (2026-11-24: "Approve, before T-04f")
and a Codex round `t01e-r1` on T-01e's close ("Yes, run t01e-r1").
Next ruling number: R282.
