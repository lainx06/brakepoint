# P-01c scope 10: the table of R260 (c)

Every reserved word and every place bash performs an expansion, from bash(1) (GNU Bash 5.2) "RESERVED WORDS", "EXPANSION", "REDIRECTION" and "Coprocesses", with a literal `. attack/x.sh` (an undeclared file) placed there. Made by `python3 -I -B docs/evidence/P-01c/scripts/s10_table.py build/p01c-red/base/tools/loop build/p01c-red/63dc40d/tools/loop .` (blockcheck's reader, nothing declared). The test of each row is `test_p01c_s10_table.py` (through `run-block.sh --check-only`).

| Row | bash(1) | Place | 1887d2d | 63dc40d | After |
|---|---|---|---|---|---|
| R1 | RESERVED WORDS | ! | REFUSED | REFUSED | REFUSED |
| R2 | RESERVED WORDS | case: the word | REFUSED | REFUSED | REFUSED |
| R3 | RESERVED WORDS | case: a pattern | REFUSED | REFUSED | REFUSED |
| R4 | RESERVED WORDS | case: a body | REFUSED | REFUSED | REFUSED |
| R5 | Coprocesses | coproc: a simple command | PASS (nothing recognised) | PASS (nothing recognised) | REFUSED |
| R6 | Coprocesses | coproc NAME { } | PASS (nothing recognised) | PASS (nothing recognised) | REFUSED |
| R7 | Coprocesses | coproc { } | PASS (nothing recognised) | PASS (nothing recognised) | REFUSED |
| R8 | Coprocesses | coproc NAME ( ) | REFUSED (the reader can't read it) | REFUSED (the reader can't read it) | REFUSED |
| R9 | Coprocesses | coproc NAME while | PASS (nothing recognised) | PASS (nothing recognised) | REFUSED |
| R10 | Coprocesses | coproc: a computed command word (the lead's) | PASS (nothing recognised) | PASS (nothing recognised) | REFUSED |
| R11 | Coprocesses | coproc eval (the lead's) | PASS (nothing recognised) | PASS (nothing recognised) | REFUSED |
| R12 | RESERVED WORDS | while ... do | REFUSED | REFUSED | REFUSED |
| R13 | RESERVED WORDS | until | REFUSED | REFUSED | REFUSED |
| R14 | RESERVED WORDS | if | REFUSED | REFUSED | REFUSED |
| R15 | RESERVED WORDS | then | REFUSED | REFUSED | REFUSED |
| R16 | RESERVED WORDS | elif | REFUSED | REFUSED | REFUSED |
| R17 | RESERVED WORDS | else | REFUSED | REFUSED | REFUSED |
| R18 | RESERVED WORDS | for: the word list | REFUSED | REFUSED | REFUSED |
| R19 | RESERVED WORDS | for: the body | REFUSED | REFUSED | REFUSED |
| R20 | RESERVED WORDS | for (( )) | PASS (nothing recognised) | REFUSED | REFUSED |
| R21 | RESERVED WORDS | select: the word list | REFUSED | REFUSED | REFUSED |
| R22 | RESERVED WORDS | select: the body | REFUSED | REFUSED | REFUSED |
| R23 | RESERVED WORDS | function NAME { } | REFUSED | REFUSED | REFUSED |
| R24 | RESERVED WORDS | NAME ( ) ( ) | REFUSED | REFUSED | REFUSED |
| R25 | RESERVED WORDS | { } | REFUSED | REFUSED | REFUSED |
| R26 | RESERVED WORDS | time | REFUSED | REFUSED | REFUSED |
| R27 | RESERVED WORDS | time -p | REFUSED | REFUSED | REFUSED |
| R28 | RESERVED WORDS | [[ ]] | REFUSED | REFUSED | REFUSED |
| R29 | RESERVED WORDS | [[ ]] across lines | REFUSED (the reader can't read it) | REFUSED | REFUSED |
| R30 | RESERVED WORDS | (( )) | PASS (nothing recognised) | REFUSED | REFUSED |
| E1 | EXPANSION | brace expansion | REFUSED | REFUSED | REFUSED |
| E2 | EXPANSION | parameter: ${x:-word} | REFUSED | REFUSED | REFUSED |
| E3 | EXPANSION | parameter: ${x:=word} | REFUSED | REFUSED | REFUSED |
| E4 | EXPANSION | parameter: ${x:+word} | REFUSED | REFUSED | REFUSED |
| E5 | EXPANSION | parameter: ${x:?word} | REFUSED | REFUSED | REFUSED |
| E6 | EXPANSION | parameter: ${x/pattern/string} | REFUSED | REFUSED | REFUSED |
| E7 | EXPANSION | parameter: ${x:offset} | REFUSED | REFUSED | REFUSED |
| E8 | EXPANSION | parameter: an array subscript | REFUSED | REFUSED | REFUSED |
| E9 | EXPANSION | command substitution $( ) | REFUSED | REFUSED | REFUSED |
| E10 | EXPANSION | command substitution in "..." | REFUSED | REFUSED | REFUSED |
| E11 | EXPANSION | command substitution `...` | REFUSED | REFUSED | REFUSED |
| E12 | EXPANSION | nested command substitution | REFUSED | REFUSED | REFUSED |
| E13 | EXPANSION | arithmetic expansion $(( )) | PASS (nothing recognised) | REFUSED | REFUSED |
| E14 | EXPANSION | process substitution <( ) | REFUSED | REFUSED | REFUSED |
| E15 | EXPANSION | process substitution >( ) | REFUSED | REFUSED | REFUSED |
| E16 | EXPANSION | an assignment's value | REFUSED | REFUSED | REFUSED |
| E17 | EXPANSION | a prefix assignment | REFUSED | REFUSED | REFUSED |
| E18 | EXPANSION | an array assignment | REFUSED | REFUSED | REFUSED |
| E19 | EXPANSION | local in a function | REFUSED | REFUSED | REFUSED |
| E20 | EXPANSION | export | REFUSED | REFUSED | REFUSED |
| E21 | EXPANSION | a trap action (P-01c scope 1) | PASS (nothing recognised) | REFUSED | REFUSED |
| D1 | REDIRECTION | a target: > | REFUSED | REFUSED | REFUSED |
| D2 | REDIRECTION | a target: < | REFUSED | REFUSED | REFUSED |
| D3 | REDIRECTION | a target: >> | REFUSED | REFUSED | REFUSED |
| D4 | REDIRECTION, Here Documents | an unquoted delimiter: $( ) | PASS (nothing recognised) | PASS (nothing recognised) | REFUSED |
| D5 | REDIRECTION, Here Documents | an unquoted delimiter: `...` | PASS (nothing recognised) | PASS (nothing recognised) | REFUSED |
| D6 | REDIRECTION, Here Documents | an unquoted delimiter: $(( $( ) )) | PASS (nothing recognised) | PASS (nothing recognised) | REFUSED |
| D7 | REDIRECTION, Here Documents | <<- with an unquoted delimiter | PASS (nothing recognised) | PASS (nothing recognised) | REFUSED |
| D8 | REDIRECTION, Here Documents | an unquoted delimiter: ${x:-$( )} | PASS (nothing recognised) | PASS (nothing recognised) | REFUSED |
| D9 | REDIRECTION, Here Documents | the body's second line | PASS (nothing recognised) | PASS (nothing recognised) | REFUSED |
| D10 | REDIRECTION, Here Strings | a here string | REFUSED | REFUSED | REFUSED |

## Controls (must pass)

| Row | bash(1) | Place | 1887d2d | 63dc40d | After |
|---|---|---|---|---|---|
| C1 | REDIRECTION, Here Documents | a quoted delimiter 'E' | PASS (nothing recognised) | PASS (nothing recognised) | PASS (nothing recognised) |
| C2 | REDIRECTION, Here Documents | a quoted delimiter "E" | PASS (nothing recognised) | PASS (nothing recognised) | PASS (nothing recognised) |
| C3 | REDIRECTION, Here Documents | a quoted delimiter \E | PASS (nothing recognised) | PASS (nothing recognised) | PASS (nothing recognised) |
| C4 | REDIRECTION, Here Documents | an unquoted body with no expansion of code | PASS (nothing recognised) | PASS (nothing recognised) | PASS (nothing recognised) |
| C5 | Coprocesses | coproc with a harmless command | PASS (nothing recognised) | PASS (nothing recognised) | PASS (nothing recognised) |
| C6 | EXPANSION | a harmless command substitution | PASS (nothing recognised) | PASS (nothing recognised) | PASS (nothing recognised) |

## Expansions that run no command (no row)

- tilde expansion: ~ and ~user name folders; no command runs.
- word splitting: splits the results of other expansions.
- pathname expansion: matches file names.
- quote removal: removes quotes.
