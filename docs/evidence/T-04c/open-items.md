# T-04c open items

The T-04b items OI-1 to OI-3 stay in `docs/evidence/T-04b/open-items.md` (committed evidence, not edited here). This
file continues the numbering.

## OI-4 (R155 a): the login name in the two `matrix-plain` M5 kernel traces
**What was found** (read-only, 2026-11-18, `python3 -I` over the files' bytes; the login is written `<login>` here):
- **The hits.** `docs/evidence/T-04b/runs/matrix-plain-20261117T050323Z/ktrace/M5.kev` and
  `matrix-plain-20261117T224144Z/ktrace/M5.kev` each hold the login name as a whole word on 2 lines. This is GNU grep
  3.11's count, the grep A5's script runs: `/usr/bin/grep -a -c -w`. The ugrep that the builder's interactive shell
  calls `grep` gives 0 for the first file. The reference controller's M5 trace of the same run set has 0.
- **The cause: not a host path, not debug info.** Each hit is the last four letters of the controller's own target
  path, `/data/crashlab/bin/plain`. The kernel trace carries that path as a string event in 16-byte records, each a
  4-byte header, a 4-byte timestamp and 8 bytes of the string: `.../dat`, `a/crashl`, `ab/bin/p`, then `<login>`
  followed by NUL bytes. The byte before the last piece is the timestamp's last byte (0xbd and 0xf3 at the hits seen)
  and NUL comes after it, so a whole-word byte search matches it. Each file holds the chunked path twice (`ab/bin/p`
  twice), once per hit.
- **Not the guess in R155 (a).** "likely an absolute build path in debug info" is not the cause, and
  `-ffile-prefix-map` would not change these bytes. The matrix build line already has `-ffile-prefix-map=<repo>=.`.

**Now:** `host/a5-exemptions.txt` exempts exactly these two files, item 4b, kind `login`, 2 lines each (R155 b).

**At the next lab change (the lead's call):** a controller name whose last letters do not equal the owner's login
would avoid it. While the name stays `plain`, any new run of it adds such a file, and each needs its own exemption
line.

## OI-5 (Q9): checker-v6 freeze lines for the next matrix run
`host/freeze_check.py` knows the tags `checker-v5` and `checker-v4`; a6 knows the `checker_v4` and `checker_v5`
manifest lines. After `checker-v6`, `make matrix` would compare the checker paths with `checker-v5` and refuse the
build, because those paths changed in T-04c. This card runs no matrix. The next card that runs `make matrix` teaches
both the `checker-v6` tag and its lines (Q9: open item).

## OI-6 (found in milestone 1, not ruled): the isolation probe's own host scan
`target/controllers/boundary_probe.c`'s descriptor scan has its own host fallback. On QNX it uses
`ConnectServerInfo`; on Linux it calls `fcntl(F_GETFD)` up to `sysconf(_SC_OPEN_MAX)`, the soft limit F-4 was about.
It is deliberately separate from the runner's `lab_fd.h` (the guard does not share the code it checks). Only the host
chain test (`tests/host/fd_chain_host.c`) runs it on Linux, and the lab image uses the QNX path. R147 F-4 named
`lab_fd.h` only, so the probe is unchanged. It is recorded for the lead.
