"""T-15 A2 (R354 item 8): the ruled text and the old file, read from git's objects, shared by section_make.py and
section_check.py. Throwaway evidence code, stdlib only; reads, writes nothing.

The ruled text is the lines strictly between the two marker lines of docs/evidence/T-15/plan.md at RULED_AT (each
marker exactly once), with R354 item 8 edit (a): EDIT_A_OLD replaced by EDIT_A_NEW, exactly once. Edit (b), the
rewrap of the lines over 120 characters, changes no word, so it is not part of the text the words are compared with.
The old file is docs/scenario-format.md at OLD_AT (the card's commit, 2ac2596)."""

import hashlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import src_stamp  # noqa: E402

RULED_AT = "cd4a60bf0b163d27ae9e108d3a6efebf27635403"     # the plan commit R354 ruled on
OLD_AT = "2ac2596612b6e98448ea8f9ab1818f3e82420b40"       # the card's commit (R351, R353 item 3)
PLAN = "docs/evidence/T-15/plan.md"
DOC = "docs/scenario-format.md"
BEGIN = "<!-- T-15 DRAFT SECTION BEGIN -->"
END = "<!-- T-15 DRAFT SECTION END -->"
EDIT_A_OLD = "(P2D-3; T-11 with P2D-4)"
EDIT_A_NEW = "(T-17; T-11)"
HEADING = "## The 2D plant (new in v5)"
WIDTH = 120


class Bad(Exception):
    pass


def git(*args):
    names = src_stamp.git_env_names(os.environ)
    if names:
        raise Bad("GIT_* variables are set (%s); run it with them removed (R43)" % " ".join(names))
    p = subprocess.run([src_stamp.pinned_git()[0], "--no-replace-objects", "-C", REPO] + list(args),
                       capture_output=True, env=src_stamp.git_run_env(), timeout=120)
    if p.returncode != 0:
        raise Bad("git %s: %s" % (" ".join(args[:3]), p.stderr.decode("utf-8", "replace").strip()))
    return p.stdout


def show(rev, path):
    return git("show", "%s:%s" % (rev, path))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ruled():
    """(the ruled lines as str without newlines, plan line number of the first, notes)."""
    text = show(RULED_AT, PLAN).decode("utf-8")
    lines = text.split("\n")
    for m in (BEGIN, END):
        if lines.count(m) != 1:
            raise Bad("%s at %s: the marker %r is there %d times, not once" % (PLAN, RULED_AT[:12], m, lines.count(m)))
    b, e = lines.index(BEGIN), lines.index(END)
    if e <= b + 1:
        raise Bad("the markers hold no line")
    body = lines[b + 1:e]
    joined = "\n".join(body)
    if joined.count(EDIT_A_OLD) != 1:
        raise Bad("edit (a): %r is in the ruled text %d times, not once" % (EDIT_A_OLD, joined.count(EDIT_A_OLD)))
    body = joined.replace(EDIT_A_OLD, EDIT_A_NEW).split("\n")
    if body[0] != HEADING:
        raise Bad("the ruled text's first line is not the heading %r" % HEADING)
    return body, b + 2


def old():
    data = show(OLD_AT, DOC)
    if not data or not data.endswith(b"\n"):
        raise Bad("%s at %s is empty or does not end with a newline" % (DOC, OLD_AT[:12]))
    return data
