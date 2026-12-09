#!/usr/bin/env python3
"""t07_copy.py: throwaway, not product code (T-12b, R396 item 3 = Q-S3-2 (a); NEXT 116 item 2): copies the run
records of T-07's and T-07b's block runs, which only the owner's scratch folders hold, into
docs/evidence/T-12b/t07-records/, so the calibration list can read those runs' excerpts as T-12's A8 reads an excerpt
(the run's run.txt, the clone's deploy manifest and the build record).

    python3 -I -B docs/evidence/T-12b/t07_copy.py        (repository root; HOME must be set: the sources are under ~)

Each file is copied only when its sha256 equals the hash that a committed line names for it: the line is found in the
committed record (HEAD's blob) by the file's own name, exactly once, and the hash is taken from that line, never from
this script. T-07b's four files are named by T-07b's readout; T-07's build record by T-07's readcheck. T-07's manifest
and its run's run.txt are copied only if T-07's build record (checked first) names both their hashes; else neither is
copied and T-07's rows stay as they are (R396 item 3). A source that is missing, empty, not a regular file or a
symbolic link is refused; a copy already present with other bytes is refused. Prints one line per file (its copy's
path, sha256, size, the committed line that names it), then `t07_copy=OK (<n> copied)` or `t07_copy=FAIL (<reasons>)`;
exit 0 only on OK. Writes nothing but the copies."""

import hashlib
import os
import re
import stat
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DEST = "docs/evidence/T-12b/t07-records"
READOUT_T07B = "docs/evidence/T-07b/stop3/run/readout.txt"
READCHECK_T07 = "docs/evidence/T-07/readout/readcheck.txt"
# (source under ~, copy's name, committed record, the record's line for it with the hash as group 1)
NAMED = (
    ("t07b-scratch/stop3/records/build-t07b.txt", "t07b-build-t07b.txt", READOUT_T07B,
     r"build_record=~/t07b-scratch/stop3/records/build-t07b\.txt sha256=([0-9a-f]{64})"),
    ("t07b-scratch/stop3/records/clone-ref-deploy-manifest.txt", "t07b-clone-ref-deploy-manifest.txt", READOUT_T07B,
     r"manifest=~/t07b-scratch/stop3/records/clone-ref-deploy-manifest\.txt sha256=([0-9a-f]{64})"),
    ("t07b-scratch/stop3/runs/t07bn-20261203T191251Z/run.txt", "t07bn-20261203T191251Z-run.txt", READOUT_T07B,
     r"run=~/t07b-scratch/stop3/runs/t07bn-20261203T191251Z image=t07bn run_txt_sha256=([0-9a-f]{64})"),
    ("t07b-scratch/stop3/runs/t07bt-20261203T191421Z/run.txt", "t07bt-20261203T191421Z-run.txt", READOUT_T07B,
     r"run=~/t07b-scratch/stop3/runs/t07bt-20261203T191421Z image=t07bt run_txt_sha256=([0-9a-f]{64})"),
    ("t07-scratch/stop1/records/build-t07.txt", "t07-build-t07.txt", READCHECK_T07,
     r"ok build record ~/t07-scratch/stop1/records/build-t07\.txt sha256 ([0-9a-f]{64})"),
)
# T-07's pair, named (or not) by T-07's build record
PAIR = (("t07-scratch/stop1/records/clone-ref-deploy-manifest.txt", "t07-clone-ref-deploy-manifest.txt"),
        ("t07-scratch/stop1/runs/t07n-20261202T000504Z/run.txt", "t07n-20261202T000504Z-run.txt"))
PAIR_BY = "t07-build-t07.txt"


def committed(path):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO, "cat-file", "blob", "HEAD:" + path],
                       capture_output=True, timeout=60, env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0 or not p.stdout:
        raise SystemExit("t07_copy: not a committed, non-empty file at HEAD: %s" % path)
    return p.stdout.decode("utf-8")


def source(rel):
    """The source's bytes, or (None, reason)."""
    path = os.path.join(os.path.expanduser("~"), rel)
    try:
        st = os.lstat(path)
    except OSError as e:
        return None, "~/%s: %s" % (rel, e.strerror)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
        return None, "~/%s: not a regular file" % rel
    with open(path, "rb") as f:
        data = f.read()
    if not data:
        return None, "~/%s: empty" % rel
    return data, None


def place(name, data):
    """Writes the copy; refuses one already present with other bytes."""
    path = os.path.join(REPO, DEST, name)
    if os.path.lexists(path):
        with open(path, "rb") as f:
            if f.read() != data:
                return "%s/%s: present with other bytes" % (DEST, name)
        return None
    os.makedirs(os.path.join(REPO, DEST), exist_ok=True)
    with open(path, "xb") as f:
        f.write(data)
    return None


def main(argv):
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    if not os.environ.get("HOME"):
        print("t07_copy: HOME is not set", file=sys.stderr)
        return 2
    problems, copied, held = [], 0, {}
    for src, name, record, pattern in NAMED:
        text = committed(record)
        hits = [(i, m) for i, line in enumerate(text.split("\n"), 1) for m in [re.search(pattern, line)] if m]
        if len(hits) != 1:
            problems.append("%s: %d committed lines name it in %s" % (name, len(hits), record))
            continue
        lineno, m = hits[0]
        data, why = source(src)
        if data is None:
            problems.append(why)
            continue
        got = hashlib.sha256(data).hexdigest()
        if got != m.group(1):
            problems.append("%s: sha256 %s, %s:%d names %s" % (name, got, record, lineno, m.group(1)))
            continue
        why = place(name, data)
        if why:
            problems.append(why)
            continue
        held[name] = data
        copied += 1
        print("COPY %s/%s sha256=%s bytes=%d source=~/%s named_by=%s:%d %r" % (
            DEST, name, got, len(data), src, record, lineno, m.group(0)))
    pair_ok, pair_data = True, []
    by = held.get(PAIR_BY)
    for src, name in PAIR:
        data, why = source(src)
        if data is None:
            problems.append(why)
            pair_ok = False
            continue
        h = hashlib.sha256(data).hexdigest()
        lines = [i for i, line in enumerate(by.decode("latin-1").split("\n"), 1) if h in line] if by else []
        print("PAIR %s sha256=%s bytes=%d source=~/%s named_by_%s=%s" % (
            name, h, len(data), src, PAIR_BY, ",".join("line %d" % i for i in lines) or "no line"))
        if not lines:
            pair_ok = False
        pair_data.append((name, data))
    if by is None:
        problems.append("%s was not copied, so T-07's pair cannot be checked" % PAIR_BY)
    elif pair_ok:
        for name, data in pair_data:
            why = place(name, data)
            if why:
                problems.append(why)
            else:
                copied += 1
                print("COPY %s/%s (T-07's pair, named by %s)" % (DEST, name, PAIR_BY))
    else:
        print("PAIR not copied: %s does not name both hashes; T-07's rows stay as they are (R396 item 3)" % PAIR_BY)
    print("t07_copy=OK (%d copied)" % copied if not problems else "t07_copy=FAIL (%s)" % "; ".join(problems))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
