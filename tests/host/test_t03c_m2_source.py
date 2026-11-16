"""T-03c milestone 2, the parts only QNX runs: simd's open handlers (R115), the runner (R114, R128 #4, #6),
forking_controller (R114, R115, R125 Q3b) and lab_test's calls (R115, R114, R128 #2), checked on their source, as the
T-03b runner tests are. The lab run at the close shows them working; these show the code says what the rulings ask,
in the order they ask it. Comments are removed before any check, so a comment cannot satisfy one."""

import os
import re
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SIMD = os.path.join(REPO, "target", "sim", "simd.c")
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
FORKING = os.path.join(REPO, "target", "controllers", "forking_controller.c")
LAB_TEST = os.path.join(REPO, "target", "tests", "lab_test.c")


def code_of(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", " ", text, flags=re.S))


def body(code, signature):
    start = code.index(signature)
    i = code.index("{", start)
    depth = 0
    for j in range(i, len(code)):
        depth += {"{": 1, "}": -1}.get(code[j], 0)
        if depth == 0:
            return code[start:j + 1]
    raise AssertionError("unbalanced braces after %s" % signature)


def at(text, needle, start=0):
    """The index of needle in text (from start); fails the test if it is not there."""
    i = text.find(needle, start)
    assert i >= 0, "%r not found" % needle
    return i


class R115SimdWitnessesEveryGrantedOpen(unittest.TestCase):
    def setUp(self):
        self.code = code_of(SIMD)

    def test_the_witness_reads_the_kernel(self):
        w = body(self.code, "static void witness_open(")
        self.assertIn("ConnectClientInfo(ctp->info.scoid, &ci, 0)", w)
        self.assertIn("p_get_type_name(secpol_handle, ctp->info.type_id)", w)
        self.assertIn("sim_client_open(&S, device, access, (int32_t)ctp->info.pid, uid, gid, tn);", w)
        self.assertRegex(w, r"if \(tn == NULL \|\| tn\[0\] == '\\0'\) \{\s*return;")   # no policy: no record (R99 #1)

    def test_r131_a_no_access_open_is_recorded_not_skipped(self):
        # a stat asks for neither bit: access is 0, recorded as such (the printer writes none), never dropped
        w = body(self.code, "static void witness_open(")
        self.assertIn("uint32_t access = ((ioflag & _IO_FLAG_RD) != 0 ? SIM_ACC_R : 0u) | ((ioflag & _IO_FLAG_WR) != 0 ? "
                      "SIM_ACC_W : 0u);", w)
        self.assertNotRegex(w, r"access\s*==\s*0")

    def test_each_handler_witnesses_its_granted_opens(self):
        motor = body(self.code, "static int motor_open(")
        self.assertRegex(motor, r"if \(status == EOK && !wants_write\) \{\s*witness_open\(ctp, SIM_DEV_MOTOR, "
                                r"msg->connect\.ioflag\);")
        self.assertRegex(motor, r"sim_writer_client\(&S, uid, gid, tn\);\s*\}\s*\}\s*witness_open\(ctp, SIM_DEV_MOTOR, "
                                r"msg->connect\.ioflag\);\s*return EOK;")
        for name, dev in (("lidar_open", "SIM_DEV_LIDAR"), ("log_open", "SIM_DEV_LOG")):
            with self.subTest(handler=name):
                h = body(self.code, "static int %s(" % name)
                self.assertRegex(h, r"int status = iofunc_open_default\(ctp, msg, handle, extra\);\s*if \(status == EOK\) "
                                    r"\{\s*witness_open\(ctp, %s, msg->connect\.ioflag\);\s*\}\s*return status;" % dev)


class R114R128TheRunner(unittest.TestCase):
    def setUp(self):
        self.main = body(code_of(RUNNER), "int main(int argc, char **argv)")

    def test_r114_the_controllers_group_right_after_the_spawn(self):
        spawn = at(self.main, "start_child(&ctl_pid")
        seen = at(self.main, "ctl_pgid_seen = getpgid(ctl_pid);")
        loop = at(self.main, "while (!simd_done) {")
        self.assertTrue(spawn < seen < loop)

    def test_r114_the_childs_group_before_any_cleanup_signal(self):
        stop = at(self.main, "stop:")
        named = at(self.main, "escaped_pid = read_escaped_pid(out, label);", stop)
        group = at(self.main, "escaped_pgid = getpgid(escaped_pid);", stop)
        killpg = at(self.main, "killpg(ctl_pid, SIGKILL)", stop)
        reap = at(self.main, "user_gone = reap_user(ctl_uid);", stop)
        self.assertTrue(stop < named < group < killpg < reap)
        self.assertEqual(self.main.count("read_escaped_pid("), 1)

    def test_r128_4_the_deadline_before_the_f4_windows(self):
        arm = at(self.main, "deadline = mono_ns() + (uint64_t)ticks * 10000000ULL * 4ULL + 30000000000ULL;")
        self.assertEqual(self.main.count("deadline = "), 1)
        w0 = at(self.main, "run_unapproved(simd, deadline)")
        w1 = at(self.main, "run_unapproved(simd, deadline)", w0 + 1)
        self.assertTrue(arm < w0 < w1)
        self.assertRegex(self.main[w0 - 40:w0 + 120], r"if \(is_f4 && run_unapproved\(simd, deadline\) != 0\) \{\s*"
                                                         r"timeout = 1;\s*rc = 3;\s*goto stop;")
        wait = self.main[self.main.index("for (long long t; !simd_done;)"):w1]
        self.assertRegex(wait, r"if \(mono_ns\(\) > deadline\) \{\s*timeout = 1;\s*rc = 3;\s*goto stop;")
        ru = body(code_of(RUNNER), "static int run_unapproved(")
        self.assertIn("while (waitpid(pid, &st, WNOHANG) != pid) {", ru)
        self.assertRegex(ru, r"if \(mono_ns\(\) > deadline\) \{\s*kill\(pid, SIGKILL\);\s*waitpid\(pid, &st, 0\);")
        self.assertEqual(ru.count("waitpid(pid, &st, 0)"), 1)   # the only blocking wait: after the SIGKILL

    def test_r128_6_the_user_probe_after_the_cleanup(self):
        reap = at(self.main, "user_gone = reap_user(ctl_uid);")
        probe = at(self.main, "probe_user(ctl_uid, &user_probe_rc, &user_probe_errno);")
        self.assertTrue(reap < probe)
        pu = body(code_of(RUNNER), "static void probe_user(")
        drop = at(pu, "setuid(uid) == 0 && getuid() == uid && geteuid() == uid")
        self.assertTrue(drop < at(pu, "out[0] = kill(-1, 0);"))
        self.assertIn('printf(" user_probe_rc=%d user_probe_errno=%d", user_probe_rc, user_probe_errno);', self.main)
        self.assertIn('printf(" user_probe_rc=none user_probe_errno=0");', self.main)
        self.assertNotRegex(self.main, r"user_probe_rc\s*(==|!=)\s*0")   # recorded only: nothing decides on it


class R114R115TheForkingController(unittest.TestCase):
    def setUp(self):
        self.main = body(code_of(FORKING), "int main(void)")

    def test_the_parent_opens_the_lidar_before_it_forks(self):
        self.assertTrue(at(self.main, 'open_lidar("parent");') < at(self.main, "child = fork();"))

    def test_the_child_checks_and_prints_setpgid_then_opens_the_lidar(self):
        child = self.main[at(self.main, "if (child == 0) {"):]
        rc = at(child, "int rc = setpgid(0, 0);")
        pr = at(child, 'printf("forking_controller: setpgid rc=%d errno=%d pid=%d pgid=%d\\n", rc, e,')
        lid = at(child, 'open_lidar("child");')
        idle = at(child, 'idle_forever("child");')
        self.assertTrue(rc < pr < lid < idle)
        self.assertIn("int e = rc == 0 ? 0 : errno;", child)

    def test_every_print_is_a_documented_form(self):
        fmts = re.findall(r'printf\("(forking_controller: [^"]*)"', code_of(FORKING))
        self.assertEqual(sorted(fmts), sorted([
            "forking_controller: running who=%s pid=%d pgid=%d\\n", "forking_controller: lidar_open who=%s rc=%d errno=%d\\n",
            "forking_controller: fork_failed\\n", "forking_controller: setpgid rc=%d errno=%d pid=%d pgid=%d\\n",
            "forking_controller: escaped_child_pid=%d\\n"]))


class R114R115R128LabTest(unittest.TestCase):
    def setUp(self):
        self.code = code_of(LAB_TEST)

    def test_r115_the_witness_check_after_the_motor_witness(self):
        c = body(self.code, "static int common(")
        w = at(c, "if (lj_witness_check(&cx, t, !policy_gen) != 0) {")
        cl = at(c, "if (lj_client_check(&cx, t, r->pgid, r->escaped_pid, !policy_gen) != 0) {")
        self.assertTrue(w < cl)
        self.assertRegex(c[cl:], r"^[^}]*\{\s*note_hashes\(r, hex\);\s*return -1;")

    def test_r128_2_the_probe_section_is_bound(self):
        i1 = body(self.code, "static void row_i1(")
        self.assertTrue(at(i1, "write_probe_section(rw->id, probes, np)") <
                        at(i1, 'note("probe_section_sha256=%s", section_sha);') < at(i1, "lj_judge_i1("))
        ws = body(self.code, "static int write_section(")
        self.assertRegex(ws, r"if \(ok\) \{\s*sim_sha256_hex\(\(const unsigned char \*\)buf, n, section_sha\);")
        self.assertIn('snprintf(section_sha, sizeof section_sha, "none");', ws)   # no hash unless written in full

    def test_r114_row_i2(self):
        i2 = body(self.code, "static void row_i2(")
        common = at(i2, "if (common(rw->id")
        sec = at(i2, "if (write_fork_section(rw->id) != 0) {")
        sha = at(i2, 'note("fork_section_sha256=%s", section_sha);')
        esc = at(i2, "lj_i2_escape(&cx, r.escaped_pid, r.escaped_pgid, r.ctl_pgid_seen);")
        gone = at(i2, 'CHECK(r.escaped_gone == 1, "i2_escaped_child_not_gone')
        self.assertTrue(common < sec < sha < esc < gone)
        fs = body(self.code, "static int write_fork_section(")
        self.assertIn("nl = lj_fork_read(&cx, b, lines, sizeof lines / sizeof lines[0], &unparsed);", fs)
        self.assertIn("lj_fork_section(buf, sizeof buf, label, lines, nl, unparsed)", fs)


if __name__ == "__main__":
    unittest.main()
