#!/usr/bin/env python3
"""T-04b (R106, R135 N8): the freeze check. `make matrix` runs it before it builds, refuses the build when it fails,
and copies its lines into the build stamp (so into the run's manifest, where the evidence check reads them).

    freeze_check.py REPO CARD

LAB_FREEZE (R106): docs/evidence/<CARD>/lab-freeze.txt, once it exists, holds one line: the 40-hex commit recorded as
LAB_FREEZE, an ancestor of HEAD. A later freeze (R141 #4: the lab changed by a ruling after the first) is recorded in
lab-freeze-2.txt, then lab-freeze-3.txt, in the same form, so no committed record is ever rewritten. The numbers must
run from 1 (lab-freeze.txt) without a gap, every record must be valid, and the highest is LAB_FREEZE. Then no file under LAB_PATHS may differ from that commit (`git diff`: the working tree,
staged changes included, against it) and none may be untracked there. LAB_PATHS are the card's (target/, host/,
checker/, the Makefile; the fixtures are under target/) and, stricter (plan section 6), the tests, the baseline, the
locks and the lab's own documents.

The checker tag: the newest of CHECKER_TAGS that exists (checker-v5, R141 #3; else checker-v4, R135). Once it exists,
naming a commit that is an ancestor of HEAD, no file under CHECKER_PATHS (the card's A5 check after R135: checker/,
docs/checker-rules.md, host/evidence.py, host/a6_check.py) may differ from it. Its lines are named after it:
`checker_v5=...` once checker-v5 exists, `checker_v4=...` before (`checker_v4=none` while neither exists).

T-04c (R147 F-2): "differ" is decided by the working bytes themselves, not by git diff alone. An index entry under the
frozen paths with skip-worktree or assume-unchanged set refuses (either bit hides a change from git diff); and every
file of the freeze commit's tree under the paths is hashed here as a git blob from its raw working bytes and compared,
mode included, with the freeze's blob (a file that is gone, or that the index tracks there and the freeze does not
hold, differs too). git diff's and the untracked list are kept, so nothing reported before is lost.

Prints `lab_freeze=<commit|none>`, `lab_freeze_changed_files=<n|none>`, `checker_vN=<commit|none>`,
`checker_vN_changed_files=<n|none>`, then one `changed <what> <path>` line per changed file. Exit 0 when nothing
recorded has a changed file (before LAB_FREEZE and the tag exist: none and none); 1 when one has, or when the record
is not what is described above (a malformed record refuses; it is never read as none); 2 for bad arguments.
The caller removes every GIT_* variable (R43); git runs through host/src_stamp.py's git(), which refuses otherwise.
"""

import hashlib
import os
import re
import stat
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import src_stamp  # noqa: E402

LAB_PATHS = ("Makefile", "checker", "host", "target", "tests/host", "tests/hero", "tests/baseline", "locks",
             "docs/device-contract.md", "docs/controller-guide.md", "docs/checker-rules.md", "docs/scenario-format.md",
             "docs/trace-format.md", "docs/isolation.md")
CHECKER_PATHS = ("checker", "docs/checker-rules.md", "host/evidence.py", "host/a6_check.py")
CHECKER_TAGS = (("checker_v5", "checker-v5"), ("checker_v4", "checker-v4"))   # newest first (R141 #3)
FREEZE_RE = re.compile(r"^lab-freeze(?:-([1-9][0-9]*))?\.txt$")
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
    """LAB_FREEZE's commit (the highest-numbered record), or None before any is recorded. Raises Refused on a
    malformed record, a gap in the numbers, or a lab-freeze-1.txt (the first record is lab-freeze.txt)."""
    folder = os.path.join(repo, "docs", "evidence", card)
    records = {}
    for name in (os.listdir(folder) if os.path.isdir(folder) else ()):
        m = FREEZE_RE.match(name)
        if m:
            n = int(m.group(1)) if m.group(1) else 1
            if m.group(1) == "1":
                raise src_stamp.Refused("lab-freeze-1.txt is not a record name: the first freeze is lab-freeze.txt")
            records[n] = os.path.join(folder, name)
    if not records:
        return None
    if sorted(records) != list(range(1, len(records) + 1)):
        raise src_stamp.Refused("the freeze records are numbered %s: they must run from 1 (lab-freeze.txt) without a "
                                "gap" % sorted(records))
    commits = [record_commit(repo, records[n]) for n in sorted(records)]
    return commits[-1]


def record_commit(repo, path):
    """The commit one freeze record names. Raises Refused on a malformed record."""
    if os.path.islink(path) or not os.path.isfile(path):
        raise src_stamp.Refused("%s is not a regular file" % os.path.relpath(path, repo))
    with open(path, "rb") as f:
        text = f.read().decode("ascii", "replace")
    lines = text.split("\n")
    if lines[-1] == "":
        lines = lines[:-1]
    name = os.path.basename(path)
    if len(lines) != 1 or not COMMIT_RE.match(lines[0]):
        raise src_stamp.Refused("%s must hold one line, a 40-hex commit" % name)
    if git_text(repo, "cat-file", "-t", lines[0]).strip() != "commit" or not is_ancestor(repo, lines[0]):
        raise src_stamp.Refused("%s names %s, which is not a commit that HEAD descends from" % (name, lines[0]))
    return lines[0]


def tag_commit(repo, tag):
    """The commit the tag names, or None if there is no such tag. Raises Refused if it names no ancestor of HEAD."""
    if git_text(repo, "tag", "--list", tag).strip() != tag:
        return None
    commit = git_text(repo, "rev-parse", "--verify", "refs/tags/%s^{commit}" % tag).strip()
    if not COMMIT_RE.match(commit) or not is_ancestor(repo, commit):
        raise src_stamp.Refused("tag %s names %s, which is not a commit that HEAD descends from" % (tag, commit))
    return commit


def hidden_bits(repo, paths):
    """T-04c R147 F-2: the index entries under paths with skip-worktree (`git ls-files -v` tag S or s) or
    assume-unchanged (a lower-case tag) set, as (path, which). Either bit hides a working-tree change from git diff."""
    out = []
    for entry in git_text(repo, "ls-files", "-v", "-z", "--", *paths).split("\0"):
        if not entry:
            continue
        tag, path = entry[:1], entry[2:]
        if tag in ("S", "s"):
            out.append((path, "skip-worktree" + (" and assume-unchanged" if tag == "s" else "")))
        elif tag.islower():
            out.append((path, "assume-unchanged"))
    return out


def blob_id(data):
    """The git blob id of these bytes, computed here (no clean filter, line-end setting or index stat cache)."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def frozen_tree(repo, commit, paths):
    """{path: (mode, object id)} of every file under paths in commit's tree."""
    tree = {}
    for entry in git_text(repo, "ls-tree", "-r", "-z", commit, "--", *paths).split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            mode, _kind, obj = meta.split(" ")
            tree[path] = (mode, obj)
    return tree


def working(repo, path):
    """(mode, blob id) of the working file as git would record it, None if there is none, ("other", None) for any
    other kind of file."""
    full = os.path.join(repo, path)
    try:
        st = os.lstat(full)
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(st.st_mode):
        return "120000", blob_id(os.fsencode(os.readlink(full)))
    if stat.S_ISREG(st.st_mode):
        with open(full, "rb") as f:
            return ("100755" if st.st_mode & stat.S_IXUSR else "100644"), blob_id(f.read())
    return "other", None


def changed(repo, commit, paths):
    """The files under paths that differ from commit in the working tree (staged included), or are untracked. T-04c
    R147 F-2: refuses (Refused) an index entry under paths with skip-worktree or assume-unchanged set, and adds to
    git diff's list every file of commit's tree whose working bytes or mode are not its blob's, or that is gone, and
    every file the index tracks there that commit's tree does not hold."""
    hidden = hidden_bits(repo, paths)
    if hidden:
        raise src_stamp.Refused("an index entry under the frozen paths hides the working tree from git diff (R147 F-2): "
                                + "; ".join("%s has %s set" % h for h in hidden[:10]))
    diff = git_text(repo, "diff", "--name-only", "-z", commit, "--", *paths).split("\0")
    extra = git_text(repo, "ls-files", "--others", "--exclude-standard", "-z", "--", *paths).split("\0")
    tree = frozen_tree(repo, commit, paths)
    differ = {p for p, want in tree.items() if working(repo, p) != want}
    added = {p for p in git_text(repo, "ls-files", "-z", "--", *paths).split("\0") if p and p not in tree}
    return sorted({p for p in diff + extra if p} | differ | added)


def main(argv):
    if len(argv) != 3 or not CARD_RE.match(argv[2]):
        print(__doc__)
        return 2
    repo, card = os.path.abspath(argv[1]), argv[2]
    try:
        git_text(repo, "rev-parse", "--verify", "HEAD")   # refuses first if any GIT_* variable is set
        out, bad = [], 0
        checker = ("checker_v4", None)
        for key, tag in CHECKER_TAGS:
            c = tag_commit(repo, tag)
            if c is not None:
                checker = (key, c)
                break
        for what, commit, paths in (("lab_freeze", freeze_commit(repo, card), LAB_PATHS),
                                    (checker[0], checker[1], CHECKER_PATHS)):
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
