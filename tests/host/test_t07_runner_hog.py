"""T-07 M3 (card scope 5; R326 item 6; R329 Q-L3, Q-L5, C1): the runner starts and stops F7's hog, and the hog has a
security type of its own; checked on the text (the runner runs only on QNX; the block's rows show its behaviour, A5).

- The runner spawns the hog with start_hog: its own process group, uid/gid LAB_HOG_UID/LAB_HOG_GID = 1001 (never 0),
  the type tag "hog", SIGUSR1 and SIGTERM in the spawn's signal mask; after the device wait and before the
  controller's spawn, with a descriptor sweep of its own before it.
- --hog is required exactly when the scenario declares F7.
- Its wall bound is f7_ticks x 10 ms when f7_priority is above the runner's priority, plus HOG_MARGIN_MS below it.
- In the wait loop: SIGUSR1 at a polled tick >= f7_at_tick, SIGTERM at >= f7_at_tick + f7_ticks; after the run a
  SIGTERM, then SIGKILL to its group if it has not ended; a HOG line in the runner section.
- target/secpol/lab-policy.txt: the committed text unchanged and one appended block, whose rules are exactly the hog's
  type, its derive_type, the unapproved_client's three abilities and the base type's one libsecpol link rule.
Each condition is also shown failing on a one-change copy. Each failure message starts with the test's tag."""

import os
import re
import subprocess
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
POLICY = os.path.join(REPO, "target", "secpol", "lab-policy.txt")
CARD_BASE = "143d156"   # the owner's commit of the T-07 card: the policy as the card found it
# T-07b (R346, design section (d), the stated reason): T-07b's part follows T-07's last line (501) and
# test_t07b_policy_part pins it byte for byte; this test judges the text up to that line (judged()), and the hog's
# device rule on the whole file
T07_END = "7c7af68"   # the policy as T-07 left it


def strip(text):
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return re.sub(r"//[^\n]*", " ", text)


def body(code, name):
    m = re.search(r"(?m)^(?:static\s+)?[\w\s\*]+?\b%s\s*\([^;{]*\)\s*\{" % name, code)
    if not m:
        return ""
    return code[m.end():code.find("\n}", m.end())]


def runner_problems(raw):
    code, p = strip(raw), []
    if not re.search(r"#define LAB_HOG_UID 1001\b", code) or not re.search(r"#define LAB_HOG_GID 1001\b", code):
        p.append("the hog's uid and gid are not 1001")
    if not re.search(r'#define LAB_HOG_TYPE "hog"', code):
        p.append("the hog's type tag is not hog")
    sh = body(code, "start_hog")
    for flag in ("POSIX_SPAWN_SETPGROUP", "POSIX_SPAWN_SETCRED", "POSIX_SPAWN_SETSIGMASK"):
        if flag not in sh:
            p.append("start_hog does not set %s" % flag)
    if not re.search(r"posix_spawnattr_setpgroup\(&at, \(pid_t\)0\);", sh):
        p.append("start_hog does not put the hog in its own process group")
    if not re.search(r"posix_spawnattr_setcred\(&at, LAB_HOG_UID, LAB_HOG_GID\)", sh):
        p.append("start_hog does not set the hog's credentials")
    if not re.search(r"sigaddset\(&mask, SIGUSR1\);\s*sigaddset\(&mask, SIGTERM\);", sh) or \
            "posix_spawnattr_setsigmask(&at, &mask)" not in sh:
        p.append("start_hog does not block SIGUSR1 and SIGTERM in the spawn")
    if not re.search(r"p_settypeid\(NULL, &at, LAB_HOG_TYPE, 0\)", sh):
        p.append("start_hog does not set the hog's type")
    main = code[code.find("int main(int argc, char **argv)"):]
    wait = main.find('device_wait_line(SIM_LIDAR_PATH, "open_failed"')
    sweep = main.find("lab_fd_cloexec_from(3, hmust")
    hog = main.find("start_hog(&hog_pid, hog, hargv, hog_fd)")
    ctl = main.find("start_child(&ctl_pid")
    if not 0 <= wait < sweep < hog < ctl:
        p.append("the hog is not spawned after the device wait and its own sweep, and before the controller")
    if not re.search(r"if \(f7\.declared != \(hog != NULL\)\) \{\s*return usage\(", main):
        p.append("--hog is not required exactly when F7 is declared")
    if not re.search(r"hog_wall_ms = span \* 10u \+ \(f7\.priority > RUNNER_PRIO \? 0u : HOG_MARGIN_MS\);", main):
        p.append("the hog's wall bound is not its span above the runner's priority, plus the margin below")
    if not re.search(r"\(unsigned long long\)t >= f7\.at_tick\) \{\s*kill\(hog_pid, SIGUSR1\);", main):
        p.append("the go is not SIGUSR1 at a tick >= f7_at_tick")
    if not re.search(r"\(unsigned long long\)t >= \(unsigned long long\)f7\.at_tick \+ f7\.ticks\) \{\s*"
                     r"kill\(hog_pid, SIGTERM\);", main):
        p.append("the stop is not SIGTERM at a tick >= f7_at_tick + f7_ticks")
    stop = main.find("\nstop:")
    tail = main[stop:] if stop >= 0 else ""
    if not re.search(r"kill\(hog_pid, SIGTERM\);", tail) or not re.search(r"killpg\(hog_pid, SIGKILL\)", tail):
        p.append("after the run the hog is not ended (SIGTERM, then SIGKILL to its group)")
    if not re.search(r'printf\("HOG path=%s hog_sha256=%s pid=%d pgid=%d cred_uid=%d cred_gid=%d settypeid=%s', main):
        p.append("the runner prints no HOG line")
    return p


HOG_RULES = ["type default__hog;", "derive_type default hog default__hog;", "allow default__hog self:ability {",
             "prot_exec", "pgrp", "map_fixed", "};", "allow_link default__hog {", "/proc/boot/libsecpol.so.1", "};"]


def policy_problems(old, new):
    p = []
    if not new.startswith(old):
        return ["the committed policy text is not kept as it was (the new text does not start with it)"]
    rules = [l.strip() for l in new[len(old):].splitlines() if l.strip() and not l.strip().startswith("#")]
    if rules != HOG_RULES:
        p.append("the appended rules are %r, not the hog's" % rules)
    for l in new.splitlines():
        if re.match(r"\s*allow default__hog default:", l):
            p.append("default__hog is granted a device permission: %r" % l)
    return p


def judged(full, t07):
    """T-07b: the text TestHogType judges: the file up to T-07's last line when it starts with T-07's text, else the
    whole file, so a change to the hog's block (or anything before it) is still judged here."""
    return full[:len(t07)] if full.startswith(t07) else full


class TestRunnerStartsTheHog(unittest.TestCase):
    def setUp(self):
        with open(RUNNER, encoding="utf-8") as f:
            self.raw = f.read()

    def test_real_source(self):
        self.assertEqual(runner_problems(self.raw), [], "F7-runner")

    def test_each_condition_fails_once(self):
        cases = [("#define LAB_HOG_UID 1001", "#define LAB_HOG_UID 0", "uid and gid"),
                 ('#define LAB_HOG_TYPE "hog"', '#define LAB_HOG_TYPE "ctl"', "type tag"),
                 ("POSIX_SPAWN_SETSIGMASK;", "0;", "POSIX_SPAWN_SETSIGMASK"),
                 ("    posix_spawnattr_setpgroup(&at, (pid_t)0);", "    (void)0;", "its own process group"),
                 ("    posix_spawnattr_setcred(&at, LAB_HOG_UID, LAB_HOG_GID);\n", "", "credentials"),
                 ("    sigaddset(&mask, SIGUSR1);\n", "", "block SIGUSR1"),
                 ("        p_settypeid(NULL, &at, LAB_HOG_TYPE, 0);", "        (void)0;", "the hog's type"),
                 ("    if (f7.declared != (hog != NULL)) {", "    if (0) {", "--hog is not required"),
                 ("(f7.priority > RUNNER_PRIO ? 0u : HOG_MARGIN_MS)", "HOG_MARGIN_MS", "wall bound"),
                 ("                kill(hog_pid, SIGUSR1);", "                kill(hog_pid, SIGTERM);", "the go"),
                 ("                kill(hog_pid, SIGTERM);\n                term_tick = t;",
                  "                (void)0;\n                term_tick = t;", "the stop is not"),
                 ("            if (killpg(hog_pid, SIGKILL) == 0) {", "            if (0) {", "not ended"),
                 ('        printf("HOG path=', '        fprintf(stderr, "HOG path=', "no HOG line")]
        for old, new, needle in cases:
            with self.subTest(change=old[:40]):
                self.assertEqual(self.raw.count(old), 1, "F7-runner-mutant anchor %r" % old)
                got = runner_problems(self.raw.replace(old, new))
                self.assertTrue(any(needle in x for x in got), "F7-runner-mutant: %s not among %r" % (needle, got))


class TestHogType(unittest.TestCase):
    def setUp(self):
        self.old = subprocess.run(["git", "-C", REPO, "show", "%s:target/secpol/lab-policy.txt" % CARD_BASE],
                                  capture_output=True, text=True, check=True, timeout=30).stdout
        self.t07 = subprocess.run(["git", "-C", REPO, "show", "%s:target/secpol/lab-policy.txt" % T07_END],
                                  capture_output=True, text=True, check=True, timeout=30).stdout
        with open(POLICY, encoding="utf-8") as f:
            self.full = f.read()
        self.new = judged(self.full, self.t07)

    def test_only_the_hogs_type_is_added(self):
        self.assertTrue(self.old.strip(), "F7-policy: the card's policy is empty")
        self.assertEqual(policy_problems(self.old, self.new), [], "F7-policy")
        hog = [l for l in self.full.splitlines() if re.match(r"\s*allow default__hog default:", l)]
        self.assertEqual(hog, [], "F7-policy: default__hog is granted a device permission in the file: %r" % hog)

    def test_a_hog_block_change_is_judged_on_the_whole_file(self):
        # T-07b (F-M3-1): with T-07b's part after it, a change inside the hog's block makes the file stop starting with
        # T-07's text, so the whole file is judged, and the appended rules are then not the hog's alone
        anchor = "    map_fixed\n"
        i = self.full.rindex(anchor, 0, len(self.t07))
        self.assertGreater(i, len(self.old), "F7-policy-t07b: the last map_fixed before line 501 is not in the hog's block")
        changed = self.full[:i] + anchor + "    fork\n" + self.full[i + len(anchor):]
        got = policy_problems(self.old, judged(changed, self.t07))
        self.assertTrue(any("appended rules" in x for x in got), "F7-policy-t07b: %r" % got)

    def test_each_condition_fails_once(self):
        tail = self.new[len(self.old):]
        for new, needle in ((self.old + tail.replace("    map_fixed\n", "    map_fixed\n    fork\n"), "appended rules"),
                            (self.new + "allow default__hog default:sim_motor {\n    write\n};\n", "device permission"),
                            (self.new.replace("allow default__ctl default:sim_motor {", "allow default__ctl x {"),
                             "committed policy text")):
            with self.subTest(needle=needle):
                got = policy_problems(self.old, new)
                self.assertTrue(any(needle in x for x in got), "F7-policy-mutant: %s not among %r" % (needle, got))


if __name__ == "__main__":
    unittest.main()
