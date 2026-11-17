#!/usr/bin/env python3
"""T-04b (R106, R135 N8): the freeze check. `make matrix` runs it before it builds, refuses the build when it fails,
and copies its lines into the build stamp (so into the run's manifest, where the evidence check reads them).

    freeze_check.py REPO CARD

LAB_FREEZE (R106): docs/evidence/<CARD>/lab-freeze.txt, once it exists, holds one line: the 40-hex commit recorded as
LAB_FREEZE, an ancestor of HEAD. Then no file under LAB_PATHS may differ from that commit (`git diff`: the working tree,
staged changes included, against it) and none may be untracked there. LAB_PATHS are the card's (target/, host/,
checker/, the Makefile; the fixtures are under target/) and, stricter (plan section 6), the tests, the baseline, the
locks and the lab's own documents.

checker-v4 (R135): once the tag exists, naming a commit that is an ancestor of HEAD, no file under CHECKER_V4_PATHS
(the card's A5 check after R135: checker/, docs/checker-rules.md, host/evidence.py, host/a6_check.py) may differ from it.

Prints `lab_freeze=<commit|none>`, `lab_freeze_changed_files=<n|none>`, `checker_v4=<commit|none>`,
`checker_v4_changed_files=<n|none>`, then one `changed <what> <path>` line per changed file. Exit 0 when nothing
recorded has a changed file (before LAB_FREEZE and the tag exist: none and none); 1 when one has, or when the record
is not what is described above (a malformed record refuses; it is never read as none); 2 for bad arguments.
The caller removes every GIT_* variable (R43); git runs through host/src_stamp.py's git(), which refuses otherwise.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import src_stamp  # noqa: E402

LAB_PATHS = ("Makefile", "checker", "host", "target", "tests/host", "tests/hero", "tests/baseline", "locks",
             "docs/device-contract.md", "docs/controller-guide.md", "docs/checker-rules.md", "docs/scenario-format.md",
             "docs/trace-format.md", "docs/isolation.md")
CHECKER_V4_PATHS = ("checker", "docs/checker-rules.md", "host/evidence.py", "host/a6_check.py")
CARD_RE = re.compile(r"^T-[0-9]{2}[a-z]?$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")


def git_text(repo, *args):
    return src_stamp.git(repo, *args).decode("utf-8", "surrogateescape")


def is_ancestor(repo, commit):
    try:
        src_stamp.git(repo, "merge-base", "--is-ancestor", commit, "HEAD")
        return True
    except src_stamp.Refused:
        return False


def freeze_commit(repo, card):
    """LAB_FREEZE's commit, or None before it is recorded. Raises Refused on a malformed record."""
    path = os.path.join(repo, "docs", "evidence", card, "lab-freeze.txt")
    if not os.path.lexists(path):
        return None
    if os.path.islink(path) or not os.path.isfile(path):
        raise src_stamp.Refused("%s is not a regular file" % os.path.relpath(path, repo))
    with open(path, "rb") as f:
        text = f.read().decode("ascii", "replace")
    lines = text.split("\n")
    if lines[-1] == "":
        lines = lines[:-1]
    if len(lines) != 1 or not COMMIT_RE.match(lines[0]):
        raise src_stamp.Refused("lab-freeze.txt must hold one line, a 40-hex commit")
    if git_text(repo, "cat-file", "-t", lines[0]).strip() != "commit" or not is_ancestor(repo, lines[0]):
        raise src_stamp.Refused("lab-freeze.txt names %s, which is not a commit that HEAD descends from" % lines[0])
    return lines[0]


def tag_commit(repo, tag):
    """The commit the tag names, or None if there is no such tag. Raises Refused if it names no ancestor of HEAD."""
    if git_text(repo, "tag", "--list", tag).strip() != tag:
        return None
    commit = git_text(repo, "rev-parse", "--verify", "refs/tags/%s^{commit}" % tag).strip()
    if not COMMIT_RE.match(commit) or not is_ancestor(repo, commit):
        raise src_stamp.Refused("tag %s names %s, which is not a commit that HEAD descends from" % (tag, commit))
    return commit


def changed(repo, commit, paths):
    """The files under paths that differ from commit in the working tree (staged included), or are untracked."""
    diff = git_text(repo, "diff", "--name-only", "-z", commit, "--", *paths).split("\0")
    extra = git_text(repo, "ls-files", "--others", "--exclude-standard", "-z", "--", *paths).split("\0")
    return sorted({p for p in diff + extra if p})


def main(argv):
    if len(argv) != 3 or not CARD_RE.match(argv[2]):
        print(__doc__)
        return 2
    repo, card = os.path.abspath(argv[1]), argv[2]
    try:
        git_text(repo, "rev-parse", "--verify", "HEAD")   # refuses first if any GIT_* variable is set
        out, bad = [], 0
        for what, commit, paths in (("lab_freeze", freeze_commit(repo, card), LAB_PATHS),
                                    ("checker_v4", tag_commit(repo, "checker-v4"), CHECKER_V4_PATHS)):
            if commit is None:
                out += ["%s=none" % what, "%s_changed_files=none" % what]
                continue
            files = changed(repo, commit, paths)
            out += ["%s=%s" % (what, commit), "%s_changed_files=%d" % (what, len(files))]
            out += ["changed %s %s" % (what, p) for p in files]
            bad += len(files)
    except src_stamp.Refused as e:
        print("freeze check: refusing: %s" % e)
        return 1
    print("\n".join(out))
    if bad:
        print("freeze check: FAIL, %d file(s) changed since a recorded freeze (see the changed lines)" % bad)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
