# Lessons from T-11b (for the owner to apply to CLAUDE.md; the builder never edits CLAUDE.md)

Ruled (R381 item 4):
- Stage a commit's new files by path (`git add`) before its suite: a test that lists files with `git ls-files` reads
  git's index, so a suite run with the files untracked passes and the commit fails (T-11b step 5: `9e61a3c`'s two
  fixture tests). The suite's record says the index matched the tree for the files it hashes
  (`docs/evidence/T-11b/r381/index_check.py`: `index_matches_tree=YES`).

Proposed by the builder (not ruled):
- A test that pins a list of committed files names them, not only their count: a new file then fails by its name
  (R381 item 1: G3's `ALLOWANCE_FILES` and `V5_FILES`, A7's `LEFT_OUT`).
- Without TMPDIR, Python's `tempfile` uses the working folder when `/tmp` is not writable (the builder's sandbox): a
  script run under a record maker that passes no TMPDIR builds its scratch in the repository root. Give such a script
  an explicit folder outside the tree (`--tmp`, `gate.sh DIR`) and keep the folder's value out of the record (T-11b
  stop 6 and the close).
