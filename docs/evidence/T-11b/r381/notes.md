# T-11b R381 item 1: G3 and A7 name the allowance files (NEXT 106 item 2)

The stop-6 ruling (R381, `docs/tasks/T-11b.md`) on `docs/evidence/T-11b/stop-6.md`. Nothing under `target/` changes.

- **Red:** `step6/suite-s6read.txt` and `step6/suite-s6stop.txt` (the suite at `9e61a3c`'s tests with the three
  step-5 fixtures committed): `G3-allowance` lists four files where two were pinned; `A7-count: 36 committed .scn
  files compared of 40`.
- **The lines named:** `r381/probe.txt` (`python3 -I -B docs/evidence/T-11b/r381/probe.py --tmp
  $TMPDIR/t11b-r381-probe`, through the test's own drivers): S-02's two scratch files print what R378 item 2 ruled;
  b-1d.scn and b-2d.scn print `ERR line 11: unknown key 'seed'` from the builds before T-11b (simd and runner) and
  are taken now (simd's `OK name=...` line, the runner's `OK`, the model's None); 18 contract-5 files without an
  allowance key are taken (plan section 0's 17 and step 5's b-flood.scn).
- **The change:** `tests/host/test_t11b_grammar.py` G3: `ALLOWANCE_FILES` (the four files, each reader's line, each
  reader its own subTest) and `V5_FILES` (the 18 names) replace the two-name list and the count 17;
  `tests/host/test_t11b_unchanged.py` A7: `LEFT_OUT` names the four files left out (`A7-left-out:`), and the count
  follows it. Each new constant's comment gives the reason: R381.
- **Each new expectation failing once on a planted copy:** `r381/plants.txt` (`python3 -I -B
  docs/evidence/T-11b/r381/plants.py --tmp $TMPDIR/t11b-r381-plants`): a clone of `5faa4db` with this tree's two
  test files; the control passes both tests; `fifth` (a fifth allowance file in the index) fails G3's list and A7's
  `LEFT_OUT` by its name; `taken` (b-2d.scn's `lidar_age_max=51`) fails G3's simd, runner and model lines for b-2d.scn
  only; `before` (a comment line before b-1d.scn's `seed`) fails G3's old-simd and old-runner lines only; `v5`
  (b-flood.scn out of the index) fails `V5_FILES`. `PLANTS=PASS (5 of 5)`.
- **Green and the index (R381 item 4):** the commit's files are staged by path first; `r381/index-r381fix.txt`
  (`python3 -I -B docs/evidence/T-11b/r381/index_check.py r381fix`, right before the suite) says whether the index
  matched the tree for every file the suite hashes; then the suite, `r381/suite-r381fix.txt`.
- The tests' drivers are built in a temporary folder: without TMPDIR, Python's `tempfile` falls back to the working
  folder (the repository root, in the sandbox, where `/tmp` is read-only), so both scripts take `--tmp`, a folder
  outside the repository.
