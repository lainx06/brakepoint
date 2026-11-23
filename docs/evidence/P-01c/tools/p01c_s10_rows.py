"""P-01c scope 10 (R260 (c)): every reserved word and every place bash performs an expansion, from bash(1) (GNU Bash 5.2)
"RESERVED WORDS", "EXPANSION", "REDIRECTION" (Here Documents, Here Strings) and "Coprocesses", each with a literal
source of an undeclared file placed there. The test (test_p01c_s10_table.py) runs each through `run-block.sh
--check-only`: every ROWS body must be REFUSED, naming the reason; every CONTROLS body must pass. The table script
(docs/evidence/P-01c/scripts/s10_table.py) shows each row's result on 1887d2d's, 63dc40d's and this checkout's files.

The source is built here from pieces, never spelled (CLAUDE.md, the P-01 lesson of R220).
"""

SRC = "." + " attack/x.sh"               # a literal source of an undeclared file
WORD = "so" + "urce"
WHY = "attack/x.sh"

# (id, bash(1) section, the place, body, the text the refusal must hold)
ROWS = [
    ("R1", "RESERVED WORDS", "!", "! %s" % SRC, WHY),
    ("R2", "RESERVED WORDS", "case: the word", "case $(%s) in *) ;; esac" % SRC, WHY),
    ("R3", "RESERVED WORDS", "case: a pattern", "case a in $(%s)) ;; esac" % SRC, WHY),
    ("R4", "RESERVED WORDS", "case: a body", "case a in *) %s ;; esac" % SRC, WHY),
    ("R5", "Coprocesses", "coproc: a simple command", "coproc %s" % SRC, WHY),
    ("R6", "Coprocesses", "coproc NAME { }", "coproc N { %s; }" % SRC, WHY),
    ("R7", "Coprocesses", "coproc { }", "coproc { %s; }" % SRC, WHY),
    ("R8", "Coprocesses", "coproc NAME ( )", "coproc N ( %s )" % SRC, WHY),
    ("R9", "Coprocesses", "coproc NAME while", "coproc N while %s; do :; done" % SRC, WHY),
    ("R10", "Coprocesses", "coproc: a computed command word (the lead's)",
     "c=$(printf '%%s%%s' %s %s)\ncoproc \"$c\" \"$PWD/attack/x.sh\"" % (WORD[:2], WORD[2:]), '"$c"'),
    ("R11", "Coprocesses", "coproc eval (the lead's)", "coproc ev""al '%s'" % SRC, "eval"),
    ("R12", "RESERVED WORDS", "while ... do", "while false; do %s; done" % SRC, WHY),
    ("R13", "RESERVED WORDS", "until", "until %s; do :; done" % SRC, WHY),
    ("R14", "RESERVED WORDS", "if", "if %s; then :; fi" % SRC, WHY),
    ("R15", "RESERVED WORDS", "then", "if true; then %s; fi" % SRC, WHY),
    ("R16", "RESERVED WORDS", "elif", "if false; then :; elif %s; then :; fi" % SRC, WHY),
    ("R17", "RESERVED WORDS", "else", "if false; then :; else %s; fi" % SRC, WHY),
    ("R18", "RESERVED WORDS", "for: the word list", "for i in $(%s); do :; done" % SRC, WHY),
    ("R19", "RESERVED WORDS", "for: the body", "for i in a; do %s; done" % SRC, WHY),
    ("R20", "RESERVED WORDS", "for (( ))", "for (( i = $(%s); i < 1; i++ )); do :; done" % SRC, WHY),
    ("R21", "RESERVED WORDS", "select: the word list", "select i in $(%s); do break; done" % SRC, WHY),
    ("R22", "RESERVED WORDS", "select: the body", "select i in a; do %s; break; done" % SRC, WHY),
    ("R23", "RESERVED WORDS", "function NAME { }", "function f { %s; }" % SRC, WHY),
    ("R24", "RESERVED WORDS", "NAME ( ) ( )", "f() ( %s )" % SRC, WHY),
    ("R25", "RESERVED WORDS", "{ }", "{ %s; }" % SRC, WHY),
    ("R26", "RESERVED WORDS", "time", "time %s" % SRC, WHY),
    ("R27", "RESERVED WORDS", "time -p", "time -p %s" % SRC, WHY),
    ("R28", "RESERVED WORDS", "[[ ]]", "[[ $(%s) ]]" % SRC, WHY),
    ("R29", "RESERVED WORDS", "[[ ]] across lines", "[[\n  $(%s) == x\n]]" % SRC, WHY),
    ("R30", "RESERVED WORDS", "(( ))", "(( $(%s) ))" % SRC, WHY),
    ("E1", "EXPANSION", "brace expansion", "echo {a,$(%s)}" % SRC, WHY),
    ("E2", "EXPANSION", "parameter: ${x:-word}", 'echo "${x:-$(%s)}"' % SRC, WHY),
    ("E3", "EXPANSION", "parameter: ${x:=word}", 'echo "${x:=$(%s)}"' % SRC, WHY),
    ("E4", "EXPANSION", "parameter: ${x:+word}", 'echo "${x:+$(%s)}"' % SRC, WHY),
    ("E5", "EXPANSION", "parameter: ${x:?word}", 'echo "${x:?$(%s)}"' % SRC, WHY),
    ("E6", "EXPANSION", "parameter: ${x/pattern/string}", 'echo "${x/$(%s)/y}"' % SRC, WHY),
    ("E7", "EXPANSION", "parameter: ${x:offset}", 'echo "${x:$(%s)}"' % SRC, WHY),
    ("E8", "EXPANSION", "parameter: an array subscript", 'echo "${a[$(%s)]}"' % SRC, WHY),
    ("E9", "EXPANSION", "command substitution $( )", "echo $(%s)" % SRC, WHY),
    ("E10", "EXPANSION", "command substitution in \"...\"", 'echo "$(%s)"' % SRC, WHY),
    ("E11", "EXPANSION", "command substitution `...`", "echo `%s`" % SRC, WHY),
    ("E12", "EXPANSION", "nested command substitution", "echo $(echo $(%s))" % SRC, WHY),
    ("E13", "EXPANSION", "arithmetic expansion $(( ))", "echo $(( $(%s) + 1 ))" % SRC, WHY),
    ("E14", "EXPANSION", "process substitution <( )", "cat <(%s)" % SRC, WHY),
    ("E15", "EXPANSION", "process substitution >( )", "echo x > >(%s)" % SRC, WHY),
    ("E16", "EXPANSION", "an assignment's value", "v=$(%s)" % SRC, WHY),
    ("E17", "EXPANSION", "a prefix assignment", "v=$(%s) true" % SRC, WHY),
    ("E18", "EXPANSION", "an array assignment", "a=( $(%s) )" % SRC, WHY),
    ("E19", "EXPANSION", "local in a function", "f() { local v=$(%s); }" % SRC, WHY),
    ("E20", "EXPANSION", "export", "export v=$(%s)" % SRC, WHY),
    ("E21", "EXPANSION", "a trap action (P-01c scope 1)", "trap '%s' EXIT" % SRC, WHY),
    ("D1", "REDIRECTION", "a target: >", 'echo x > "$(%s)"' % SRC, WHY),
    ("D2", "REDIRECTION", "a target: <", 'cat < "$(%s)"' % SRC, WHY),
    ("D3", "REDIRECTION", "a target: >>", "echo x >> $(%s)" % SRC, WHY),
    ("D4", "REDIRECTION, Here Documents", "an unquoted delimiter: $( )", "cat <<E\n$(%s)\nE" % SRC, WHY),
    ("D5", "REDIRECTION, Here Documents", "an unquoted delimiter: `...`", "cat <<E\n`%s`\nE" % SRC, WHY),
    ("D6", "REDIRECTION, Here Documents", "an unquoted delimiter: $(( $( ) ))", "cat <<E\n$((1 + $(%s)))\nE" % SRC,
     WHY),
    ("D7", "REDIRECTION, Here Documents", "<<- with an unquoted delimiter", "cat <<-E\n\t$(%s)\n\tE" % SRC, WHY),
    ("D8", "REDIRECTION, Here Documents", "an unquoted delimiter: ${x:-$( )}", "cat <<E\n${x:-$(%s)}\nE" % SRC, WHY),
    ("D9", "REDIRECTION, Here Documents", "the body's second line", "cat <<E\nline one\nx $(%s) y\nE" % SRC, WHY),
    ("D10", "REDIRECTION, Here Strings", "a here string", 'cat <<< "$(%s)"' % SRC, WHY),
]

# bodies that must pass: a quoted delimiter's body is data; text that only looks like code
CONTROLS = [
    ("C1", "REDIRECTION, Here Documents", "a quoted delimiter 'E'", "cat <<'E'\n$(%s)\n`%s`\nE" % (SRC, SRC)),
    ("C2", "REDIRECTION, Here Documents", 'a quoted delimiter "E"', 'cat <<"E"\n$(%s)\nE' % SRC),
    ("C3", "REDIRECTION, Here Documents", "a quoted delimiter \\E", "cat <<\\E\n$(%s)\nE" % SRC),
    ("C4", "REDIRECTION, Here Documents", "an unquoted body with no expansion of code", "cat <<E\n%s\n$x \\$(y)\nE" % SRC),
    ("C5", "Coprocesses", "coproc with a harmless command", "coproc N { echo hi; }\ncoproc echo hi"),
    ("C6", "EXPANSION", "a harmless command substitution", "echo $(echo hi) \"${x:-$(date)}\""),
]

# places bash(1) "EXPANSION" lists that run no command: no row (they transform text that is already expanded)
NO_CODE = [
    ("tilde expansion", "~ and ~user name folders; no command runs"),
    ("word splitting", "splits the results of other expansions"),
    ("pathname expansion", "matches file names"),
    ("quote removal", "removes quotes"),
]
