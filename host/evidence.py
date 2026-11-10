#!/usr/bin/env python3
"""Shared evidence readers for host/a6_check.py, host/features_table.py and host/serial_dump.py (T-01b; part of the
evidence chain, R26). Keeping one parser means the checkers can't disagree about what a log says.

Marker parser (T-01b scope 3, finding E-05). The guest's autorun.sh prints, on the serial console:
    === CRASHLAB BEGIN <name>          a program's output starts
    === CRASHLAB END <name> rc=<n>     ... and ends, with its exit status
    === CRASHLAB DONE rc=<n>           every program has run (printed once, then the guest shuts down)
Result lines are FEATURE <id> ... (feature checks) and TEST / TESTS / TRIAL / EXPIRY_TRIALS ... (motor_test).
A later controller under test shares this console, so a program can print marker-shaped lines. The rules:
  - lines are split on "\\n" only (one trailing "\\r" dropped), never on the other characters str.splitlines()
    treats as line breaks, so every parser sees the same lines;
  - a section is CORRUPT when: a BEGIN arrives while it (or another section) is open (both are corrupt); an END
    doesn't match the open section (both); an END arrives with nothing open; a second section has its name; it is
    still open at the end of the log; DONE arrives while it is open; a marker or result line for it comes after DONE;
  - a result line outside its own section corrupts its owner (the program for that FEATURE id, or motor_test) and
    the section it appeared in, if any;
  - any other line starting with "=== CRASHLAB" is a malformed marker: it corrupts the open section, or is a
    problem for the whole run if no section is open;
  - a log must have exactly one DONE line, outside any section; otherwise that is a problem for the whole run.
A corrupt section, or any run problem, means its results can't be attributed: callers report them INCONCLUSIVE (or
fail A6), never PASS.
"""

import re

MARKER = "=== CRASHLAB"
BEGIN_RE = re.compile(r"^=== CRASHLAB BEGIN (\S+)\s*$")
END_RE = re.compile(r"^=== CRASHLAB END (\S+) rc=(-?\d+)\s*$")
DONE_RE = re.compile(r"^=== CRASHLAB DONE rc=(-?\d+)\s*$")
FEATURE_RE = re.compile(r"^FEATURE (\S+) (PASS|FAIL|NOT_AVAILABLE) reason=(\S+)(.*?)\s*$")
RESULT_RE = re.compile(r"^(FEATURE|TEST|TESTS|TRIAL|EXPIRY_TRIALS)(?: |$)")
MOTOR_TEST = "motor_test"


def lines_of(text):
    """Split on "\\n" only and drop one trailing "\\r" per line (see the module docstring)."""
    parts = text.split("\n")
    if parts and parts[-1] == "":
        parts.pop()
    return [p[:-1] if p.endswith("\r") else p for p in parts]


class Log:
    """The parsed log: sections, corrupt sections with their reasons, and run-level problems."""

    def __init__(self):
        self.sections = {}   # name -> {"lines": [...], "rc": int or None, "ended": bool}
        self.corrupt = {}    # name -> [reason, ...]
        self.problems = []   # reasons that affect the whole run
        self.done = []       # the rc of every DONE line, in order

    def mark(self, name, why):
        reasons = self.corrupt.setdefault(name, [])
        if why not in reasons:
            reasons.append(why)

    def section_problems(self, name):
        """Reasons why `name`'s results can't be used: run problems first, then the section's own."""
        return list(self.problems) + list(self.corrupt.get(name, []))


def result_owner(line, feature_owner):
    """None if `line` is not a result line; else the section that owns it ("" if no known owner)."""
    m = RESULT_RE.match(line)
    if not m:
        return None
    if m.group(1) == "FEATURE":
        parts = line.split()
        return feature_owner.get(parts[1], "") if len(parts) > 1 else ""
    return MOTOR_TEST


def parse(text, feature_owner=None):
    """Parse a condensed serial log. feature_owner maps a FEATURE id to the program whose section must hold it."""
    feature_owner = feature_owner or {}
    log = Log()
    current = None
    after_done = False
    for n, line in enumerate(lines_of(text), 1):
        if line.startswith(MARKER):
            b, e, d = BEGIN_RE.match(line), END_RE.match(line), DONE_RE.match(line)
            if b:
                name = b.group(1)
                if after_done:
                    log.mark(name, "line %d: BEGIN %s after DONE" % (n, name))
                if current is not None:
                    why = "line %d: BEGIN %s inside open section %s" % (n, name, current)
                    log.mark(current, why)
                    log.mark(name, why)
                if name in log.sections:
                    log.mark(name, "line %d: a second section named %s" % (n, name))
                log.sections.setdefault(name, {"lines": [], "rc": None, "ended": False})
                current = name
            elif e:
                name = e.group(1)
                if after_done:
                    log.mark(name, "line %d: END %s after DONE" % (n, name))
                if current is None:
                    log.mark(name, "line %d: END %s with no section open" % (n, name))
                elif current != name:
                    why = "line %d: END %s does not match open section %s" % (n, name, current)
                    log.mark(current, why)
                    log.mark(name, why)
                    current = None
                else:
                    log.sections[name]["rc"] = int(e.group(2))
                    log.sections[name]["ended"] = True
                    current = None
            elif d:
                log.done.append(int(d.group(1)))
                if current is not None:
                    log.mark(current, "line %d: DONE inside open section %s" % (n, current))
                after_done = True
            else:
                why = "line %d: malformed marker %r" % (n, line[:80])
                if current is not None:
                    log.mark(current, why)
                else:
                    log.problems.append(why)
            continue
        owner = result_owner(line, feature_owner)
        if owner is not None:
            what = line.split(" ", 2)[:2]
            label = " ".join(what)
            if after_done:
                target = owner or current
                why = "line %d: result line %r after DONE" % (n, label)
                if target:
                    log.mark(target, why)
                else:
                    log.problems.append(why)
            if current is None:
                why = "line %d: result line %r outside any section" % (n, label)
                if owner:
                    log.mark(owner, why)
                else:
                    log.problems.append(why)
            elif owner and owner != current:
                why = "line %d: result line %r for %s inside section %s" % (n, label, owner, current)
                log.mark(owner, why)
                log.mark(current, why)
        if current is not None:
            log.sections[current]["lines"].append(line)
    if current is not None:
        log.mark(current, "section %s never ended" % current)
    if len(log.done) != 1:
        log.problems.append("%d '=== CRASHLAB DONE' lines (exactly 1 expected)" % len(log.done))
    return log
