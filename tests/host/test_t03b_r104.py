"""T-03b, ruling R104 #1: row I1 expects stat() to work on /dev/sim/log and to be refused EPERM on /dev/sim/ctl, for
the controller's user and type. The reason is design, cited from target/secpol/lab-policy.txt beside the judge's table
(target/include/lab_judge.h) and in docs/evidence/T-03b/isolation.md. This module checks that the cited lines still
say what the citation claims, and that both places cite them, so an edit to the policy cannot leave a stale reason
behind (written before the code; red on 2d3b54a, green after: docs/evidence/T-03b/r104_redgreen.py)."""

import os
import re
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
POLICY = os.path.join(REPO, "target", "secpol", "lab-policy.txt")
JUDGE = os.path.join(REPO, "target", "include", "lab_judge.h")
ISOLATION = os.path.join(REPO, "docs", "evidence", "T-03b", "isolation.md")
# the citation, as both places write it
CITES = ("lab-policy.txt lines 18-19", "line 83", "lines 89-91", "lines 105-114")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def rules(text):
    """Every rule block of the policy: (head, body) for `<head> { <body> };` (comments removed)."""
    code = re.sub(r"#[^\n]*", "", text)
    return [(m.group(1).strip(), m.group(2)) for m in re.finditer(r"(?ms)^(allow\w*\s+[^{;]*)\{(.*?)\};", code)]


class ThePolicySaysWhatTheCitationClaims(unittest.TestCase):
    def setUp(self):
        self.text = read(POLICY)
        self.lines = self.text.splitlines()

    def line(self, n):
        return self.lines[n - 1]

    def test_two_device_classes_only_and_none_for_the_log(self):
        # lines 18-19: the only classes the policy declares; nothing guards /dev/sim/log
        self.assertTrue(self.line(18).startswith("class sim_motor { write };"), self.line(18))
        self.assertTrue(self.line(19).startswith("class sim_ctl { open };"), self.line(19))
        self.assertEqual([i + 1 for i, l in enumerate(self.lines) if l.startswith("class ")], [18, 19])
        self.assertNotRegex(re.sub(r"#[^\n]*", "", self.text), r"sim_log|/dev/sim/log\s*:")

    def test_simd_attaches_the_log_path(self):
        # line 83, inside `allow_attach default { ... }` (lines 80-85): simd (type default) may attach it
        self.assertEqual(self.line(80), "allow_attach default {")
        self.assertEqual(self.line(83), "    /dev/sim/log")
        self.assertEqual(self.line(85), "};")

    def test_ctl_is_granted_to_the_base_type_only(self):
        # lines 89-91: sim_ctl:open for `default`; no other type names sim_ctl
        self.assertEqual(self.lines[88:91], ["allow default default:sim_ctl {", "    open", "};"])
        heads = [h for h, _ in rules(self.text) if "sim_ctl" in h]
        self.assertEqual(heads, ["allow default default:sim_ctl"])

    def test_the_controller_type_gets_the_motor_and_no_ctl(self):
        # lines 105-114: the rules for default__ctl
        self.assertEqual(self.line(105), "# === Rules for type default__ctl ============")
        self.assertEqual(self.lines[111:114], ["allow default__ctl default:sim_motor {", "    write", "};"])
        ctl = [(h, b) for h, b in rules(self.text) if re.match(r"allow\w*\s+default__ctl\b", h)]
        self.assertEqual([h for h, _ in ctl], ["allow default__ctl self:ability", "allow default__ctl default:sim_motor"])
        self.assertFalse(any("sim_ctl" in h + b for h, b in ctl))


class TheCitationIsBesideTheExpectation(unittest.TestCase):
    def test_the_judge_cites_the_policy_beside_its_table(self):
        h = read(JUDGE)
        i = h.index("LJ_I1_WANT[] = {")
        comment = h[h.rindex("/*", 0, i):i]
        for c in CITES:
            self.assertIn(c, comment, c)
        self.assertRegex(h[i:h.index("};", i)], r'\{\s*"stat_log"\s*,\s*0\s*\}')
        self.assertRegex(h[i:h.index("};", i)], r'\{\s*"stat_ctl"\s*,\s*EPERM\s*\}')

    def test_isolation_md_cites_the_policy_in_both_stat_rows(self):
        rows = {m.group(1): m.group(0) for m in re.finditer(r"(?m)^\| `(stat_log|stat_ctl)` \|.*$", read(ISOLATION))}
        self.assertEqual(sorted(rows), ["stat_ctl", "stat_log"])
        plain = {k: v.replace("`", "") for k, v in rows.items()}   # Markdown code marks aside, the same text
        for c in ("lab-policy.txt lines 18-19", "line 83"):
            self.assertIn(c, plain["stat_log"], c)
        for c in ("lab-policy.txt lines 89-91", "lines 105-114"):
            self.assertIn(c, plain["stat_ctl"], c)
        self.assertRegex(rows["stat_log"], r"\| `rc=0`[^|]*\|$")
        self.assertRegex(rows["stat_ctl"], r"\| `EPERM`[^|]*\|$")


if __name__ == "__main__":
    unittest.main()
