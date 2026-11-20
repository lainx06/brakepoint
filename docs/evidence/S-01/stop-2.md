# S-01 stop 2: part 5, the 2D plant design study (R205)

Builder: Opus 5.5 / high. Rulings: R209 (plan), R211 (stop 1). Commits before this stop: `078d43c` (plan), `6c1235f`
(parts 2-4 and their suite records). Nothing pushed. No tracked file outside `docs/evidence/S-01/` changed.

| Item | File | Result |
|---|---|---|
| The design study | `plant-2d.md` | every scope-5 bullet answered; the map at its top names the section for each (A6) |
| The prototype (one Python file, outside the repository; R209 Q4 copy) | `scratch-copies/plant2d_proto.py`, headed "THROWAWAY, NOT PRODUCT CODE", SHA-256 `5798153c4772a98a3a3d009504806e2810266a4622a305531336a6f8c5d52a21` | imports nothing from the repository |
| Today's runs as the 1D special case | `plant-2d-prototype.txt` | **SAME on all four committed runs tried**: `lab-20261119T173829Z` 15/15, `sim-20261119T174932Z` 10/10, `matrix-logblock-20261119T175705Z` 5/5, `matrix-reference-20261119T175128Z` 5/5; exit 0; \|y\| and \|heading\| stayed 0 everywhere |
| The comparison sees a change | `plant-2d-prototype-mutants.txt` | five seeded changes each give DIFF (brake 24, lease 11, lidar 22, heading 31, yaw 30 of 35 sections); `width0` stays SAME (35/35), as designed |

## Proposals in `plant-2d.md` for the lead (none decided here)
- Binary-angle heading and integer sin/cos, exact at heading 0 (section 2).
- **Lidar v5: a fixed 33-beam scan on a new `/dev/sim/scan`.** `/dev/sim/lidar` v1 stays as the centre beam. The
  reasons for a scan rather than one range-and-bearing reading are in section 3.
- **Motor command v2: 16 bytes with a yaw rate.** v1 commands stay valid as yaw 0. The status devctl gets a new DCMD,
  because a v4 client's 104-byte buffer would otherwise get `EINVAL` (section 4).
- K1-K6 restated in 2D, with each new condition trivially true at the 1D case (section 5).
- Two scenario and trace forms: a file with no 2D key prints today's lines byte for byte (section 6).
- An identity check over every committed run through the branch's core before merge (section 7).
- Eight cards on `plant-2d` (section 8), and the open choices the spec must rule.

## The owner's HAM check (lead note `c79854f`)
Read and noted. Part 2's "absent" stands for the installed SDP. The owner's Software Center reading, and the risk
that installing HAM updates the kernel, libc, compiler or secpol packages, are the lead's record in
`docs/tasks/S-01.md`. Nothing is installed in this card.

## Mistake this round
While re-running the suite after `c79854f`, I started it with `&` inside a foreground command. My own notes say such
a job is killed when the command ends, and it was (an empty output file). It was re-run correctly as a background job
before any commit (`stop1-suite-r211.txt`, run 2). Nothing was committed on the killed run.

## Next (after the lead's OK)
Part 1, record/replay (R209 Q5):
- the builder writes the scratch run script (copy in `scratch-copies/`) and a pre-run record with the exact commands;
- the builder stops;
- the owner runs N, N1, R1, P1, R2, P2, the traceprinter decode and G in the Ubuntu terminal with the PC idle;
- then the report.
