# T-04d: the owner's LAB_FREEZE 3 step (R200)

R200: "The record is `docs/evidence/T-04d/lab-freeze.txt`, called LAB_FREEZE 3 in text." R206: the decoder's fix is in
before the freeze (`bc432c2`). From the commit this step makes on, no file under the frozen paths changes in this card.
Those paths are `host/freeze_check.py`'s `LAB_PATHS`: the Makefile, `checker/`, `host/`, `target/`, `tests/host/`,
`tests/hero/`, `tests/baseline/`, `locks/`, and the lab's documents (device contract, controller guide, checker rules,
scenario format, trace format, isolation).

Prepared by the builder. It was rehearsed in a throwaway clone from `mktemp -d`, deleted afterwards, with nothing copied
back: `freeze-trial.sh` runs the code block below as written and checks what it prints. Its record is
`freeze-rehearsal.txt`.

## What the record names
The commit the owner is on: the builder's stop commit after `bc432c2`. That stop commit adds files under
`docs/evidence/T-04d/` only, so its frozen paths are `bc432c2`'s. `freeze_check.py` (R147 F-2) compares every frozen
file's working bytes with that commit's blobs. After the step it must print `lab_freeze=<that commit>`,
`lab_freeze_changed_files=0`, `checker_v7=d416d11eb5cc2b6a2f17625928207ded5acaa909` and `checker_v7_changed_files=0`,
exit 0.

## The step (a plain shell at the repository root, a clean tree: `git status --short` prints nothing)
```
C=$(git rev-parse HEAD); echo "$C"
printf '%s\n' "$C" > docs/evidence/T-04d/lab-freeze.txt
git add docs/evidence/T-04d/lab-freeze.txt
git commit -m "owner: T-04d LAB_FREEZE 3 recorded (R200)"
U=$(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/-u \1/p' | tr '\n' ' ')
env $U python3 -I -B host/freeze_check.py . T-04d; echo "exit=$?"
```
Expected:
- the five lines `lab_freeze=$C`, `lab_freeze_changed_files=0`,
  `checker_v7=d416d11eb5cc2b6a2f17625928207ded5acaa909`, `checker_v7_changed_files=0`, `exit=0`;
- no `changed` line.
The owner sends back those lines and the new commit's hash.

## After the step
The builder writes and commits the pre-run record for scope 2's runs, each once, with the PC idle:
- `make lab`;
- `make sim`;
- the `reference` and `logblock` matrices;
- the owner's decodes of the traced rows: lab C6 and C7, and each matrix's M5.
Then the builder stops with the owner's commands. Nothing under the frozen paths is edited from here to the card's
end. A lab defect found after the freeze stops the card for the lead (R106's rule).
