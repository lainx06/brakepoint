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

The checker tag (T-04d R165; before it, a fixed list: checker-v5, R141 #3, else checker-v4, R135): the newest
checker tag that is HEAD or an ancestor of HEAD, by newest_checker_tag below, the one rule a6 also uses for a run's
commit. "Newest" is the highest N of a tag named checker-vN (N from 1, no leading zero); a tag whose name starts
"checker-v" but is not of that form refuses (it is never skipped), and a tag on a commit HEAD does not descend from is
passed over (before R165 it refused). Only N >= 4 counts: the freeze lines start with checker-v4 (R135 N8), and
checker-v1..v3 predate them, so a build that only those reach printed `checker_v4=none`, as it still does. No file under CHECKER_PATHS (the card's A5 check after R135: checker/,
docs/checker-rules.md, host/evidence.py, host/a6_check.py) may differ from the tag's commit. Its lines are named after
it: `checker_v7=...` for checker-v7 (`checker_v4=none` while no checker tag reaches HEAD, the form before any tag).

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
CHECKER_TAG_RE = re.compile(r"^checker-v([1-9][0-9]*)$")   # T-04d R165: checker-vN, N from 1, no leading zero
NO_TAG_KEY = "checker_v4"   # the key of the `none` lines while no checker tag reaches the commit (the old form)
FIRST_FREEZE_TAG = 4   # the freeze lines start with checker-v4 (R135 N8): checker-v1..v3 predate them and are never named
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


def newest_checker_tag(names, resolve, reaches, first=FIRST_FREEZE_TAG):
    """T-04d R165: the one rule for "the run's checker tag", used by this check at HEAD and by a6 at a run's commit.
    names: every tag name starting "checker-v"; resolve(name): the commit the tag names (a 40-hex string), or None;
    reaches(commit): is commit the commit in question or one of its ancestors? Returns (key, tag, commit) of the
    tag with the highest N >= first among those whose commit reaches, or None if no such tag does (checker-v1..v3,
    from before the freeze lines, are checked for their form and never chosen). Raises ValueError for a
    name that starts "checker-v" but is not checker-vN (N from 1, no leading zero), or a tag that names no commit:
    such a tag is never skipped. A tag whose commit does not reach is passed over (R165: "newest and an ancestor")."""
    best = None
    for name in sorted(set(names)):
        m = CHECKER_TAG_RE.match(name)
        if m is None:
            raise ValueError("tag %s starts with checker-v but is not a checker tag name checker-vN (R165)" % name)
        commit = resolve(name)
        if commit is None or not COMMIT_RE.match(commit):
            raise ValueError("tag %s names no commit (R165)" % name)
        n = int(m.group(1))
        if n >= first and reaches(commit) and (best is None or n > best[0]):
            best = (n, name, commit)
    return None if best is None else ("checker_v%d" % best[0], best[1], best[2])


def checker_tag_at_head(repo):
    """(key, tag, commit) of the newest checker tag that is HEAD or an ancestor of it, or None. Raises Refused for a
    malformed checker tag name."""
    names = [n for n in git_text(repo, "tag", "--list", "checker-v*").split("\n") if n]

    def resolve(name):
        try:
            return git_text(repo, "rev-parse", "--verify", "refs/tags/%s^{commit}" % name).strip()
        except src_stamp.Refused:
            return None
    try:
        return newest_checker_tag(names, resolve, lambda c: is_ancestor(repo, c))
    except ValueError as e:
        raise src_stamp.Refused(str(e))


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
        found = checker_tag_at_head(repo)   # T-04d R165: the newest checker tag that reaches HEAD
        checker = (NO_TAG_KEY, None) if found is None else (found[0], found[2])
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
