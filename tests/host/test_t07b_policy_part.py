"""T-07b M3 (R346, design section (d)): target/secpol/lab-policy.txt's T-07b part, checked on the committed files.

  PP1  the file's first 501 lines are its blob at T07_BASE (the policy as T-07 left it), so every line other files cite
       keeps its number.
  PP2  the rest is a header of comment lines, then docs/evidence/T-07b/e3/e3-type-b.txt lines 8-47 byte for byte; and
       e3-type-b.txt lines 8-45 equal docs/evidence/T-07b/read-stop.md lines 159-196 (R340's P1, R341).
  PP3  the part's rules: the only ones naming a plant device are R342's two (default__ham and default__ham__run, the
       motor's write); none names sim_ctl; none is a rule on default; default__ctl appears only in P1's derive_type
       and in the settypeid ability of default__ham__run (CTL_NAMED_BY).
  PP4  the header says what the design's header says (R343 reading 4).
Each condition is also shown failing on a one-change copy. Each failure message starts with the test's tag.
T-11 (R369 item 2): T-07b's part is no longer the file's tail, so the file is read up to the line before T-11's part
header (T11_HEADER; the whole file when it has none) and PP1-PP4 are checked on that text, unchanged. T-11's part is
tests/host/test_t11_policy_part.py's."""

import os
import re
import subprocess
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
POLICY = os.path.join(REPO, "target", "secpol", "lab-policy.txt")
TYPE_B = os.path.join(REPO, "docs", "evidence", "T-07b", "e3", "e3-type-b.txt")
READ_STOP = os.path.join(REPO, "docs", "evidence", "T-07b", "read-stop.md")
T07_BASE = "7c7af68"   # the commit before T-07b's stop 3 code: lab-policy.txt as T-07 left it (501 lines)
# the only statements of the part that may name default__ctl: P1's derive_type and the ability block that holds
# settypeid:default__ctl (HAM's run type switches into it; nothing is granted to default__ctl)
CTL_NAMED_BY = ("derive_type default__ham__run ctl default__ctl", "allow default__ham__run self:ability")
R342_HEADS = ["allow default__ham default:sim_motor", "allow default__ham__run default:sim_motor"]
R342_LINE = "allow default__ham__run default:sim_motor { write };"   # e3-type-b.txt line 47 (its statement)
T11_HEADER = "# ---- T-11:"   # the first line of T-11's part (R369 item 2); T-07b's part ends on the line before it
HEADER_SAYS = ("T-07b stop 3: HAM's types (R340's P1, R341) and R342's two statements",
               "The only rules here that name a plant device are R342's two",
               "QNX's policy compiler refuses a type switch that gains a right",
               "HAM never opens the motor itself",
               "ham_motor_open (R342, R343)")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def t07b_text(full):
    """The policy up to the line before T-11's part header (R369 item 2), or the whole file when it has none."""
    i = full.find("\n" + T11_HEADER)
    return full if i < 0 else full[:i + 1]


def unwrap(lines):
    return " ".join(l.lstrip("#").strip() for l in lines)


def rules(text):
    """(head, body) of every `<head> { <body> };` block and every one-line `<statement>;` (comments removed)."""
    code = re.sub(r"#[^\n]*", "", text)
    blocks = [(m.group(1).strip(), m.group(2).split()) for m in re.finditer(r"(?ms)^(allow\w*\s+[^{;]*)\{(.*?)\};", code)]
    rest = re.sub(r"(?ms)^allow\w*\s+[^{;]*\{.*?\};", "", code)
    return blocks + [(s.strip(), []) for s in rest.split(";") if s.strip()]


def part_problems(full, base, type_b, read_stop):
    p = []
    if base.count("\n") != 501 or not base.endswith("\n"):
        p.append("PP1: the base policy is not 501 lines")
    if not full.startswith(base):
        return p + ["PP1: lab-policy.txt's first 501 lines are not its blob at %s" % T07_BASE]
    tail = full[len(base):].split("\n")
    tb, rs = type_b.split("\n"), read_stop.split("\n")
    if tb[7:45] != rs[158:196]:
        p.append("PP2: e3-type-b.txt lines 8-45 are not read-stop.md lines 159-196")
    copied = tb[7:47]
    if len(tail) < len(copied) + 1 or tail[-1] != "" or tail[-1 - len(copied):-1] != copied:
        p.append("PP2: the part does not end with e3-type-b.txt lines 8-47 byte for byte")
        return p
    header = tail[:-1 - len(copied)]
    if not header or any(l and not l.startswith("#") for l in header):
        p.append("PP2: the header holds a line that is not a comment or blank")
    said = unwrap(header)
    for s in HEADER_SAYS:
        if s not in said:
            p.append("PP4: the header does not say %r" % s)
    part = "\n".join(tail)
    rs_ = rules(part)
    device = [h for h, b in rs_ if re.search(r"\bsim_(motor|ctl)\b", h + " " + " ".join(b))]
    if device != R342_HEADS:
        p.append("PP3: the rules naming a plant device are %r, not R342's two" % device)
    for h, b in rs_:
        if re.match(r"allow\w*\s+default(\s|\{|$)", h):
            p.append("PP3: a rule on default: %r" % h)
        if "default__ctl" in h + " " + " ".join(b) and h not in CTL_NAMED_BY:
            p.append("PP3: a rule for default__ctl: %r" % h)
    return p


class TestPolicyPart(unittest.TestCase):
    maxDiff = None
    longMessage = False

    def setUp(self):
        self.base = subprocess.run(["git", "-C", REPO, "show", "%s:target/secpol/lab-policy.txt" % T07_BASE],
                                   capture_output=True, text=True, check=True, timeout=30).stdout
        self.full = t07b_text(read(POLICY))
        self.type_b = read(TYPE_B)
        self.read_stop = read(READ_STOP)

    def test_the_committed_part(self):
        got = part_problems(self.full, self.base, self.type_b, self.read_stop)
        self.assertEqual(got, [], "PP: the committed part: %r" % got)
        self.assertGreater(len(self.full), len(self.base), "PP2: no part is appended")

    def test_each_condition_fails_once(self):
        f, b, t, r = self.full, self.base, self.type_b, self.read_stop
        self.assertEqual((f.count(R342_LINE), t.count(R342_LINE)), (1, 1), "PP3-mutant anchor %r" % R342_LINE)
        cases = (
            ("PP1", f.replace("allow default__ctl default:sim_motor {", "allow default__ctl default:sim_motor  {", 1),
             b, t, r, "first 501 lines"),
            ("PP2-copy", f.replace("derive_type default__ham__run ctl default__ctl;",
                                   "derive_type default__ham__run ctl default__ctl ;"), b, t, r, "byte for byte"),
            ("PP2-p1", f, b, t, r.replace("derive_type default ham default__ham;", "derive_type default ham default__hum;"),
             "read-stop.md lines 159-196"),
            ("PP2-header", f.replace("# ---- T-07b stop 3:", "type x_t;\n# ---- T-07b stop 3:"), b, t, r,
             "not a comment"),
            # PP3's mutants change line 47 (R342's second statement) in the part and in e3-type-b.txt alike, so PP2's
            # copy check still passes and PP3 is reached
            ("PP3-device", f.replace(R342_LINE, R342_LINE.replace("sim_motor { write }", "sim_ctl { open }")), b,
             t.replace(R342_LINE, R342_LINE.replace("sim_motor { write }", "sim_ctl { open }")), r, "plant device"),
            ("PP3-default", f.replace(R342_LINE, R342_LINE.replace("allow default__ham__run ", "allow default ")), b,
             t.replace(R342_LINE, R342_LINE.replace("allow default__ham__run ", "allow default ")), r,
             "a rule on default"),
            ("PP3-ctl", f.replace(R342_LINE, R342_LINE.replace("allow default__ham__run ", "allow default__ctl ")), b,
             t.replace(R342_LINE, R342_LINE.replace("allow default__ham__run ", "allow default__ctl ")), r,
             "for default__ctl"),
            ("PP4", f.replace("HAM never opens the motor itself", "HAM opens the motor"), b, t, r, "does not say"),
        )
        for tag, nf, nb, nt, nr, needle in cases:
            with self.subTest(tag=tag):
                self.assertNotEqual((nf, nb, nt, nr), (f, b, t, r), "%s-mutant: the change changed nothing" % tag)
                got = part_problems(nf, nb, nt, nr)
                self.assertTrue(any(needle in x for x in got), "%s-mutant: %r not among %r" % (tag, needle, got))


if __name__ == "__main__":
    unittest.main()
