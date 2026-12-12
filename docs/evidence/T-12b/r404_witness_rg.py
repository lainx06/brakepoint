#!/usr/bin/env python3
"""r404_witness_rg.py: throwaway evidence script, not product code (T-12b, NEXT 127 item 1; R403 item 4, Q-14c-4 (a)):
the red, the green and the second reds of tests/host/test_t12b_witness.py's named exception for block C's cut section.

  python3 -I -B docs/evidence/T-12b/r404_witness_rg.py OUT_DIR

Four scratch clones of HEAD under OUT_DIR (made fresh: the folder must not exist), each with block C's excerpt
(docs/evidence/T-12b/runs/t12bc-20261211T230743Z/serial-excerpt.txt, the index's blob) copied in and staged with
`git add` (the test lists the committed excerpts with git ls-files):
  red    HEAD's test file: test_every_committed_excerpt_section must fail with T12B-W-excerpts on simd.c7-cut;
  green  the staged test file: it and test_the_cut_section_is_refused_and_the_next_row_is_read must pass;
  red2   green, and a cut section planted in another committed excerpt (the first, by name, holding simd sections:
         its first simd section loses its END line and every line from its middle to there): T12B-W-excerpts must
         fail naming that file and section (as a section not read, or as one read and not reproduced: the test
         reads a section of another file as far as it goes, as before this change);
  red3   green, and a second cut section planted the same way in block C's excerpt (simd.qs-f0): T12B-W-excerpts must
         fail naming simd.qs-f0.
Each clone runs `python3 -B -W ignore::ResourceWarning -m unittest -v <tests>` in its tests/host with an environment
built for it (PATH, HOME, TMPDIR, LANG). Prints each run's result lines and its failure's tag line, and RG=PASS when
every run is as listed above, else RG=FAIL. stdlib only; no network; writes only under OUT_DIR. GIT_* refused (R43).
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
EXC = "docs/evidence/T-12b/runs/t12bc-20261211T230743Z/serial-excerpt.txt"
TEST = "tests/host/test_t12b_witness.py"
T1 = "test_t12b_witness.Reproduces.test_every_committed_excerpt_section"
T2 = "test_t12b_witness.Reproduces.test_the_cut_section_is_refused_and_the_next_row_is_read"
MARK = "=== CRASHLAB "
PREFIX = re.compile(r"^ *[0-9]+(?:: |\t| \| )")


def say(line):
    print(line, flush=True)


def git(cwd, *args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", cwd] + list(args), capture_output=True, timeout=600,
                       env={"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent")})
    if p.returncode != 0:
        raise SystemExit("r404_witness_rg: git %s failed (%d): %s" % (" ".join(args), p.returncode,
                                                                      p.stderr.decode("utf-8", "replace")[:300]))
    return p.stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def staged(path):
    with open(os.path.join(REPO, path), "rb") as f:
        data = f.read()
    if not data or data != git(REPO, "cat-file", "blob", ":" + path):
        raise SystemExit("r404_witness_rg: not the staged file (or empty): %s" % path)
    return data


def cut_first(data, name=None):
    """(the text with one simd section cut, the section's name, the lines removed): the section named, or the first
    simd section; its END line and every line from its middle to the END line removed."""
    lines = data.decode("latin-1").split("\n")
    bare = [PREFIX.sub("", l.rstrip("\r"), count=1) for l in lines]
    begin = next(i for i, l in enumerate(bare) if l.startswith(MARK + "BEGIN simd.") and
                 (name is None or l == MARK + "BEGIN " + name))
    sec = bare[begin].split(" ")[-1]
    end = next(j for j in range(begin + 1, len(bare)) if bare[j].startswith(MARK + "END %s " % sec))
    mid = begin + max(2, (end - begin) // 2)
    return "\n".join(lines[:mid] + lines[end + 1:]).encode("latin-1"), sec, end + 1 - mid


def clone(out, name, files, plant=None):
    path = os.path.join(out, name)
    git(out, "clone", "-q", "--no-hardlinks", REPO, path)
    git(path, "checkout", "-q", "--detach", git(REPO, "rev-parse", "HEAD").decode().strip())
    note = ""
    for rel, data in files:
        with open(os.path.join(path, rel), "wb") as f:
            f.write(data)
    if plant is not None:
        rel, sec_name = plant
        with open(os.path.join(path, rel), "rb") as f:
            data, sec, removed = cut_first(f.read(), sec_name)
        with open(os.path.join(path, rel), "wb") as f:
            f.write(data)
        note = "%s %s cut (%d lines removed, its END line included)" % (rel, sec, removed)
        files = files + [(rel, data)]
    git(path, "add", "--", *sorted({rel for rel, _ in files}))
    return path, note


def run(path, tests):
    tmp = os.path.join(os.path.dirname(path), name_of(path) + "-tmp")
    os.makedirs(tmp, exist_ok=True)
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", tmp), "TMPDIR": tmp, "LANG": "C.UTF-8"}
    p = subprocess.run([sys.executable, "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "-v"] + tests,
                       cwd=os.path.join(path, "tests", "host"), env=env, capture_output=True, timeout=1800)
    return p.returncode, p.stderr.decode("utf-8", "replace")


def name_of(path):
    return os.path.basename(path)


def results(text):
    return [l for l in text.split("\n") if re.match(r"test_\S+ \(\S+\) \.\.\. ", l)]


def tag_lines(text):
    return [l.strip() for l in text.split("\n") if "T12B-W-" in l]


def main(argv):
    if any(k.startswith("GIT_") for k in os.environ):
        print("r404_witness_rg: GIT_* variables are set: refused (R43)")
        return 2
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    out = os.path.abspath(argv[0])
    if os.path.exists(out):
        print("r404_witness_rg: %s exists: refused (each run starts from fresh clones)" % out)
        return 2
    os.makedirs(out)
    exc, test = staged(EXC), staged(TEST)
    head = git(REPO, "rev-parse", "HEAD").decode().strip()
    old = git(REPO, "cat-file", "blob", "HEAD:" + TEST)
    other = sorted(p for p in git(REPO, "ls-files", "*excerpt*").decode().split("\n")
                   if p and not p.endswith(".py") and p != EXC
                   and (MARK + "BEGIN simd.").encode() in open(os.path.join(REPO, p), "rb").read())[0]
    say("# T-12b R404 witness exception red/green (R403 item 4); engineering output, not published (R187)")
    say("# script sha256 %s; HEAD %s; python %s" % (sha(open(os.path.abspath(__file__), "rb").read()), head,
                                                 sys.version.split()[0]))
    say("# input %s sha256 %s bytes %d (the index's blob)" % (EXC, sha(exc), len(exc)))
    say("# input %s sha256 %s (the index's blob); HEAD's blob sha256 %s" % (TEST, sha(test), sha(old)))
    say("# environment of each run: PATH=/usr/bin:/bin HOME=<HOME> TMPDIR=<OUT_DIR>/<clone>-tmp LANG=C.UTF-8")
    plan = [("red", [(EXC, exc)], None, [T1], "fail", "simd.c7-cut"),
            ("green", [(EXC, exc), (TEST, test)], None, [T1, T2], "pass", None),
            ("red2", [(EXC, exc), (TEST, test)], (other, None), [T1, T2], "fail", None),
            ("red3", [(EXC, exc), (TEST, test)], (EXC, "simd.qs-f0"), [T1, T2], "fail", "simd.qs-f0")]
    bad = []
    for name, files, plant, tests, want, names in plan:
        path, note = clone(out, name, files, plant)
        rc, text = run(path, tests)
        res = results(text)
        tags = tag_lines(text)
        if plant is not None and names is None:
            names = note.split(" ")[1]
        say("RUN %s test_file=%s planted=%s tests=%s rc=%d" % (
            name, "HEAD's" if (TEST, test) not in files else "staged", note or "none", ",".join(
                t.rsplit(".", 1)[1] for t in tests), rc))
        for line in res:
            say("  %s" % line)
        for line in tags:
            say("  tag: %s" % (line if len(line) <= 400 else line[:400] + "..."))
        if want == "pass":
            ok = rc == 0 and len(res) == len(tests) and all(l.endswith(" ok") for l in res)
        else:
            t1 = [l for l in res if l.startswith("test_every_committed_excerpt_section ")]
            ok = (rc != 0 and len(t1) == 1 and t1[0].endswith(" FAIL") and any(
                re.search(r"T12B-W-excerpts: (live sections the reader does not read|sections not reproduced): ", t)
                and "'%s', '%s'" % (plant[0], names) in t for t in tags))
            if name == "red":   # HEAD's test prints its message after unittest's list diff: the section on its own line
                ok = rc != 0 and len(t1) == 1 and t1[0].endswith(" FAIL") and names in text and any(
                    "T12B-W-excerpts: live sections the reader does not read" in t for t in tags)
        say("  %s %s" % (name.upper(), "AS_EXPECTED" if ok else "NOT_AS_EXPECTED"))
        if not ok:
            bad.append(name)
        shutil.rmtree(path)
        shutil.rmtree(path + "-tmp", ignore_errors=True)
    say("RG=%s" % ("PASS (red, green, red2, red3 as listed)" if not bad else "FAIL (%s)" % ",".join(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
