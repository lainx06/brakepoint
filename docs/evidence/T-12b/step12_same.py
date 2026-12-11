"""step12_same.py: throwaway (T-12b plan step 12, plan section 5; NEXT 122 item 2): the lab-side reader before and after
the step on every simd section the repository holds. Two builds of tests/host/trace_read_host.c, HEAD's (with HEAD's
target/include/sim_trace_read.h) and the step's, read each section of every committed serial log and serial excerpt
(git's tree at REV, read from the blobs, never the working tree): a file named serial.log, or *excerpt*.txt under
docs/evidence/ (an excerpt's line numbers taken off as tests/host/test_t12_readers.py does). Each section runs from its
"=== CRASHLAB BEGIN simd.<label>" line to its END line, its CR line ends taken off (CLAUDE.md, T-01b).
A section in the committed forms (no LAUNCH line) must give the same exit status and the same output, byte for byte:
SAME, else DIFF. A section in the T-07 form (a LAUNCH line) must be refused by HEAD's reader at its LAUNCH line
(HEAD_REFUSED, the reader's documented state until this step) and read by the step's (NEW_OK), or refused by its name
for a 2D or allowance section (NEW_NAMED); anything else is a DIFF.
Usage: python3 -I -B docs/evidence/T-12b/step12_same.py HEAD_EXE NEW_EXE SCRATCH [REV]
Prints one line per file (FILE <path> sections=.. same=.. new_ok=.. new_named=.. diff=..), one line per DIFF, the
totals and a last line SAME_COMMITTED=YES|NO; exit 0 only on YES with at least one section of each kind."""

import collections
import os
import re
import subprocess
import sys

PREFIX = re.compile(r"^ *[0-9]+(?:: | \| |\t)")
BEGIN = re.compile(r"^=== CRASHLAB BEGIN simd\.(\S+)$")


def git(*args):
    return subprocess.run(("git",) + args, capture_output=True, check=True, env={"PATH": "/usr/bin:/bin"}).stdout


def sections(text, excerpt):
    lines = text.split("\n")
    if excerpt:
        lines = [line[m.end():] for line in lines for m in [PREFIX.match(line)] if m]
    out, sec = [], None
    for line in lines:
        line = line[:-1] if line.endswith("\r") else line
        m = BEGIN.match(line)
        if m:
            sec, label = [line], m.group(1)
        elif sec is not None:
            sec.append(line)
            if line.startswith("=== CRASHLAB END simd."):
                out.append((label, "".join(x + "\n" for x in sec)))
                sec = None
    return out


def run(exe, path, label):
    p = subprocess.run([exe, "trace", path, label], capture_output=True, timeout=300, env={"PATH": "/usr/bin:/bin"})
    return p.returncode, p.stdout


def main(argv):
    if len(argv) not in (3, 4):
        print(__doc__)
        return 2
    head_exe, new_exe, scratch = argv[:3]
    rev = argv[3] if len(argv) == 4 else "HEAD"
    tree = [e.split("\t", 1) for e in git("ls-tree", "-r", rev, "docs/evidence").decode().split("\n") if e]
    files = [(meta.split()[2], path) for meta, path in tree
             if os.path.basename(path) == "serial.log" or re.fullmatch(r".*excerpt.*\.txt", os.path.basename(path))]
    os.makedirs(scratch, exist_ok=True)
    sec_path = os.path.join(scratch, "section.txt")
    total = collections.Counter()
    for blob, path in files:
        text = git("cat-file", "blob", blob).decode("latin-1")
        excerpt = os.path.basename(path) != "serial.log"
        got = collections.Counter()
        for label, sec in sections(text, excerpt):
            with open(sec_path, "w", encoding="latin-1", newline="") as f:
                f.write(sec)
            h = run(head_exe, sec_path, label)
            n = run(new_exe, sec_path, label)
            got["sections"] += 1
            lines = sec.split("\n")
            launch = next((i for i, line in enumerate(lines, 1) if line.startswith("LAUNCH ")), None)
            if launch is None:
                ok = h == n
                got["same" if ok else "diff"] += 1
            else:
                head_ok = h == (2, ("ERR %s_trace_malformed_line_%d\n" % (label, launch)).encode())
                named = n[0] == 2 and re.fullmatch(rb"ERR \S+_trace_form_(2d|allowance)_not_read\n", n[1]) is not None
                ok = head_ok and (n[0] == 0 or named)
                got[("new_ok" if n[0] == 0 else "new_named") if ok else "diff"] += 1
            if not ok:
                print("DIFF %s %s head=%d %s new=%d %s" % (path, label, h[0], h[1][:80], n[0], n[1][:80]))
        if got["sections"]:
            print("FILE %s sections=%d same=%d new_ok=%d new_named=%d diff=%d" % (
                path, got["sections"], got["same"], got["new_ok"], got["new_named"], got["diff"]))
            total.update(got)
            total["files"] += 1
    print("TOTAL files=%d sections=%d same=%d new_ok=%d new_named=%d diff=%d" % (
        total["files"], total["sections"], total["same"], total["new_ok"], total["new_named"], total["diff"]))
    yes = total["diff"] == 0 and total["same"] > 0 and total["new_ok"] > 0 and total["new_named"] > 0
    print("SAME_COMMITTED=%s REV=%s" % ("YES" if yes else "NO", git("rev-parse", rev).decode().strip()))
    return 0 if yes else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
