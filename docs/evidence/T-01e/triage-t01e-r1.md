# t01e-r1 triage (R286, R287, 2026-11-25; lead, on 775f85a)
Destination: `docs/evidence/T-01e/triage-t01e-r1.md`. Raw output: `docs/evidence/reviews/raw/t01e-r1/` (775f85a).

## R286 The round and its findings
- Reviewed commit `29e317b` (`commands.txt`), the T-01e close; prompt `docs/evidence/T-01e/codex-prompt-t01e-r1.md`.
  Codex 0.169.0, model recorded as `gpt-6-sol`, memories off, the real repository outside Codex's trusted folders.
  Scrub: no home-folder path in the raw files. Every probe ran under `env -i`, with GNU Make 4.3, scratch repositories
  and the fake SDP; no QEMU.
- How the lead checked: each finding against the code at 775f85a. The lead also searched host/, tools/ and the
  Makefile for B1's form (an outside value made into sed or awk program text): four places.

| ID | Codex | Lead | Level | Where |
|---|---|---|---|---|
| A1 `MAKEFLAGS=-i`: make-caller refuses, make ignores the error and exits 0 (nothing built, no stamp) | CONFIRMED | **Accepted** (hardening) | low | T-01f |
| A2 `make qemu` starts its runner without make-caller | CONFIRMED | **Accepted** | low | T-01f |
| B1 HOME becomes sed program text in host/qemu-run.sh's `scrub()` | CONFIRMED | **Accepted**, with the lead's sweep (three more places) | medium | T-01f |
| C1 qcc swapped through a linked folder between the check and its run | CONFIRMED | **Rejected as a defect; a stated limit** (a concurrent writer) | - | docs/build-chain.md |
| C2 traceprinter's folder a link out of QNX_TARGET; the file's bytes are descriptor-listed | CONFIRMED | **Accepted as hardening** | low | T-01f |
| C3 qcc reads a header that links out of the SDP (fake qcc) | CONFIRMED | **Rejected as a defect; a stated limit** (the SDP's headers and libraries are not checked) | - | docs/build-chain.md |
| D1 a staged file changed while mkqnximage reads it and restored after | CONFIRMED | **Rejected as a defect; a stated limit** (a concurrent writer) | - | docs/build-chain.md |
| E1 a PT_LOAD whose address plus size passes 2^64 passes elf-check | CONFIRMED | **Accepted** | low | T-01f |

- **A1 (accepted as hardening, low):** under `-i` make-caller's refusal stops the recipe's shell and nothing is built
  or stamped, but make exits 0, so a caller that reads only the exit status sees success. T-01d's plan recorded that
  make exits 0 here (P3); Codex shows it matters for a caller. T-01f refuses the refused flags at parse time, where make
  itself exits non-zero.
- **A2 (accepted, low):** `qemu` (Makefile 682-684) runs CARD_CHECK and then host/qemu-run.sh; it has no
  CALLER_CHECK. T-01f adds it and lists every recipe that starts a program, with or without make-caller.
- **B1 (accepted, medium):** `scrub()` (host/qemu-run.sh 84) is `sed -e "s#${HOME}#~#g"`, the form T-01e fixed in
  ktrace-decode (D1h); it writes the run's env.txt, commands.txt and the evidence copies. The lead found the same form
  in `host/a5-check.sh` 32 (`scrub()`), `tools/loop/review.sh` 138 (`sed -i -e "s#${HOME}#~#g"`) and
  `tools/loop/common.sh` 42 (`loop_show`, `s#^${HOME}#~#`). T-01f replaces each by a data replacement. The two
  tools/loop files are read by the lead before the owner's next commit or `!` (P01b-L1).
- **C1, D1 (rejected as defects; stated limits):** both need a second process writing the SDP or `build/` while the
  build runs, timed between a check and a read. This is R266 R2's class: a check speaks about the bytes it read, and
  the build is run on a checkout and an SDP that no other process is writing. docs/build-chain.md states it.
- **C2 (accepted as hardening, low):** the staged file's bytes are the ones a descriptor lists, so the image holds the
  SDP's traceprinter; only its path is outside QNX_TARGET. T-01f requires each checked SDP file's real path to lie
  under the SDP's real root (the tools under QNX_HOST's, traceprinter under QNX_TARGET's), which keeps R282
  condition 2 (a whole SDP behind a link still passes).
- **C3 (rejected as a defect; a stated limit):** the build checks qcc, mkqnximage, mkifs and traceprinter against the
  descriptors, not the headers and libraries qcc reads. Changing those changes the SDP itself. docs/build-chain.md
  states it.
- **E1 (accepted, low):** `elf_problem()` bounds the file range and the entry, not `p_vaddr + p_memsz`.
- **Carried into T-01f (R285):** the five loose refusal texts (B1p, E1, E1t, KT, E1u).
- **Tried without a finding (Codex, not re-run):** a forged `CRASHLAB_MK_PARENT_MAKE` refused; `make -j2 deploy`
  completed; shell text in `RUN` and `locks/card` refused, no marker; a foreign QNX_TARGET root refused; a bash runner
  with SSH_CLIENT set read no `.bashrc`.

## R287 Follow-up card T-01f (approved by the owner, 2026-11-25)
A1, A2, B1 with the sweep, C2, E1, the three stated limits and R285's five tests go to one lab card, **T-01f**
(`docs/tasks/T-01f.md`, draft `_lead/T-01f.md`): Makefile, `host/build_tools.py`, `host/qemu-run.sh`,
`host/a5-check.sh`, `tools/loop/review.sh`, `tools/loop/common.sh`, tests and docs; no CHECKER_PATHS file and no
baseline-guarded file. The owner approved the card and the order (2026-11-25: "Approve, before T-04f") and no
further Codex round on the build chain after T-01f ("No more rounds"): each round's findings have been narrower, and
Gate B (Dec 10) reviews the whole.
Next ruling number: R288.
