"""Source guards for simd (T-02): rulings R31a-R31d checked mechanically on the code that runs on the target.

- R31c: the channel is created with _NTO_CHF_FIXED_PRIORITY (plus _NTO_CHF_UNBLOCK and _NTO_CHF_DISCONNECT, which the
  resource-manager layer needs) and is not private; dispatch_create() (default channel flags) is not used; simd runs
  at SCHED_FIFO 40 and its tick pulse carries priority 40.
- R31d: no floating point in simd or the headers it uses.
- R31a: the portable core never reads a clock (wall time only comes in as an argument, so no rule can use it).
- R31a, structurally (Codex finding B-T02-03, ruling R39): the rules (sim_rule_* and every core function they call)
  take no wall time and contain no wall token (now, wall*, gap*, *_ns, *_NS, clock*, time*), so they can't read the
  wall time even through a struct field; the wall side (sim_note_wall, sim_stamp) and the public wrappers touch no
  plant or motor-rule field, and each wrapper calls only its rule and the stamp (sim_tick: sim_note_wall,
  sim_rule_tick, sim_stamp).
- R31a, at the C level (Codex round 2, R2-01, ruling R42): the wall side and the wrappers can't write a rule field
  through a pointer either: no offsetof, no cast to a pointer type, no (char *), no unary & or *, and no pointer
  arithmetic (a pointer parameter only as p-> or a whole call argument, no local pointer, subscripts only on a member,
  no + or - next to a pointer or array member). This reads the text: a disguise it doesn't see (a macro alias of a
  field, an out-of-bounds subscript of an array member) is caught only by tests/host/test_sim_replay.py's wall-gap
  sweep, and only at the gaps it tests.
- R31b: no handler does stdio or other I/O (the trace is printed after the last tick).
- R33b: the tick timer is one-shot and absolute (every timer_settime() call has TIMER_ABSTIME and the interval is never
  set), re-armed from the tick handler.
- T-03a (R47, R50): the log and control handlers do no I/O either; the tick handler calls only now_ns, sim_tick,
  arm_next and then step 10's fire_fault and reply_due_logs (docs/scenario-format.md); log_write defers its reply
  (_RESMGR_NOREPLY) and never replies itself (MsgReply only in reply_due_logs); fire_fault signals the process group
  (kill with a negative pid) and records it; the run's end answers every still-waiting write (MsgError EIO).
- T-04d (R166, the stated reason the tick handler's call list changed): the kernel-trace markers. The tick handler now
  calls now_ns, sim_tick, sim_marks_cycle, sim_marks_faults, arm_next, fire_fault and reply_due_logs, in that order;
  main marks tick 0 (sim_marks_cycle, sim_marks_faults) after sim_start and before the first arm_next; fire_fault marks
  its fault after recording it; mark() makes the one TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, ...) call and nothing
  else, and does no I/O; sim_marks.h's two functions take the plant as a const pointer and assign nothing through it.
- T-07 (card scope 1; spec D8.3 (a), D8.7 (a); R326 item 3; R329; the stated reason the tick handler's call list
  changed again): the new section form. The tick handler now ends with sim_cycle_done, after step 10, handed now_ns()
  (its calls in text order: now_ns, sim_tick, sim_marks_cycle, sim_marks_faults, arm_next, fire_fault, reply_due_logs,
  sim_cycle_done, now_ns); main turns the form on (sim_new_form) before it prints the head, prints LAUNCH (sim_print_launch)
  right after the head, records tick 0's CYCLE (sim_cycle_done) after the first arm_next and before the dispatch loop,
  and counts every message and pulse (dispatched++) right before dispatch_handler. sim_cycle_done is wall side, so
  the wall-side checks above apply to it (stricter).
- T-07 M2 (card scope 4; spec D6.9 (a); plan Q-P8; the stated reason the call list and MsgReply's place changed): F6
  variant b. lidar_read holds a read (_RESMGR_NOREPLY) only when the core says so (sim_f6_hold); the tick handler's
  step 10 calls release_held_reads after fire_fault and before reply_due_logs, and release_held_reads replies only when
  the core says the fault ends now (sim_f6_release_now); MsgReply is in reply_due_logs and release_held_reads only;
  lidar_unblock answers EINTR, lidar_close_dup EBADF, both attached to the lidar; the run's end answers every still-held
  read EIO. The new handlers do no I/O (HANDLERS).
- T-07b M1 (R328 item 3; R346 Q-D2 and Q-D8, the stated reason the call list changed): F8. The tick handler's
  step 10 calls fire_f8 right after fire_fault (F8 after the armed F2/F3's place, both after the scenario's faults);
  fire_f8 does no I/O (HANDLERS), signals the process group and records it, and marks its fault after recording it,
  as fire_fault (deferral_problems and marks_problems now check both: stricter). fire_fault's own lines are
  mutant m17's context and stay byte for byte; tests/host/test_t07b_f8.py checks the F8 arm and delivery.
These read the source text; the target tests (sim_test) check the behaviour. Each guard is also shown failing on a
mutated copy of the real source (T-01 M5 lesson: show every checked condition failing once).
"""

import os
import re
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SIMD = os.path.join(REPO, "target", "sim", "simd.c")
CORE = [os.path.join(REPO, "target", "include", n) for n in ("sim_core.h", "sim_scenario.h", "sim_sha256.h",
                                                              "sim_motor.h", "sim_lidar.h")]
HANDLERS = ("log_open", "log_write", "log_read", "log_devctl", "log_unblock", "log_close_dup", "reply_due_logs",
            "ctl_open", "ctl_write", "ctl_read", "ctl_devctl", "fire_fault", "fire_f8",   # T-07b M1: fire_f8
            "motor_open", "motor_write", "motor_read", "motor_devctl", "motor_close_ocb", "lidar_open", "lidar_read",
            "lidar_write", "lidar_devctl", "on_tick", "arm_next", "running_prio", "now_ns", "mark",
            "lidar_unblock", "lidar_close_dup", "release_held_reads")   # T-07 M2
C_KEYWORDS = {"if", "while", "for", "switch", "return", "sizeof"}
IO_CALL = re.compile(r"\b(f?printf|puts|fputs|fwrite|write|fflush|fopen|open|read|sim_print_\w+|MsgSend\w*|sleep|"
                     r"usleep|nanosleep|delay)\s*\(")


def strip(text):
    """The text without comments and string literals (so prose can't satisfy or break a check)."""
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    text = re.sub(r"//[^\n]*", " ", text)
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', text)


def functions(code):
    """{name: body} for top-level function definitions (the body runs to the first '}' in column 0)."""
    out = {}
    for m in re.finditer(r"(?m)^(?:static\s+)?(?:inline\s+)?[\w\s\*]+?\b(\w+)\s*\([^;{]*\)\s*\{", code):
        end = code.find("\n}", m.end())
        out[m.group(1)] = code[m.end():end]
    return out


def definitions(code):
    """{name: (parameter list, body)} for top-level function definitions (as functions(), with the parameters)."""
    out = {}
    for m in re.finditer(r"(?m)^(?=\S)(?:static\s+)?(?:inline\s+)?[\w\s\*]+?\b(\w+)\s*\(([^;{]*)\)\s*\{", code):
        if m.group(1) in C_KEYWORDS:
            continue
        end = code.find("\n}", m.end())
        out[m.group(1)] = (m.group(2), code[m.end():end])
    return out


WALL_TOKEN = re.compile(r"\bnow\b|\bwall\w*|\bgap\w*|\w*_ns\b|\w*_NS\b|\bclock\w*|\btime\w*")
RULE_FIELD = re.compile(r"\b(x_um|v_um_s|person_um|contact|contact_tick|commanded_velocity_mm_s|last_accepted_seq|"
                        r"last_accept_tick|last_state_change_tick|last_reject_reason|writer_connected|state|accepted|"
                        r"rejected|expired|disconnected|rp_next|replay_failed)\b")
WALL_SIDE = ("sim_note_wall", "sim_stamp", "sim_cycle_done")   # T-07: the CYCLE record is wall side
WRAPPERS = {"sim_start": {"sim_rule_start", "sim_stamp"}, "sim_tick": {"sim_note_wall", "sim_rule_tick", "sim_stamp"},
            "sim_writer_opened": {"sim_rule_writer_opened", "sim_stamp"},
            "sim_writer_closed": {"sim_rule_writer_closed", "sim_stamp"},
            "sim_cmd_precheck": {"sim_rule_cmd_precheck", "sim_stamp"},
            "sim_cmd_apply": {"sim_rule_cmd_apply", "sim_stamp"}}


CAST_TO_POINTER = re.compile(r"\(\s*(?:(?:const|volatile|struct|union|enum|unsigned|signed)\s+)*\w+(?:\s+\w+)*\s*\*"
                             r"[\s*]*(?:const\s*)?\)")
CHAR_CAST = re.compile(r"\(\s*(?:(?:const|volatile|unsigned|signed)\s+)*char\s*\*")
LOCAL_POINTER = re.compile(r"(?:^|[;{}])\s*(?:(?:const|volatile|register|static)\s+)*(?:(?:struct|union|enum)\s+)?\w+"
                           r"\s*\*+\s*(?:const\s+)?\w+\s*[=;,\[]", re.M)
NOT_OPERANDS = ("return", "sizeof", "case")


def pointer_fields(texts):
    """The pointer and array fields of every struct defined in the given header texts (R42)."""
    out = set()
    for text in texts:
        for body in re.findall(r"\bstruct\s+\w+\s*\{(.*?)\};", strip(text), flags=re.S):
            for decl in body.split(";"):
                d = " ".join(decl.split())
                m = re.search(r"(\w+)\s*(\[[^\]]*\])?$", d)
                if m and ("*" in d or m.group(2)):
                    out.add(m.group(1))
    return out


def unary_uses(code, op):
    """The places where op ('&' or '*') is a unary operator: not part of &&, &= or *=, and not after an operand (a
    name, a number, ')' or ']'; return, sizeof and case are not operands)."""
    out = []
    for m in re.finditer(re.escape(op), code):
        i = m.start()
        if code[i + 1:i + 2] == "=" or (op == "&" and (code[i + 1:i + 2] == "&" or code[i - 1:i] == "&")):
            continue
        before = code[:i].rstrip()
        word = re.search(r"(\w+)$", before)
        if before and re.search(r"[\w)\]]$", before) and not (word and word.group(1) in NOT_OPERANDS):
            continue
        out.append(code[max(0, i - 20):i + 20].replace("\n", " ").strip())
    return out


def wall_side_c_problems(name, params, body, fields):
    """R42 (Codex round 2, R2-01): the wall side reaches memory only as s->field, s->array[i] or a whole argument."""
    p = []
    if re.search(r"\boffsetof\b", body):
        p.append("%s (the wall side) uses offsetof" % name)
    for m in CAST_TO_POINTER.finditer(body):
        p.append("%s (the wall side) casts to a pointer type: %r" % (name, " ".join(m.group(0).split())))
    if CHAR_CAST.search(body):
        p.append("%s (the wall side) has a (char *) cast" % name)
    for where in unary_uses(body, "&"):
        p.append("%s (the wall side) takes an address with unary &: %r" % (name, where))
    for where in unary_uses(body, "*"):
        p.append("%s (the wall side) dereferences with unary *: %r" % (name, where))
    for ptr in re.findall(r"\*\s*(\w+)\s*(?:,|$)", params):
        for m in re.finditer(r"\b%s\b" % re.escape(ptr), body):
            before, after = body[:m.start()].rstrip(), body[m.end():].lstrip()
            if after.startswith("->") or (before.endswith(("(", ",")) and after.startswith((",", ")"))):
                continue
            p.append("%s (the wall side) uses its pointer parameter %r other than as %s-> or a whole call argument: %r"
                     % (name, ptr, ptr, body[max(0, m.start() - 20):m.end() + 20].replace("\n", " ").strip()))
    for m in LOCAL_POINTER.finditer(body):
        decl = " ".join(m.group(0).strip("{};").split())
        p.append("%s (the wall side) declares a pointer variable: %r" % (name, decl))
    for m in re.finditer(r"\[", body):
        before = body[:m.start()].rstrip()
        if not (re.search(r"(?:->|\.)\s*\w+$", before) or before.endswith("]")):
            p.append("%s (the wall side) subscripts something that is not a member: %r" % (
                name, before[-20:].replace("\n", " ").strip() + "["))
    if fields:
        alt = "|".join(sorted(fields))
        member = r"(?:->|\.)\s*(?:%s)\b(?!\s*(?:\[|\.|->|\())" % alt
        chain = r"(?:\+|-)\s*\(?\s*\w+(?:\s*(?:->|\.)\s*\w+)*?\s*"
        for m in re.finditer(member + r"\s*(?:\+|-(?!>))|" + chain + member, body):
            p.append("%s (the wall side) does pointer arithmetic on a pointer or array member: %r" % (
                name, " ".join(m.group(0).split())))
    return p


def wall_free_problems(raw, others=None):
    """B-T02-03: the rules can't see wall time; the wall side and the wrappers don't touch the rules' state (R42: not
    through a pointer either). others: the texts of the other core headers (default: this checkout's)."""
    if others is None:
        others = []
        for path in CORE[1:]:
            with open(path, encoding="utf-8") as f:
                others.append(f.read())
    fields = pointer_fields([raw] + list(others))
    fns, p = definitions(strip(raw)), []
    rules = sorted(n for n in fns if n.startswith("sim_rule_"))
    if "sim_rule_tick" not in rules:
        p.append("no sim_rule_tick")
    seen, todo = set(), list(rules)
    while todo:   # the rules and every core function they call
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        todo += [c for c in re.findall(r"\b(\w+)\s*\(", fns[n][1]) if c in fns]
    for n in sorted(seen):
        if n in WALL_SIDE or n in WRAPPERS:
            p.append("a rule calls the wall side (%s)" % n)
            continue
        for where, text in (("parameters", fns[n][0]), ("body", fns[n][1])):
            m = WALL_TOKEN.search(text)
            if m:
                p.append("%s (a rule, or a function a rule calls) has wall time in its %s: %r" % (n, where, m.group(0)))
    for n in WALL_SIDE + tuple(sorted(WRAPPERS)):
        if n not in fns:
            p.append("no %s" % n)
            continue
        m = RULE_FIELD.search(fns[n][1])
        if m:
            p.append("%s (the wall side) touches the rule field %r" % (n, m.group(1)))
        p += wall_side_c_problems(n, fns[n][0], fns[n][1], fields)
        if n in WRAPPERS:
            calls = {c for c in re.findall(r"\b(\w+)\s*\(", fns[n][1]) if c not in C_KEYWORDS}
            if calls != WRAPPERS[n]:
                p.append("%s calls %s, not just %s" % (n, sorted(calls), sorted(WRAPPERS[n])))
    return p


def channel_problems(raw):
    code, p = strip(raw), []
    m = re.search(r"#define\s+SIMD_CHANNEL_FLAGS\s+\(([^)]*)\)", code)
    flags = {f.strip() for f in m.group(1).split("|")} if m else set()
    if flags != {"_NTO_CHF_FIXED_PRIORITY", "_NTO_CHF_UNBLOCK", "_NTO_CHF_DISCONNECT"}:
        p.append("SIMD_CHANNEL_FLAGS is %s" % sorted(flags))
    if re.findall(r"\bChannelCreate\s*\(([^)]*)\)", code) != ["SIMD_CHANNEL_FLAGS"]:
        p.append("ChannelCreate is not called exactly once with SIMD_CHANNEL_FLAGS")
    if re.findall(r"\bdispatch_create_channel\s*\(\s*(\w+)", code) != ["chid"]:
        p.append("dispatch_create_channel(chid, ...) is not used exactly once")
    if re.search(r"\bdispatch_create\s*\(", code):
        p.append("dispatch_create() (default channel flags) is used")
    if "_NTO_CHF_PRIVATE" in code:
        p.append("the channel is private")
    if not re.search(r"#define\s+SIMD_PRIO\s+40\b", code):
        p.append("SIMD_PRIO is not 40")
    if not re.search(r"pthread_setschedparam\(pthread_self\(\),\s*SCHED_FIFO,\s*&sp\)", code) or \
            not re.search(r"\.sched_priority\s*=\s*SIMD_PRIO", code):
        p.append("the thread is not set to SCHED_FIFO SIMD_PRIO")
    if not re.search(r"SIGEV_PULSE_INIT\(&ev,\s*coid,\s*SIMD_PRIO,", code):
        p.append("the tick pulse does not carry SIMD_PRIO")
    return p


def float_problems(raw):
    code, p = strip(raw), []
    if re.search(r"\b(float|double)\b", code):
        p.append("a floating-point type")
    if re.search(r"(?<![\w.])\d+\.\d*(?:[eE][-+]?\d+)?[fFlL]?\b", code) or re.search(r"(?<![\w.])\d+[eE][-+]?\d+\b",
                                                                                     code):
        p.append("a floating-point literal")
    if any(re.search(r"%[-+ #0-9.*]*[fFeEgGaA]", s) for s in re.findall(r'"(?:\\.|[^"\\])*"', raw)):
        p.append("a floating-point printf format")
    return p


def core_clock_problems(raw):
    return ["a clock read"] if re.search(r"\b(clock_gettime|ClockTime|time|gettimeofday|clock)\s*\(", strip(raw)) \
        else []


def simd_clock_problems(raw):
    readers = sorted(n for n, b in functions(strip(raw)).items() if re.search(r"\bclock_gettime\s*\(", b))
    return [] if readers == ["now_ns"] else ["clock_gettime in %s" % readers]


def handler_problems(raw):
    fns, p = functions(strip(raw)), []
    p += ["no handler %s" % h for h in HANDLERS if h not in fns]
    p += ["I/O in %s" % h for h in HANDLERS if h in fns and IO_CALL.search(fns[h])]
    calls = [c for c in re.findall(r"\b(\w+)\s*\(", fns.get("on_tick", "")) if c not in C_KEYWORDS]
    if calls != ["now_ns", "sim_tick", "sim_marks_cycle", "sim_marks_faults", "arm_next", "fire_fault", "fire_f8",
                 "release_held_reads", "reply_due_logs", "sim_cycle_done", "now_ns"]:   # T-07b M1: fire_f8
        p.append("on_tick calls %s, not just now_ns, sim_tick, sim_marks_cycle, sim_marks_faults, arm_next, "
                 "fire_fault, fire_f8, release_held_reads, reply_due_logs and sim_cycle_done(.., now_ns(), ..)"
                 % calls)
    return p


def new_form_problems(raw):
    """T-07 (the module docstring's T-07 item): main prints every run in the new section form."""
    fns, p = functions(strip(raw)), []
    main = [c for c in re.findall(r"\b(\w+)\s*\(", fns.get("main", "")) if c not in C_KEYWORDS]

    def at(name):
        return main.index(name) if name in main else -1
    if not 0 <= at("sim_new_form") < at("sim_print_head"):
        p.append("main does not turn the new form on before it prints the head")
    if not re.search(r"\bsim_print_head\s*\([^;]*\);\s*sim_print_launch\s*\(\s*stdout\s*,\s*&S\s*\);",
                     fns.get("main", "")):
        p.append("main does not print LAUNCH right after the head")
    arm, cyc, blk = at("arm_next"), at("sim_cycle_done"), at("dispatch_block")
    if not 0 <= arm < cyc < blk:
        p.append("main does not record tick 0's CYCLE after the first arm_next and before the dispatch loop")
    if not re.search(r"\bdispatched\+\+;\s*dispatch_handler\s*\(", fns.get("main", "")):
        p.append("main does not count each message right before dispatch_handler")
    if not re.search(r"\bsim_cycle_done\s*\(\s*&S\s*,\s*deadline\s*,\s*now_ns\s*\(\s*\)\s*,\s*msgs\s*\)",
                     fns.get("on_tick", "")):
        p.append("on_tick does not hand the core its deadline, the time after step 10 and its message count")
    return p


MARKS = os.path.join(REPO, "target", "include", "sim_marks.h")


def marks_problems(raw, marks_raw):
    """T-04d R166: simd's markers (the module docstring's T-04d item)."""
    fns, p = functions(strip(raw)), []
    calls = [c for c in re.findall(r"\b(\w+)\s*\(", fns.get("mark", "")) if c not in C_KEYWORDS]
    if calls != ["TraceEvent"] or "_NTO_TRACE_INSERTSUSEREVENT" not in fns.get("mark", ""):
        p.append("mark() calls %s, not just TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, ...)" % calls)
    for fn in ("fire_fault", "fire_f8"):   # T-07b M1: fire_f8 too (stricter)
        ff = [c for c in re.findall(r"\b(\w+)\s*\(", fns.get(fn, "")) if c not in C_KEYWORDS]
        if "sim_marks_faults" not in ff or "sim_rule_fault" not in ff or ff.index("sim_marks_faults") < ff.index(
                "sim_rule_fault"):
            p.append("%s does not mark its fault after recording it" % fn)
    main = [c for c in re.findall(r"\b(\w+)\s*\(", fns.get("main", "")) if c not in C_KEYWORDS]
    try:
        i = main.index("sim_start")
        ok = main[i + 1:i + 3] == ["sim_marks_cycle", "sim_marks_faults"] and "arm_next" in main[i + 3:] and \
            "arm_next" not in main[:i + 3]
    except ValueError:
        ok = False
    if not ok:
        p.append("main does not mark tick 0 right after sim_start and before the first arm_next")
    m = strip(marks_raw)
    for fn in ("sim_marks_cycle", "sim_marks_faults"):
        if not re.search(r"\b%s\s*\(\s*const struct sim \*s\b" % fn, m):
            p.append("%s does not take the plant as a const pointer" % fn)
    if re.search(r"\bs->[\w.\[\]>-]*\s*(=(?!=)|\+\+|--|[-+*/|&^]=)", m) or re.search(r"\(\s*struct sim\s*\*\s*\)", m):
        p.append("sim_marks.h assigns through the plant pointer or casts it")
    return p


def deferral_problems(raw):
    """T-03a: the log device defers, replies only from the tick handler's step, and the fault goes to a group."""
    code, p = strip(raw), []
    fns = functions(code)
    if "_RESMGR_NOREPLY" not in fns.get("log_write", ""):
        p.append("log_write does not defer its reply (_RESMGR_NOREPLY)")
    repliers = sorted(n for n, b in fns.items() if re.search(r"\bMsgReply\s*\(", b))
    if repliers != ["release_held_reads", "reply_due_logs"]:   # T-07 M2: F6 variant b's release
        p.append("MsgReply in %s, not only in reply_due_logs and release_held_reads" % repliers)
    for fn in ("fire_fault", "fire_f8"):   # T-07b M1: fire_f8 too (stricter)
        if not re.search(r"\bkill\s*\(\s*-", fns.get(fn, "")) or "sim_rule_fault" not in fns.get(fn, ""):
            p.append("%s does not signal the process group and record it" % fn)
    if not re.search(r"MsgError\s*\(\s*logwait\[i\]\.rcvid\s*,\s*EIO\s*\)", fns.get("main", "")):
        p.append("the end of the run does not answer the still-waiting writes")
    if "sim_rule_log_resolve" not in fns.get("log_unblock", "") or "EINTR" not in fns.get("log_unblock", ""):
        p.append("log_unblock does not answer EINTR and record it")
    if "sim_rule_log_resolve" not in fns.get("log_close_dup", "") or "EBADF" not in fns.get("log_close_dup", ""):
        p.append("log_close_dup does not answer EBADF and record it")
    return p


def f6_hold_problems(raw):
    """T-07 M2: F6 variant b's held reads (the module docstring's T-07 M2 item)."""
    code, p = strip(raw), []
    fns = functions(code)
    lr = fns.get("lidar_read", "")
    if "_RESMGR_NOREPLY" not in lr or not re.search(r"\bif\s*\(\s*_IO_READ_GET_NBYTES\s*\(\s*msg\s*\)\s*>=\s*sizeof r\s*"
                                                    r"&&\s*sim_f6_hold\s*\(\s*&S\s*\)\s*\)", lr):
        p.append("lidar_read does not hold a read (_RESMGR_NOREPLY) only when sim_f6_hold says so")
    rh = fns.get("release_held_reads", "")
    if not re.search(r"if\s*\(\s*!\s*sim_f6_release_now\s*\(\s*&S\s*\)\s*\)\s*\{\s*return;", rh):
        p.append("release_held_reads does not return unless sim_f6_release_now says the fault ends now")
    if "EINTR" not in fns.get("lidar_unblock", "") or "MsgError" not in fns.get("lidar_unblock", ""):
        p.append("lidar_unblock does not answer EINTR")
    if "EBADF" not in fns.get("lidar_close_dup", "") or "MsgError" not in fns.get("lidar_close_dup", ""):
        p.append("lidar_close_dup does not answer EBADF")
    if not re.search(r"MsgError\s*\(\s*lidarwait\[i\]\.rcvid\s*,\s*EIO\s*\)", fns.get("main", "")):
        p.append("the end of the run does not answer the still-held reads EIO")
    if not re.search(r"lidar_io_funcs\.unblock\s*=\s*lidar_unblock;", code) or \
            not re.search(r"lidar_io_funcs\.close_dup\s*=\s*lidar_close_dup;", code):
        p.append("lidar_unblock or lidar_close_dup is not attached to the lidar")
    return p


def timer_problems(raw):
    code, p = strip(raw), []
    calls = re.findall(r"\btimer_settime\s*\(([^)]*)\)", code)
    if not calls or any(not re.match(r"\s*\w+\s*,\s*TIMER_ABSTIME\s*,", c) for c in calls):
        p.append("a timer_settime() call without TIMER_ABSTIME")
    if re.search(r"\bit_interval\b", code):
        p.append("it_interval is set (a periodic timer)")
    if not re.search(r"\btimer_create\s*\(\s*CLOCK_MONOTONIC\b", code):
        p.append("the timer is not on CLOCK_MONOTONIC")
    if "arm_next" not in functions(code).get("on_tick", ""):
        p.append("the tick handler does not re-arm the timer")
    return p


class TestRealSource(unittest.TestCase):
    def test_simd(self):
        raw = open(SIMD, encoding="utf-8").read()
        self.assertEqual(channel_problems(raw) + float_problems(raw) + simd_clock_problems(raw) +
                         handler_problems(raw) + timer_problems(raw) + deferral_problems(raw), [])

    def test_simd_new_form(self):
        with open(SIMD, encoding="utf-8") as f:
            self.assertEqual(new_form_problems(f.read()), [], "T-07 new form")

    def test_simd_f6_hold(self):
        with open(SIMD, encoding="utf-8") as f:
            self.assertEqual(f6_hold_problems(f.read()), [], "T-07 F6 hold")

    def test_simd_markers(self):
        with open(MARKS, encoding="utf-8") as f:
            marks = f.read()
        with open(SIMD, encoding="utf-8") as f:
            raw = f.read()
        self.assertEqual(marks_problems(raw, marks), [], "R166")
        # R31d and R31a for the header simd now uses (stricter, T-04d): no floating point, no clock read
        self.assertEqual(float_problems(marks) + core_clock_problems(marks), [], "R166")

    def test_core_headers(self):
        for path in CORE:
            raw = open(path, encoding="utf-8").read()
            with self.subTest(file=os.path.relpath(path, REPO)):
                self.assertEqual(float_problems(raw) + core_clock_problems(raw), [])

    def test_core_rules_are_wall_free(self):
        with open(CORE[0], encoding="utf-8") as f:
            self.assertEqual(wall_free_problems(f.read()), [])


class TestGuardsFailOnMutatedSource(unittest.TestCase):
    """Each condition above, failing once on a copy of the real source with one change."""

    def setUp(self):
        self.simd = open(SIMD, encoding="utf-8").read()
        self.core = open(CORE[0], encoding="utf-8").read()

    def mutated(self, old, new, text=None):
        text = self.simd if text is None else text
        self.assertIn(old, text)
        return text.replace(old, new, 1)

    def test_marker_mutations(self):
        """T-04d R166: each marker condition failing once."""
        with open(MARKS, encoding="utf-8") as f:
            marks = f.read()
        tick_marks = ("    sim_marks_cycle(&S, mark);                       /* T-04d R166: the cycle mark, then the "
                      "step's fault marks */\n    (void)sim_marks_faults(&S, &marked_rec, mark);\n")
        cases = [  # (old, new, needle, in simd.c (True) or in sim_marks.h)
            (tick_marks + "    if (!over && arm_next(now) != 0) {\n        arm_failed = 1;\n    }\n",
             "    if (!over && arm_next(now) != 0) {\n        arm_failed = 1;\n    }\n" + tick_marks, "on_tick calls", True),
            ("    (void)TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, (int)event, (int)data0, (int)data1);",
             "    (void)TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, (int)event, (int)data0, (int)data1);\n    "
             "printf(\"m\");", "I/O in mark", True),
            ("    (void)TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, (int)event, (int)data0, (int)data1);",
             "    (void)TraceEvent(_NTO_TRACE_INSERTUSRSTREVENT, (int)event, \"m\");", "mark() calls", True),
            ("    (void)sim_marks_faults(&S, &marked_rec, mark);   /* T-04d R166: its fault mark",
             "    /* removed */ (void)0;   /* T-04d R166: its fault mark", "fire_fault does not mark", True),
            ("    sim_start(&S, wall0);\n    sim_marks_cycle(&S, mark);", "    sim_start(&S, wall0);\n    (void)0;",
             "main does not mark tick 0", True),
            ("static inline void sim_marks_cycle(const struct sim *s,", "static inline void sim_marks_cycle(struct sim *s,",
             "sim_marks_cycle does not take the plant as a const pointer", False),
            ("            emit(SIM_MARK_FAULT, (uint32_t)e->tick, e->fault);",
             "            emit(SIM_MARK_FAULT, (uint32_t)e->tick, e->fault);\n            ((struct sim *)s)->tick++;",
             "sim_marks.h assigns through the plant pointer or casts it", False)]
        fl = self.mutated("    uint32_t n = 0;", "    double n = 0;", marks)
        self.assertIn("a floating-point type", float_problems(fl), "R166")
        ck = self.mutated("    uint32_t n = 0;", "    uint32_t n = (uint32_t)clock();", marks)
        self.assertEqual(core_clock_problems(ck), ["a clock read"], "R166")
        for old, new, needle, in_simd in cases:
            with self.subTest(change=new[:50]):
                simd = self.mutated(old, new) if in_simd else self.simd
                mk = marks if in_simd else self.mutated(old, new, marks)
                got = marks_problems(simd, mk) + handler_problems(simd)
                self.assertTrue(any(needle in x for x in got), "R166: %s not among %r" % (needle, got))

    def test_channel_mutations(self):
        cases = [("(_NTO_CHF_FIXED_PRIORITY | _NTO_CHF_UNBLOCK | _NTO_CHF_DISCONNECT)",
                  "(_NTO_CHF_UNBLOCK | _NTO_CHF_DISCONNECT)", "SIMD_CHANNEL_FLAGS"),
                 ("ChannelCreate(SIMD_CHANNEL_FLAGS)", "ChannelCreate(0)", "ChannelCreate"),
                 ("dpp = dispatch_create_channel(chid, 0);", "dpp = dispatch_create();", "dispatch_create"),
                 ("#define SIMD_PRIO 40", "#define SIMD_PRIO 10", "SIMD_PRIO is not 40"),
                 ("SIGEV_PULSE_INIT(&ev, coid, SIMD_PRIO,", "SIGEV_PULSE_INIT(&ev, coid, 10,", "tick pulse"),
                 ("SCHED_FIFO, &sp)", "SCHED_RR, &sp)", "SCHED_FIFO")]
        for old, new, needle in cases:
            with self.subTest(change=new):
                self.assertTrue(any(needle in x for x in channel_problems(self.mutated(old, new))))
        priv = self.mutated("_NTO_CHF_DISCONNECT)", "_NTO_CHF_DISCONNECT | _NTO_CHF_PRIVATE)")
        self.assertIn("the channel is private", channel_problems(priv))

    def test_float_mutations(self):
        for old, new in (("uint64_t now;", "double now;"), ("return 2;\n}", "return 2.0;\n}"),
                         ("return 1;\n}", "return 1e0;\n}"), ('"simd: %s\\n"', '"simd: %f\\n"')):
            with self.subTest(change=new):
                self.assertTrue(float_problems(self.mutated(old, new)))

    def test_clock_mutations(self):
        core = self.mutated("s->tick++;", "s->tick++; (void)time(0);", self.core)
        self.assertEqual(core_clock_problems(core), ["a clock read"])
        simd = self.mutated("    uint64_t now = now_ns();\n\n    (void)ctp;",
                            "    uint64_t now = now_ns();\n    struct timespec t;\n\n    clock_gettime(CLOCK_MONOTONIC, &t);"
                            "\n    (void)ctp;")
        self.assertTrue(simd_clock_problems(simd))

    def test_io_mutations(self):
        simd = self.mutated("    sim_writer_closed(&S, now_ns());", "    sim_writer_closed(&S, now_ns());\n"
                            "        printf(\"closed\\n\");")
        self.assertIn("I/O in motor_close_ocb", handler_problems(simd))
        simd = self.mutated("    reply_due_logs();\n    sim_cycle_done(", "    reply_due_logs();\n    fflush(stdout);"   # T-03a: on_tick ends after step 10 (T-07: anchor moved)
                            "\n    sim_cycle_done(")
        self.assertTrue(any(x.startswith("on_tick calls") for x in handler_problems(simd)))
        self.assertIn("I/O in on_tick", handler_problems(simd))
        simd = self.mutated("    return timer_settime(tick_timer, TIMER_ABSTIME, &its, NULL);",
                            "    printf(\"armed\\n\");\n    return timer_settime(tick_timer, TIMER_ABSTIME, &its, NULL);")
        self.assertIn("I/O in arm_next", handler_problems(simd))

    def test_deferral_mutations(self):
        cases = [("    return _RESMGR_NOREPLY;   /* deferred", "    return EOK;   /* deferred",
                  "log_write does not defer"),
                 ("    logwait[slot].nbytes = (uint32_t)nbytes;\n",
                  "    logwait[slot].nbytes = (uint32_t)nbytes;\n    MsgReply(ctp->rcvid, 1, NULL, 0);\n",
                  "MsgReply in ['log_write', 'release_held_reads', 'reply_due_logs']"),   # T-07 M2: the list grew
                 ("r = kill(-(pid_t)fault_arm.pgid, sig);", "r = kill((pid_t)fault_arm.pgid, sig);",
                  "fire_fault does not signal the process group"),
                 ("            MsgError(logwait[i].rcvid, EIO);", "            (void)i;", "does not answer the still-waiting"),
                 ("            MsgError(ctp->rcvid, EINTR);", "            MsgError(ctp->rcvid, EOK);", "log_unblock does not"),
                 ("            sim_rule_log_resolve(&S, i, SIM_LOG_CLOSED);", "            (void)i;",
                  "log_close_dup does not"),
                 ("    fire_fault();       /* step 10", "    /* fire_fault() removed: step 10", "on_tick calls")]
        for old, new, needle in cases:
            with self.subTest(change=new[:40]):
                m = self.mutated(old, new)
                self.assertTrue(any(needle in x for x in deferral_problems(m) + handler_problems(m)),
                                deferral_problems(m) + handler_problems(m))
        m = self.mutated("    reply_due_logs();\n    sim_cycle_done(",   # T-07: anchor moved
                         "    reply_due_logs();\n    printf(\"x\");\n    sim_cycle_done(")
        self.assertIn("I/O in on_tick", handler_problems(m))
        m = self.mutated("    sim_rule_fault(&S, fault_arm.fault", "    printf(\"f\");\n    sim_rule_fault(&S, fault_arm.fault")
        self.assertIn("I/O in fire_fault", handler_problems(m))

    def test_new_form_mutations(self):
        """T-07: each new-form condition failing once."""
        cases = [("    sim_new_form(&S, cyc);", "    (void)cyc;", "turn the new form on"),
                 ("    sim_print_launch(stdout, &S);\n", "", "print LAUNCH right after the head"),
                 ("    sim_cycle_done(&S, wall0, now_ns(), 0);", "    (void)0;", "tick 0's CYCLE"),
                 ("        dispatched++;   /* T-07", "        /* T-07", "count each message"),
                 ("    sim_cycle_done(&S, deadline, now_ns(), msgs);", "    sim_cycle_done(&S, now, now_ns(), msgs);",
                  "hand the core its deadline"),
                 ("    sim_cycle_done(&S, deadline, now_ns(), msgs);", "    (void)deadline;", "on_tick calls")]
        for old, new, needle in cases:
            with self.subTest(change=old[:40]):
                m = self.mutated(old, new)
                got = new_form_problems(m) + handler_problems(m)
                self.assertTrue(any(needle in x for x in got), "T-07: %s not among %r" % (needle, got))
        core = self.mutated("    s->cyc[s->tick].msgs = msgs;", "    s->cyc[s->tick].msgs = msgs;\n    s->x_um += 1;",
                            self.core)
        self.assertIn("sim_cycle_done (the wall side) touches the rule field 'x_um'", wall_free_problems(core),
                      "T-07: sim_cycle_done is checked as wall side")

    def test_f6_hold_mutations(self):
        """T-07 M2: each F6 hold condition failing once."""
        cases = [("                return _RESMGR_NOREPLY;\n", "                return EOK;\n", "lidar_read does not hold"),
                 ("    if (_IO_READ_GET_NBYTES(msg) >= sizeof r && sim_f6_hold(&S)) {",
                  "    if (_IO_READ_GET_NBYTES(msg) >= sizeof r) {", "lidar_read does not hold"),
                 ("    if (!sim_f6_release_now(&S)) {\n        return;\n    }\n", "", "release_held_reads does not return"),
                 ("            (void)MsgError(ctp->rcvid, EINTR);", "            (void)MsgError(ctp->rcvid, EOK);",
                  "lidar_unblock does not"),
                 ("            MsgError(lidarwait[i].rcvid, EBADF);", "            (void)i;", "lidar_close_dup does not"),
                 ("            MsgError(lidarwait[i].rcvid, EIO);", "            (void)i;", "still-held reads EIO"),
                 ("    lidar_io_funcs.unblock = lidar_unblock;", "    (void)lidar_unblock;", "not attached"),
                 ("    release_held_reads();   /* T-07", "    /* removed */ (void)0;   /* T-07", "on_tick calls"),
                 ("                lidarwait[i].coid = ctp->info.coid;\n",
                  "                lidarwait[i].coid = ctp->info.coid;\n                MsgReply(ctp->rcvid, 0, NULL, 0);\n",
                  "MsgReply in ['lidar_read', 'release_held_reads', 'reply_due_logs']"),
                 ("    sim_lidar_read(&S, &r);\n    for (int i = 0; i < SIM_LIDAR_HELD_MAX; i++) {",
                  "    printf(\"r\");\n    sim_lidar_read(&S, &r);\n    for (int i = 0; i < SIM_LIDAR_HELD_MAX; i++) {",
                  "I/O in release_held_reads")]
        for old, new, needle in cases:
            with self.subTest(change=old[:40]):
                m = self.mutated(old, new)
                got = f6_hold_problems(m) + deferral_problems(m) + handler_problems(m)
                self.assertTrue(any(needle in x for x in got), "T-07 M2: %s not among %r" % (needle, got))

    def test_timer_mutations(self):
        cases = [("timer_settime(tick_timer, TIMER_ABSTIME, &its, NULL)", "timer_settime(tick_timer, 0, &its, NULL)",
                  "without TIMER_ABSTIME"),
                 ("    memset(&its, 0, sizeof its);", "    memset(&its, 0, sizeof its);\n    its.it_interval = its.it_value;",
                  "it_interval is set"),
                 ("timer_create(CLOCK_MONOTONIC,", "timer_create(CLOCK_PROCESS_CPUTIME_ID,", "CLOCK_MONOTONIC"),
                 ("    if (!over && arm_next(now) != 0) {", "    if (!over && 0) {",   # T-03a: on_tick's new form
                  "does not re-arm")]
        for old, new, needle in cases:
            with self.subTest(change=new):
                self.assertTrue(any(needle in x for x in timer_problems(self.mutated(old, new))))


class TestWallFreeGuardFails(unittest.TestCase):
    """B-T02-03: the wall-free guard fails on each way wall time could reach the plant, Codex's edit first."""

    def setUp(self):
        with open(CORE[0], encoding="utf-8") as f:
            self.core = f.read()

    def mutated(self, old, new):
        self.assertEqual(self.core.count(old), 1, old)
        return self.core.replace(old, new, 1)

    def test_codex_edit_and_its_variants(self):
        codex = "s->x_um += (gap > 20000000u && gap < SIM_STALL_NS && s->v_um_s != 0) ? 1 : 0;"
        cases = [  # Codex's B-T02-03 expression, where gap is in scope now: the wall side
                 ("    s->last_wall_ns = wall;\n}", "    " + codex + "\n    s->last_wall_ns = wall;\n}",
                  "sim_note_wall (the wall side) touches the rule field 'x_um'"),
                 # the same idea in the rules, through a wall field of the struct
                 ("    s->x_um += sim_tdiv(d * cs, SIM_Q30);\n",
                  "    s->x_um += sim_tdiv(d * cs, SIM_Q30) + ((s->last_wall_ns % 2u) ? 1 : 0);\n",
                  "sim_rule_tick (a rule, or a function a rule calls) has wall time in its body: 'last_wall_ns'"),
                 ("    s->y_um += sim_tdiv(d * sn, SIM_Q30);\n",
                  "    s->y_um += sim_tdiv(d * sn, SIM_Q30) + ((s->last_wall_ns % 2u) ? 1 : 0);\n",
                  "sim_rule_tick (a rule, or a function a rule calls) has wall time in its body: 'last_wall_ns'"),
                 ("    s->theta += (uint32_t)(s->w / 100);\n",
                  "    s->theta += (uint32_t)(s->w / 100) + ((s->last_wall_ns % 2u) ? 1u : 0u);\n",
                  "sim_rule_tick (a rule, or a function a rule calls) has wall time in its body: 'last_wall_ns'"),
                 # in the wrapper, after the rules
                 ("    over = sim_rule_tick(s);\n", "    over = sim_rule_tick(s);\n    s->x_um += wall & 1u;\n",
                  "sim_tick (the wall side) touches the rule field 'x_um'"),
                 # a rule that is handed the time
                 ("static inline int sim_rule_lease(struct sim *s)", "static inline int sim_rule_lease(struct sim *s, "
                  "uint64_t now)", "sim_rule_lease (a rule, or a function a rule calls) has wall time in its parameters"),
                 # a rule that calls the wall side
                 ("    sim_rule_lease(s);\n", "    sim_rule_lease(s);\n    sim_stamp(s, 0, 0);\n",
                  "a rule calls the wall side (sim_stamp)"),
                 # a wrapper that calls more than its rule and the stamp
                 ("    sim_note_wall(s, wall);\n", "    sim_note_wall(s, wall);\n    sim_rule_lease(s);\n",
                  "sim_tick calls")]
        for old, new, needle in cases:
            with self.subTest(change=new.strip()[:60]):
                probs = wall_free_problems(self.mutated(old, new))
                self.assertTrue(any(needle in x for x in probs), probs)

    # Codex round 2, R2-01 (R42): the wall side can't reach a rule field through a pointer
    NOTE_WALL = "    s->last_wall_ns = wall;\n}\n\n/* Tick 0"

    def note_wall(self, stmt):
        return wall_free_problems(self.mutated(self.NOTE_WALL, "    " + stmt + "\n" + self.NOTE_WALL))

    def test_codex_round_2_statement_and_two_variants(self):
        n = "sim_note_wall (the wall side) "
        for stmt, needles in (
                ("*(int64_t *)((char *)s + offsetof(struct sim, tick) + sizeof s->tick) += gap == 21000000u;",
                 ("uses offsetof", "casts to a pointer type: '(int64_t *)'", "casts to a pointer type: '(char *)'",
                  "has a (char *) cast", "dereferences with unary *",
                  "uses its pointer parameter 's' other than as s-> or a whole call argument")),
                ("*(&s->tick + 1) += gap == 21000000u;",
                 ("takes an address with unary &", "dereferences with unary *")),
                ("(&s->tick)[1] += gap == 21000000u;",
                 ("takes an address with unary &", "subscripts something that is not a member"))):
            with self.subTest(stmt=stmt):
                probs = self.note_wall(stmt)
                for needle in needles:
                    self.assertTrue(any(x.startswith(n + needle) for x in probs), (needle, probs))

    def test_each_c_rule_fails_on_its_own_edit(self):
        for stmt, needle in (
                ("s->lost += offsetof(struct sim, lost) == 0;", "sim_note_wall (the wall side) uses offsetof"),
                ("s->lost += (const void *)s->rec != 0;",
                 "sim_note_wall (the wall side) casts to a pointer type: '(const void *)'"),
                ("s->lost += (char *)s->replay_err != 0;", "sim_note_wall (the wall side) has a (char *) cast"),
                ("s->lost += &s->lost != 0;", "sim_note_wall (the wall side) takes an address with unary &"),
                ("s->lost += *s->replay_err;", "sim_note_wall (the wall side) dereferences with unary *"),
                ("s->lost += s == 0;", "sim_note_wall (the wall side) uses its pointer parameter 's' other than as "
                                       "s-> or a whole call argument"),
                ("uint64_t *r42 = 0;", "sim_note_wall (the wall side) declares a pointer variable: 'uint64_t *r42 ='"),
                ("uint64_t r42[1] = {0}; s->lost += r42[0];",
                 "sim_note_wall (the wall side) subscripts something that is not a member"),
                ("s->lost += s->rec + 1 != 0;",
                 "sim_note_wall (the wall side) does pointer arithmetic on a pointer or array member: '->rec +'"),
                ("s->lost += 1 + s->stalls != 0;",
                 "sim_note_wall (the wall side) does pointer arithmetic on a pointer or array member: '+ s->stalls'")):
            with self.subTest(stmt=stmt):
                probs = self.note_wall(stmt)
                self.assertTrue(any(x.startswith(needle) for x in probs), probs)
        # the wrappers and sim_stamp too
        for old, new, needle in (
                ("    over = sim_rule_tick(s);\n", "    over = sim_rule_tick(s);\n    s->lost += &s->lost != 0;\n",
                 "sim_tick (the wall side) takes an address with unary &"),
                ("    int r = sim_rule_cmd_apply(s, c);\n",
                 "    int r = sim_rule_cmd_apply(s, c);\n\n    r += c == 0;\n",
                 "sim_cmd_apply (the wall side) uses its pointer parameter 'c'"),
                ("    s->stamp_state = 0;\n", "    s->stamp_state = 0;\n    s->lost += (char *)s->replay_err != 0;\n",
                 "sim_stamp (the wall side) has a (char *) cast")):
            with self.subTest(change=new.strip()[-40:]):
                probs = wall_free_problems(self.mutated(old, new))
                self.assertTrue(any(x.startswith(needle) for x in probs), probs)

    def test_only_the_wall_time_mutant_fails_the_guard(self):
        """m10 (the lease counted in wall time) must fail it; every other mutant patch leaves it passing."""
        import subprocess
        import tempfile
        folder = os.path.join(REPO, "docs", "evidence", "T-02", "mutants")
        failing = []
        for name in sorted(f for f in os.listdir(folder) if re.fullmatch(r"m\d+\.patch", f)):
            with tempfile.TemporaryDirectory() as d:
                subprocess.run(["cp", "-a", os.path.join(REPO, "target"), d], check=True)
                with open(os.path.join(folder, name), "rb") as f:
                    r = subprocess.run(["patch", "-p1", "--batch", "--forward", "--fuzz=0", "-d", d], stdin=f,
                                       capture_output=True, text=True, timeout=30)
                self.assertEqual(r.returncode, 0, name + r.stdout + r.stderr)
                texts = []
                for path in CORE:   # the copy's own headers (R42: the pointer fields come from all of them)
                    with open(os.path.join(d, os.path.relpath(path, REPO)), encoding="utf-8") as f:
                        texts.append(f.read())
                if wall_free_problems(texts[0], texts[1:]):
                    failing.append(name[:-len(".patch")])
        self.assertEqual(failing, ["m10"])


if __name__ == "__main__":
    unittest.main()
