# T-12c scope item 1: the first apply stopped part way; nothing was committed (NEXT 135)

Not a stop under R405 item 1: the fault was the variant's own, its last check caught it before any commit, and no
verdict, rule or lab file changed. Recorded here for the lead (note N-1 of `swap.md`).

- At `74032be`, `swap_here.sh check` printed `CHECK=PASS` (`swap-check-1.txt`) and `swap_here.sh apply` then
  stopped: `error: checker/check.py: does not exist in index`, `steps: patch 10-checker-check.py.diff does not
  apply`, exit 1 (`swap-apply-1.txt`; the index at that moment: `swap-apply-1-status.txt`, 24 paths staged).
- Cause: this tree's `checker/` could not become empty. It held `checker/__pycache__/` (4 bytecode files of
  2026-11-16, ignored by git) and holds `checker/.claude/.cc-writes/`, two empty folders that are the session
  tool's own and not this card's to remove. After `git rm -r checker` the folder was still there, so `git mv
  checker8 checker` moved `checker8` inside it (`checker/checker8/check.py`). A fresh clone has neither, so both
  rehearsals had passed. T-12b's `swap.sh` has the same line: on a shared clone given such an empty folder it
  fails the same way (the try's part 4c, the fix's red).
- Put back, by path, to HEAD: `git restore --source=HEAD --staged --worktree -- checker checker8
  docs/checker-rules.md docs/checker-rules-v8.md host/a6_check.py host/a6_forms8.py host/evidence.py
  host/evidence8.py`; after it the index's tree was HEAD's (`a989b207`) with no unstaged change.
- Removed, after checking each held nothing but `*.cpython-312.pyc` files: `checker/__pycache__` and the cache the
  failed move had carried from `checker8/__pycache__` to `checker/checker8/__pycache__`, then the empty folder
  `checker/checker8`. Both are ignored bytecode caches; nothing tracked was removed.
- The fix (this commit): `steps()` moves `checker8`'s files one by one, which gives the same index whether or not a
  folder `checker/` is still there, and wants `checker8/` gone afterwards; a new check refuses when `checker/` or
  `checker8/` holds a file git does not track, ignored ones included; rehearsal B's clone is first given every empty
  folder this tree holds under `checker/` and `checker8/`, so it rehearses this tree's condition. Try:
  `swap-here-try.txt`, `TRY=PASS (30 of 30 as wanted)`, with the red (part 4c), the cache refusal (4b) and
  `REHEARSAL=PASS (tree A = tree B)` with `checker/.claude/.cc-writes` made in clone B first.
- The lesson, for the owner's `docs/lessons.md`: a rehearsal on a fresh clone does not hold what git does not
  list (ignored files, empty folders); before a move of a whole folder on the real tree, list what the folder holds
  beside its tracked files and give the rehearsal the same.
