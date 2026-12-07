"""T-11 source guards for simd (docs/evidence/T-11/plan.md, Q-P3 and Q-P4; R366 items 2, 3, 5, 6), read from the
source, never run. tests/host/test_simd_source.py is not edited; its helpers strip comments and string literals first,
so prose can neither satisfy nor break a check. Each check below is shown failing once on a planted copy (the M
tests); each failure message starts with its tag.
- V1: motor_write's contract-5 branch is the first statement after `now = now_ns();`, is taken only when
  sim_contract_version(&S.sc) is 5, calls sim_cmd_precheck5, resmgr_msgget of nbytes, sim_cmd_apply5 and
  _IO_SET_WRITE_NBYTES in that order, and returns; with the branch taken out, motor_write is ebb52d2's, token for
  token (a contract-4 run takes today's code: Requirement 6.A).
- V2: motor_devctl's two new cases (status 3, events 3) each answer ENOTTY first unless contract 5; with them and their
  two reply buffers taken out, motor_devctl is ebb52d2's.
- V3: /dev/sim/scan is attached once, at scan_path, only inside `if (sim_scan_attached(&S.sc))`, with its own six
  handlers and mode 0444, and detached when attached (from T-11b step 4, the read through its REJECT wrapper
  scan_read_rec: plan section 4 and R379 item 1).
- V4: the scan's handlers: an open for writing gets EPERM before the default open, a granted open is witnessed as
  SIM_DEV_SCAN; a full-size read is held under sim_f6_hold exactly as the lidar's, a short one gets EMSGSIZE, a read
  answers sim_scan_read's reading; unblock answers EINTR, close_dup EBADF; release_held_reads answers the held scan
  reads with sim_scan_read after its fault-end check; the end of the run answers them EIO.
- V5: the new handlers do no I/O; the new wrappers call only their rule and sim_stamp and keep test_simd_source's
  wall-side rules (sim_scan.h's fields included).
- V6: the prefix: SIM_DEV_PREFIX unless --prefix, checked by sim_prefix_ok; a contract-4 run with another prefix is
  refused with exit 2; both before main's first attach or channel; the five paths are built from the prefix and every
  attach uses one of them, never a SIM_*_PATH constant; S.prefix is set before sim_print_launch.
- V7: the scenario is read once with read_head(scen_path, SIM_SCENARIO_V5_MAX_BYTES + 1u, &len), which reads at most
  its max bytes, so the parser gives every size refusal its reason (D7.4 (a), R366 item 6).
"""

import os
import re
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from test_simd_source import (C_KEYWORDS, IO_CALL, RULE_FIELD, definitions, functions, pointer_fields,  # noqa: E402
                              strip, wall_side_c_problems)

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SIMD = os.path.join(REPO, "target", "sim", "simd.c")
INCLUDE = os.path.join(REPO, "target", "include")
OLD = "ebb52d2"   # the owner's commit of R366: simd.c before T-11's code
NEW_HANDLERS = ("scan_open", "scan_read", "scan_unblock", "scan_close_dup", "scan_write", "scan_devctl", "read_head")
WRAPPERS5 = {"sim_cmd_precheck5": {"sim_rule_cmd_precheck5", "sim_stamp"},
             "sim_cmd_apply5": {"sim_rule_cmd_apply5", "sim_stamp"}}
TOKENS = re.compile(r"\w+|[^\w\s]")


def rx(text):
    """A regex for C text written with spaces between its tokens: each token as written, any whitespace between."""
    return r"\s*".join(re.escape(t) for t in text.split())


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def old_simd():
    return subprocess.run(["git", "-C", REPO, "--no-replace-objects", "show", "%s:target/sim/simd.c" % OLD],
                          check=True, capture_output=True, text=True, timeout=60).stdout


def same(a, b):
    return TOKENS.findall(a) == TOKENS.findall(b)


def cut_block(body, head):
    """(body without the first block that starts with the regex head, that block), or (None, None) if absent."""
    m = re.search(head, body)
    if m is None:
        return None, None
    depth, i = 0, body.index("{", m.start())
    while True:
        depth += {"{": 1, "}": -1}.get(body[i], 0)
        if depth == 0:
            return body[:m.start()] + body[i + 1:], body[m.start():i + 1]
        i += 1


def write_problems(code, old):
    fns, p = functions(code), []
    mw = fns.get("motor_write", "")
    rest, branch = cut_block(mw, r"\bif\s*\(\s*sim_contract_version\s*\(\s*&S\.sc\s*\)\s*==\s*5u\s*\)\s*\{")
    if branch is None:
        return ["V1: motor_write has no `if (sim_contract_version(&S.sc) == 5u) {` branch"]
    if not re.search(r"\bnow\s*=\s*now_ns\s*\(\s*\)\s*;\s*$", mw[:mw.index(branch)]):
        p.append("V1: the contract-5 branch is not the first statement after now = now_ns();")
    calls = [c for c in re.findall(r"\b(\w+)\s*\(", branch) if c not in C_KEYWORDS]
    if calls != ["sim_contract_version", "sim_cmd_precheck5", "resmgr_msgget", "sim_cmd_apply5",
                 "_IO_SET_WRITE_NBYTES"]:
        p.append("V1: the contract-5 branch calls %r" % calls)
    if not re.search(r"\bresmgr_msgget\s*\(\s*ctp\s*,\s*buf5\s*,\s*nbytes\s*,\s*sizeof msg->i\s*\)\s*!=\s*\(ssize_t\)"
                     r"\s*nbytes\s*\)\s*\{\s*return\s+EIO\s*;", branch):
        p.append("V1: the contract-5 branch does not read exactly nbytes into buf5 (EIO otherwise)")
    if not re.search(r"\b_IO_SET_WRITE_NBYTES\s*\(\s*ctp\s*,\s*nbytes\s*\)\s*;\s*return\s+EOK\s*;\s*\}$", branch):
        p.append("V1: the contract-5 branch does not end by returning EOK")
    if not same(rest, functions(strip(old)).get("motor_write", "")):
        p.append("V1: without its contract-5 branch, motor_write is not %s's" % OLD)
    return p


def devctl_problems(code, old):
    body, p = functions(code).get("motor_devctl", ""), []
    for dcmd, out, copy in (("STATUS3", "st3_out", "sim_status3_copy"), ("EVENTS3", "ev3_out", "sim_events3_copy")):
        case = rx("case ( unsigned ) DCMD_SIM_MOTOR_%s : if ( sim_contract_version ( &S.sc ) != 5u ) {"
                  " return ENOTTY ; } %s ( &S , & %s ) ; data = & %s ; n = sizeof %s ; break ;"
                  % (dcmd, copy, out, out, out))
        if len(re.findall(case, body)) != 1:
            p.append("V2: the %s case is not `if (contract != 5) return ENOTTY;` then %s once" % (dcmd, copy))
        body = re.sub(case, " ", body)
        decl = r"static struct sim_motor_%s %s\s*;" % ("status3" if dcmd == "STATUS3" else "events3", out)
        if len(re.findall(decl, body)) != 1:
            p.append("V2: no one static %s" % out)
        body = re.sub(decl, " ", body)
    if not same(body, functions(strip(old)).get("motor_devctl", "")):
        p.append("V2: without its two new cases, motor_devctl is not %s's" % OLD)
    return p


def attach_problems(code):
    main, p = functions(code).get("main", ""), []
    attaches = re.findall(r"\b(?:p_)?resmgr_attach\s*\(([^;]*)\)\s*;", main)
    scan = [a for a in attaches if re.search(r"\bscan_path\b", a)]
    if len(scan) != 1 or not re.fullmatch(r"\s*dpp\s*,\s*&rattr\s*,\s*scan_path\s*,\s*_FTYPE_ANY\s*,\s*0\s*,\s*"
                                          r"&scan_connect_funcs\s*,\s*&scan_io_funcs\s*,\s*&scan_attr\s*", scan[0]):
        p.append("V3: /dev/sim/scan is not attached once as resmgr_attach(dpp, &rattr, scan_path, .., &scan_attr)")
    _, block = cut_block(main, r"\bif\s*\(\s*sim_scan_attached\s*\(\s*&S\.sc\s*\)\s*\)\s*\{")
    if block is None or not re.search(rx("scan_id = resmgr_attach ( dpp , &rattr , scan_path ,"), block):
        p.append("V3: the scan's attach is not inside if (sim_scan_attached(&S.sc))")
    for field, fn in (("connect_funcs.open", "scan_open"), ("io_funcs.read", "scan_read_rec"),
                      ("io_funcs.write", "scan_write"), ("io_funcs.devctl", "scan_devctl"),
                      ("io_funcs.unblock", "scan_unblock"), ("io_funcs.close_dup", "scan_close_dup")):
        if len(re.findall(r"\bscan_%s\s*=\s*%s\s*;" % (re.escape(field), fn), block or "")) != 1:
            p.append("V3: scan_%s is not set to %s once, inside the attach's block" % (field, fn))
    if not re.search(r"\biofunc_attr_init\s*\(\s*&scan_attr\s*,\s*S_IFCHR\s*\|\s*0444\s*,", block or ""):
        p.append("V3: the scan's attr is not S_IFCHR | 0444")
    if not re.search(r"\bif\s*\(\s*scan_id\s*!=\s*-1\s*\)\s*\{\s*resmgr_detach\s*\(\s*dpp\s*,\s*scan_id\s*,", main):
        p.append("V3: the scan is not detached when attached")
    return p


def handler_problems(code):
    fns, p = functions(code), []
    so = fns.get("scan_open", "")
    if not re.match(r"\s*" + rx("if ( ( msg->connect.ioflag & _IO_FLAG_WR ) != 0 ) { return EPERM ;"), so) or \
            not re.search(rx("witness_open ( ctp , SIM_DEV_SCAN ,"), so):
        p.append("V4: scan_open does not refuse write access (EPERM) first, or does not witness SIM_DEV_SCAN")
    sr = fns.get("scan_read", "")
    hold = re.search(rx("if ( _IO_READ_GET_NBYTES ( msg ) >= sizeof r && sim_f6_hold ( &S ) )"), sr)
    short = re.search(rx("if ( _IO_READ_GET_NBYTES ( msg ) < sizeof r ) { return EMSGSIZE ;"), sr)
    if hold is None or short is None or hold.start() > short.start() or "_RESMGR_NOREPLY" not in sr:
        p.append("V4: scan_read does not hold a full-size read under sim_f6_hold before the EMSGSIZE check")
    if not re.search(r"\bstatic struct sim_scan_reading r\s*;", sr) or \
            not re.search(rx("sim_scan_read ( &S , &r ) ; _IO_SET_READ_NBYTES ( ctp , sizeof r )"), sr):
        p.append("V4: scan_read does not answer sim_scan_read's reading, sizeof r bytes")
    if not re.search(r"\bMsgError\s*\(\s*ctp->rcvid\s*,\s*EINTR\s*\)", fns.get("scan_unblock", "")):
        p.append("V4: scan_unblock does not answer EINTR")
    if not re.search(r"\bMsgError\s*\(\s*scanwait\[i\]\.rcvid\s*,\s*EBADF\s*\)", fns.get("scan_close_dup", "")):
        p.append("V4: scan_close_dup does not answer EBADF")
    rh = fns.get("release_held_reads", "")
    gate = re.search(r"if\s*\(\s*!\s*sim_f6_release_now\s*\(\s*&S\s*\)\s*\)\s*\{\s*return;", rh)
    reply = re.search(rx("sim_scan_read ( &S , &scan_r ) ;") + r"\s*for\s*\([^)]*\)\s*" +
                      rx("{ if ( scanwait[i].used ) { (void) MsgReply ( scanwait[i].rcvid ,"), rh)
    if gate is None or reply is None or reply.start() < gate.start():
        p.append("V4: release_held_reads does not answer the held scan reads with sim_scan_read after its gate")
    if not re.search(r"MsgError\s*\(\s*scanwait\[i\]\.rcvid\s*,\s*EIO\s*\)", fns.get("main", "")):
        p.append("V4: the end of the run does not answer the still-held scan reads EIO")
    return p


def io_wrapper_problems(code, core):
    fns, p = functions(code), []
    for h in NEW_HANDLERS:
        if h not in fns:
            p.append("V5: no handler %s" % h)
        elif h != "read_head" and IO_CALL.search(fns[h]):
            p.append("V5: I/O in %s" % h)
    defs = definitions(strip(core))
    fields = pointer_fields([core] + [read(os.path.join(INCLUDE, n)) for n in ("sim_scenario.h", "sim_motor.h",
                                                                                "sim_lidar.h", "sim_scan.h")])
    for n, want in sorted(WRAPPERS5.items()):
        if n not in defs:
            p.append("V5: no wrapper %s" % n)
            continue
        params, body = defs[n]
        calls = {c for c in re.findall(r"\b(\w+)\s*\(", body) if c not in C_KEYWORDS}
        if calls != want:
            p.append("V5: %s calls %s, not just %s" % (n, sorted(calls), sorted(want)))
        m = RULE_FIELD.search(body)
        if m:
            p.append("V5: %s (the wall side) touches the rule field %r" % (n, m.group(1)))
        p += ["V5: " + x for x in wall_side_c_problems(n, params, body, fields)]
    return p


def prefix_problems(code):
    main, p = functions(code).get("main", ""), []
    starts = [m.start() for m in re.finditer(r"\b(?:p_resmgr_attach|resmgr_attach|ChannelCreate)\s*\(", main)]
    first = min(starts or [0])
    before = main[:first]
    checks = (
        (r"\bif\s*\(\s*prefix\s*==\s*NULL\s*\)\s*\{\s*prefix\s*=\s*SIM_DEV_PREFIX\s*;\s*\}\s*else\s+if\s*\(\s*!\s*"
         r"sim_prefix_ok\s*\(\s*prefix\s*\)\s*\)\s*\{\s*return\s+usage\s*\(", "the prefix is not SIM_DEV_PREFIX unless "
         "--prefix, refused by sim_prefix_ok"),
        (rx("if ( sim_contract_version ( &sc ) != 5u && strcmp ( prefix , SIM_DEV_PREFIX ) != 0 ) {") +
         r"[^}]*return\s+2\s*;", "a contract-4 run with another prefix is not refused with exit 2"))
    for pat, what in checks:
        if not re.search(pat, before):
            p.append("V6: %s before the first attach or channel" % what)
    for dev in ("motor", "lidar", "log", "ctl", "scan"):
        if len(re.findall(rx('snprintf ( %s_path , sizeof %s_path , "" , prefix ) ;' % (dev, dev)), before)) != 1:
            p.append("V6: %s_path is not built once from the prefix before the first attach" % dev)
    for a in re.findall(r"\b(?:p_)?resmgr_attach\s*\(([^;]*)\)\s*;", main):
        if re.search(r"\bSIM_\w*_PATH\b", a) or not re.search(r"\b(?:motor|lidar|log|ctl|scan)_path\b", a):
            p.append("V6: an attach does not use one of the five prefix paths: %r" % " ".join(a.split())[:60])
    if not re.search(r"\bS\.prefix\s*=\s*prefix\s*;", main[:main.find("sim_print_launch")]):
        p.append("V6: S.prefix is not set before sim_print_launch")
    return p


def read_problems(code):
    fns, p = functions(code), []
    main = fns.get("main", "")
    if len(re.findall(rx("read_head ( scen_path , SIM_SCENARIO_V5_MAX_BYTES + 1u , &len )"), main)) != 1 \
            or re.search(r"\bread_file\s*\(\s*scen_path\b", main):
        p.append("V7: the scenario is not read once with read_head(scen_path, SIM_SCENARIO_V5_MAX_BYTES + 1u, &len)")
    rh = fns.get("read_head", "")
    if len(re.findall(r"\bfread\s*\(", rh)) != 1 or not re.search(rx("n = fread ( buf , 1 , max , f ) ;"), rh) or \
            not re.search(r"\bbuf\s*=\s*malloc\s*\(\s*max\s*\+\s*1\s*\)", rh):
        p.append("V7: read_head does not read at most max bytes, once, into a buffer of max + 1")
    return p


def problems(raw, core, old):
    code = strip(raw)
    return (write_problems(code, old) + devctl_problems(code, old) + attach_problems(code) + handler_problems(code) +
            io_wrapper_problems(code, core) + prefix_problems(code) + read_problems(code))


# (tag, text in simd.c, its replacement): each one breaks the check its tag names
MUTANTS = (
    ("V1", "    if (sim_contract_version(&S.sc) == 5u) {   /* T-11",
     "    if (sim_contract_version(&S.sc) >= 5u) {   /* T-11"),
    ("V1", "        status = sim_cmd_apply5(&S, buf5, nbytes, now);\n",
     "        status = sim_cmd_apply5(&S, buf5, nbytes, now);\n        sim_stamp(&S, now, 0);\n"),
    ("V1", "    status = sim_cmd_precheck(&S, nbytes, now);\n    if (status != 0) {\n        return status;\n    }\n"
           "    if (resmgr_msgget(ctp, &cmd,",
     "    status = sim_cmd_precheck(&S, nbytes, now);\n    if (status > 0) {\n        return status;\n    }\n"
     "    if (resmgr_msgget(ctp, &cmd,"),
    ("V2", "        if (sim_contract_version(&S.sc) != 5u) {\n            return ENOTTY;   /* a contract-4 run",
     "        if (sim_contract_version(&S.sc) == 4u) {\n            return ENOTTY;   /* a contract-4 run"),
    ("V2", "    default:\n        return ENOTTY;\n    }\n    if (msg->i.nbytes < n) {",
     "    default:\n        return ENOSYS;\n    }\n    if (msg->i.nbytes < n) {"),
    ("V3", "    if (sim_scan_attached(&S.sc)) {", "    if (sim_scan_attached(&S.sc) || 1) {"),
    ("V3", "        scan_io_funcs.unblock = scan_unblock;\n", ""),
    ("V3", "        iofunc_attr_init(&scan_attr, S_IFCHR | 0444, NULL, NULL);",
     "        iofunc_attr_init(&scan_attr, S_IFCHR | 0666, NULL, NULL);"),
    ("V4", "        return EPERM;    /* read-only device, as the lidar */", "        return EACCES;"),
    ("V4", "            witness_open(ctp, SIM_DEV_SCAN, msg->connect.ioflag);",
     "            witness_open(ctp, SIM_DEV_LIDAR, msg->connect.ioflag);"),
    ("V4", "        return EAGAIN;   /* SIM_LIDAR_HELD_MAX scan reads are held already */\n    }\n"
           "    if (_IO_READ_GET_NBYTES(msg) < sizeof r) {\n        return EMSGSIZE;",
     "        return EAGAIN;   /* SIM_LIDAR_HELD_MAX scan reads are held already */\n    }\n"
     "    if (_IO_READ_GET_NBYTES(msg) < sizeof r) {\n        return EINVAL;"),
    ("V4", "    sim_scan_read(&S, &r);\n    _IO_SET_READ_NBYTES(ctp, sizeof r);",
     "    sim_lidar_read(&S, (void *)&r);\n    _IO_SET_READ_NBYTES(ctp, sizeof r);"),
    ("V4", "            MsgError(scanwait[i].rcvid, EBADF);", "            (void)i;"),
    ("V4", "            MsgError(scanwait[i].rcvid, EIO);", "            (void)i;"),
    ("V4", "    sim_scan_read(&S, &scan_r);   /* T-11", "    memset(&scan_r, 0, sizeof scan_r);   /* T-11"),
    ("V5", "            (void)MsgError(ctp->rcvid, EINTR);\n            scanwait[i].used = 0;\n",
     "            (void)MsgError(ctp->rcvid, EINTR);\n            scanwait[i].used = 0;\n            puts(\"x\");\n"),
    ("V5", "    return status != EOK ? status : EBADF;   /* the scan is read-only",
     "    printf(\"x\");\n    return status != EOK ? status : EBADF;   /* the scan is read-only"),
    ("V6", "    } else if (!sim_prefix_ok(prefix)) {", "    } else if (!sim_prefix_ok(prefix) && 0) {"),
    ("V6", "    if (sim_contract_version(&sc) != 5u && strcmp(prefix, SIM_DEV_PREFIX) != 0) {",
     "    if (sim_contract_version(&sc) == 6u && strcmp(prefix, SIM_DEV_PREFIX) != 0) {"),
    ("V6", "    lidar_id = resmgr_attach(dpp, &rattr, lidar_path,",
     "    lidar_id = resmgr_attach(dpp, &rattr, SIM_LIDAR_PATH,"),
    ("V6", "    S.prefix = prefix;       /* T-11", "    (void)prefix;       /* T-11"),
    ("V7", "    buf = read_head(scen_path, SIM_SCENARIO_V5_MAX_BYTES + 1u, &len);",
     "    buf = read_head(scen_path, SIM_SCENARIO_MAX_BYTES, &len);"),
    ("V7", "    n = fread(buf, 1, max, f);", "    n = fread(buf, 1, max - 1, f);"),
)


class TestT11SimdSource(unittest.TestCase):
    longMessage = False

    @classmethod
    def setUpClass(cls):
        cls.raw = read(SIMD)
        cls.core = read(os.path.join(INCLUDE, "sim_core.h"))
        cls.old = old_simd()

    def check(self, tag):
        got = [x for x in problems(self.raw, self.core, self.old) if x.startswith(tag + ":")]
        self.assertEqual(got, [], "%s: %r" % (tag, got))

    def test_v1_write_path(self):
        self.check("V1")

    def test_v2_devctl(self):
        self.check("V2")

    def test_v3_scan_attach(self):
        self.check("V3")

    def test_v4_scan_handlers(self):
        self.check("V4")

    def test_v5_no_io_and_wrappers(self):
        self.check("V5")

    def test_v6_prefix(self):
        self.check("V6")

    def test_v7_scenario_read(self):
        self.check("V7")

    def test_m1_each_check_fails_on_its_mutant(self):
        tags = set()
        for i, (tag, old, new) in enumerate(MUTANTS):
            with self.subTest(mutant=i):
                self.assertEqual(self.raw.count(old), 1, "M1: mutant %d's text is not in simd.c once: %r"
                                 % (i, old[:50]))
                got = [x for x in problems(self.raw.replace(old, new), self.core, self.old) if x.startswith(tag + ":")]
                self.assertNotEqual(got, [], "M1: mutant %d (%s) is not caught" % (i, tag))
                tags.add(tag)
        self.assertEqual(sorted(tags), ["V1", "V2", "V3", "V4", "V5", "V6", "V7"], "M1: tags with a mutant %r" % tags)

    def test_m2_the_wrapper_rules_fail_on_a_planted_core(self):
        for i, (old, new) in enumerate((
                ("    int r = sim_rule_cmd_apply5(s, buf, nbytes);\n",
                 "    int r = sim_rule_cmd_apply5(s, buf, nbytes);\n\n    s->st.accepted++;\n"),
                ("    int r = sim_rule_cmd_precheck5(s, nbytes);\n",
                 "    int r = sim_rule_cmd_precheck5(s, nbytes);\n\n    sim_rule_lease(s);\n"))):
            with self.subTest(mutant=i):
                self.assertEqual(self.core.count(old), 1, "M2: mutant %d's text is not in sim_core.h once" % i)
                got = io_wrapper_problems(strip(self.raw), self.core.replace(old, new))
                self.assertNotEqual(got, [], "M2: wrapper mutant %d is not caught" % i)
