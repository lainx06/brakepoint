#!/usr/bin/env python3
"""T-16 A6 (R356 item 4, plan.md section 6.1 I): no floating point in the core headers target/include/sim_core.h and
target/include/sim_scenario.h. Reads only; writes nothing but its standard output.

    python3 -I -B docs/evidence/T-16/int_check.py             the two headers; last line A6=PASS files=2 or A6=FAIL
    python3 -I -B docs/evidence/T-16/int_check.py --planted   each kind planted once into a copy of sim_core.h's text
                                                              (in memory) must be refused, and each control kept;
                                                              last line PLANTED=PASS planted=N controls=M or FAIL

On the code with comments and string and character literals removed, it refuses: the types float, double, long
double, _Float<n>, _Float<n>x and __float128 (and the words _Complex, _Imaginary); an include of <math.h>,
<tgmath.h>, <complex.h> or <fenv.h>; a floating literal (a decimal point after or before a digit, a decimal exponent,
a hexadecimal float with p, an f suffix on such a literal); a call of a <math.h> function name. In the string
literals of the raw text it refuses a floating printf conversion (%f %e %g %a, any flags). Exit 0 PASS, 1 FAIL."""

import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
FILES = ("target/include/sim_core.h", "target/include/sim_scenario.h")
TYPES = re.compile(r"\b(float|double|_Float\d+x?|__float128|_Complex|_Imaginary)\b")
INCLUDES = re.compile(r"#\s*include\s*[<\"](math|tgmath|complex|fenv)\.h[>\"]")
DEC_FLOAT = re.compile(r"(?<![\w.])(?:\d+\.\d*|\.\d+)(?:[eE][-+]?\d+)?[fFlL]?(?![\w.])|"
                       r"(?<![\w.])\d+[eE][-+]?\d+[fFlL]?(?![\w.])")
HEX_FLOAT = re.compile(r"(?<![\w.])0[xX](?:[0-9a-fA-F]*\.[0-9a-fA-F]*|[0-9a-fA-F]+)[pP][-+]?\d+[fFlL]?")
MATH = ("sin", "cos", "tan", "asin", "acos", "atan", "atan2", "sinh", "cosh", "tanh", "exp", "exp2", "expm1", "log",
        "log2", "log10", "log1p", "pow", "sqrt", "cbrt", "hypot", "floor", "ceil", "round", "lround", "llround",
        "trunc", "rint", "lrint", "llrint", "nearbyint", "fmod", "remainder", "fabs", "fmin", "fmax", "fma", "frexp",
        "ldexp", "modf", "copysign", "nan")
MATH_CALL = re.compile(r"\b(?:%s)[fl]?\s*\(" % "|".join(MATH))
PRINTF_FLOAT = re.compile(r"%[-+ #0]*(?:\d+|\*)?(?:\.(?:\d+|\*))?[lL]?[fFeEgGaA]")
STRING = re.compile(r'"(?:\\.|[^"\\\n])*"')


def strip(raw):
    """The text with comments, string literals and character literals replaced by spaces (newlines kept)."""
    out, i, n = [], 0, len(raw)
    while i < n:
        c = raw[i]
        if raw.startswith("//", i):
            j = raw.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif raw.startswith("/*", i):
            j = raw.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append("".join(ch if ch == "\n" else " " for ch in raw[i:j]))
            i = j
        elif c in "\"'":
            j = i + 1
            while j < n and raw[j] != c and raw[j] != "\n":
                j += 2 if raw[j] == "\\" else 1
            j = min(j + 1, n)
            out.append(c + " " * (j - i - 2) + c if j - i >= 2 else " " * (j - i))
            i = j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def problems(raw):
    code, p = strip(raw), []
    for name, rx in (("a floating type", TYPES), ("an include of a floating-point header", INCLUDES),
                     ("a floating literal", DEC_FLOAT), ("a hexadecimal floating literal", HEX_FLOAT),
                     ("a call of a <math.h> function", MATH_CALL)):
        for m in rx.finditer(code):
            p.append("%s: %r on line %d" % (name, m.group(0), code[:m.start()].count("\n") + 1))
    for s in STRING.finditer(strip_comments_only(raw)):
        if PRINTF_FLOAT.search(s.group(0)):
            p.append("a floating printf conversion: %r" % s.group(0))
    return p


def strip_comments_only(raw):
    """The text with only the comments removed (a string inside a comment is not a string)."""
    out, i, n = [], 0, len(raw)
    while i < n:
        if raw.startswith("//", i):
            j = raw.find("\n", i)
            i = n if j < 0 else j
        elif raw.startswith("/*", i):
            j = raw.find("*/", i + 2)
            i = n if j < 0 else j + 2
        elif raw[i] == '"':
            m = STRING.match(raw, i)
            j = m.end() if m else i + 1
            out.append(raw[i:j])
            i = j
        else:
            out.append(raw[i])
            i += 1
    return "".join(out)


PLANTS = (("float", "float f_planted;"), ("double", "double d_planted;"), ("long double", "long double ld;"),
          ("_Float32", "_Float32 x32;"), ("_Float64x", "_Float64x x64;"), ("__float128", "__float128 q;"),
          ("math.h", "#include <math.h>"), ("tgmath.h", "#include <tgmath.h>"), ("complex.h", "#include <complex.h>"),
          ("fenv.h", "#include <fenv.h>"), ("1.5", "static const int64_t z1 = 1.5;"),
          ("2.", "static const int64_t z2 = 2.;"), (".5", "static const int64_t z3 = .5;"),
          ("1e9", "static const int64_t z4 = 1e9;"), ("1.0f", "static const int64_t z5 = 1.0f;"),
          ("0x1p4", "static const int64_t z6 = 0x1p4;"), ("0x1.8p1", "static const int64_t z7 = 0x1.8p1;"),
          ("sqrt(", "static inline int64_t z8(void) { return (int64_t)sqrt(4); }"),
          ("floor(", "static inline int64_t z9(void) { return (int64_t)floor(4); }"),
          ("sinf(", "static inline int64_t z10(void) { return (int64_t)sinf(1); }"),
          ("%f", 'static inline void z11(void) { printf("%f\\n", 1); }'),
          ("%.3g", 'static inline void z12(void) { printf("x=%.3g\\n", 1); }'))
CONTROLS = (("a hex integer with E", "static const int64_t c1 = 0x1E5;"),
            ("a name with digits and e", "static const int64_t x1e5 = 7;"),
            ("floating words in a comment", "/* 1.5 double sqrt(2) <math.h> %f */"),
            ("a decimal point in a string", 'static const char c2[] = "v1.5";'),
            ("a member after an index", "static inline int64_t c3(const struct sim *s) { return s->rec[0].x_um; }"),
            ("an integer suffix", "static const uint64_t c4 = 10ULL;"))


def main(argv):
    if argv == ["--planted"]:
        with open(os.path.join(REPO, FILES[0]), encoding="utf-8") as f:
            base = f.read()
        ok = problems(base) == []
        print("base (sim_core.h as it is): %d problem(s)" % len(problems(base)))
        for name, text in PLANTS:
            p = problems(base + "\n" + text + "\n")
            print("planted %-10s refused: %s%s" % (name, bool(p), (" (" + p[0] + ")") if p else ""))
            ok = ok and bool(p)
        for name, text in CONTROLS:
            p = problems(base + "\n" + text + "\n")
            print("control %-28s kept: %s%s" % (name, not p, (" (" + p[0] + ")") if p else ""))
            ok = ok and not p
        print("PLANTED=%s planted=%d controls=%d" % ("PASS" if ok else "FAIL", len(PLANTS), len(CONTROLS)))
        return 0 if ok else 1
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    bad = 0
    for rel in FILES:
        with open(os.path.join(REPO, rel), encoding="utf-8") as f:
            raw = f.read()
        p = problems(raw)
        print("%s: %d line(s), %d problem(s)" % (rel, raw.count("\n"), len(p)))
        for x in p:
            print("  " + x)
        bad += len(p)
    print("A6=%s files=%d" % ("PASS" if bad == 0 else "FAIL", len(FILES)))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
