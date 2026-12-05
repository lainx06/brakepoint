"""T-11 step 4 (R365 item 6, R366 item 11, R369 item 2; docs/evidence/T-11/plan.md Q-P4): target/secpol/lab-policy.txt's
T-11 part, checked on the committed files.

  T1  the text before T-11's part header (T11_HEADER) is the policy as T-07b left it (its blob at T07B_POLICY, 547
      lines) byte for byte, so T-11 only appends and every line other files cite keeps its number; and it is the text
      tests/host/test_t07b_policy_part.py checks (its t07b_text).
  T2  T-11's part is a header of comment lines, the first T11_HEADER, naming R365 item 6 and R366 item 11; then
      exactly the line `allow_attach default { /dev/sim/scan };`; and nothing after it (the file ends with that line
      and its newline).
  T3  the policy's allow_attach statements on default (comments removed) name exactly the five paths simd attaches
      under the default prefix (target/sim/simd.c's "%s/<name>" paths under SIM_DEV_PREFIX), each once: the four of
      lines 80-85 and the scan in T-11's part.
Each condition is also shown failing on a one-change copy. Each failure message starts with the test's tag."""

import os
import re
import subprocess
import unittest

import test_t07b_policy_part as t07b

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
POLICY = os.path.join(REPO, "target", "secpol", "lab-policy.txt")
SIMD = os.path.join(REPO, "target", "sim", "simd.c")
CORE = os.path.join(REPO, "target", "include", "sim_core.h")
T07B_POLICY = "e5e22b8"   # T-07b M3: the last commit that changed lab-policy.txt before T-11 (547 lines)
T11_HEADER = "# ---- T-11:"
T11_LINE = "allow_attach default { /dev/sim/scan };"
NAMES = ("R365 item 6", "R366 item 11")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def default_attach_paths(text):
    """Every path named by an allow_attach statement on default, in the order written (comments removed)."""
    code = re.sub(r"#[^\n]*", "", text)
    paths = []
    for m in re.finditer(r"(?ms)^\s*allow_attach\s+default\s*\{(.*?)\};", code):
        paths += m.group(1).split()
    return paths


def simd_paths(simd, core):
    prefix = re.search(r'(?m)^#define SIM_DEV_PREFIX "([^"]+)"', core)
    names = re.findall(r'snprintf\(\w+_path, sizeof \w+_path, "%s/([a-z]+)", prefix\);', simd)
    return sorted("%s/%s" % (prefix.group(1) if prefix else "?", n) for n in names)


def t11_problems(full, base, simd, core):
    p = []
    if base.count("\n") != 547 or not base.endswith("\n"):
        p.append("T1: the policy at %s is not 547 lines" % T07B_POLICY)
    i = full.find("\n" + T11_HEADER)
    if i < 0:
        return p + ["T2: no line starts with %r" % T11_HEADER]
    if full[:i + 1] != base:
        p.append("T1: the text before T-11's part header is not lab-policy.txt's blob at %s" % T07B_POLICY)
    if t07b.t07b_text(full) != full[:i + 1]:
        p.append("T1: T-07b's test does not end its part on the line before T-11's part header")
    part = full[i + 1:]
    if not part.endswith("\n"):
        p.append("T2: the file does not end with a newline")
    lines = part.split("\n")[:-1]
    head = lines[:-1]
    if not head or not all(l.startswith("#") for l in head):
        p.append("T2: the header is not comment lines only")
    said = " ".join(l.lstrip("#").strip() for l in head)
    for n in NAMES:
        if n not in said:
            p.append("T2: the header does not name %s" % n)
    if not lines or lines[-1] != T11_LINE:
        p.append("T2: the part's last line is %r, not %r" % (lines[-1] if lines else None, T11_LINE))
    want = simd_paths(simd, core)
    got = default_attach_paths(full)
    if len(want) != 5 or sorted(got) != want or len(set(got)) != len(got):
        p.append("T3: allow_attach default names %r; simd attaches %r" % (got, want))
    return p


class TestT11PolicyPart(unittest.TestCase):
    maxDiff = None
    longMessage = False

    def setUp(self):
        self.base = subprocess.run(["git", "-C", REPO, "show", "%s:target/secpol/lab-policy.txt" % T07B_POLICY],
                                   capture_output=True, text=True, check=True, timeout=30).stdout
        self.full = read(POLICY)
        self.simd = read(SIMD)
        self.core = read(CORE)

    def test_the_committed_part(self):
        got = t11_problems(self.full, self.base, self.simd, self.core)
        self.assertEqual(got, [], "T: the committed part: %r" % got)

    def test_each_condition_fails_once(self):
        f, b, s, c = self.full, self.base, self.simd, self.core
        self.assertEqual((f.count(T11_HEADER), f.count(T11_LINE), f.count("/dev/sim/lidar")), (1, 1, 1),
                         "T-mutant anchors: %r, %r and /dev/sim/lidar are not each once in the policy" % (T11_HEADER,
                                                                                                         T11_LINE))
        cases = (
            ("T1-base", f.replace("/dev/sim/lidar", "/dev/sim/lidar ", 1), b, s, c, "is not lab-policy.txt's blob"),
            ("T1-bound", f.replace("\n" + T11_HEADER, "\n\n" + T11_HEADER), b, s, c, "is not lab-policy.txt's blob"),
            ("T2-missing", f.replace(T11_HEADER, "# ---- T-12:"), b, s, c, "no line starts with"),
            ("T2-comment", f.replace(T11_LINE, "type scan_t;\n" + T11_LINE), b, s, c, "not comment lines only"),
            ("T2-names", f.replace("R366 item 11", "R366 item 12"), b, s, c, "does not name R366 item 11"),
            ("T2-line", f.replace(T11_LINE, T11_LINE.replace("{ ", "{")), b, s, c, "the part's last line"),
            ("T2-after", f + "allow_attach default { /dev/sim/extra };\n", b, s, c, "the part's last line"),
            ("T2-newline", f[:-1], b, s, c, "does not end with a newline"),
            ("T3-policy", f.replace(T11_LINE, T11_LINE.replace("/dev/sim/scan", "/dev/sim/scan /dev/sim/log")), b, s,
             c, "allow_attach default names"),
            ("T3-simd", f, b, s.replace('"%s/scan", prefix);', '"%s/scan2", prefix);'), c, "simd attaches"),
            ("T3-prefix", f, b, s, c.replace('#define SIM_DEV_PREFIX "/dev/sim"', '#define SIM_DEV_PREFIX "/dev/lab"'),
             "simd attaches"),
        )
        for tag, nf, nb, ns, nc, needle in cases:
            with self.subTest(tag=tag):
                self.assertNotEqual((nf, nb, ns, nc), (f, b, s, c), "%s-mutant: the change changed nothing" % tag)
                got = t11_problems(nf, nb, ns, nc)
                self.assertTrue(any(needle in x for x in got), "%s-mutant: %r not among %r" % (tag, needle, got))
        with self.subTest(tag="T1-t07b"):   # T-07b's test reading another header: its part would not end here
            kept = t07b.T11_HEADER
            try:
                t07b.T11_HEADER = "# ---- T-12:"
                got = t11_problems(f, b, s, c)
            finally:
                t07b.T11_HEADER = kept
            self.assertTrue(any("T-07b's test does not end its part" in x for x in got),
                            "T1-t07b-mutant: not among %r" % got)


if __name__ == "__main__":
    unittest.main()
