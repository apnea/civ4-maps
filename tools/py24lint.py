#!/usr/bin/env python
"""Lint map scripts for syntax the game's Python 2.4 cannot parse.

The syntax gate compiles with Python 2.7, which accepts 2.5+ syntax
the game's embedded 2.4 rejects - and one rejected map script loads as
nothing: no custom-option dropdown, bland default map. This lint scans
the source for the known 2.5+/2.6+/2.7-only constructs instead:

- conditional expressions  `x if c else y`        (2.5)
- `except E as name`                                        (2.6)
- `with` statements                                         (2.6)
- bytes literals b"..." and 0o octal literals               (2.6)
- dict/set comprehensions `{k: v for ...}`                  (2.7)
- non-ASCII characters (needs an encoding declaration in 2.4)

Heuristic by design: it reads lines, so it can false-positive on odd
formatting. Flag anything suspicious; never stay silent.
"""

import glob
import os
import re
import sys

TERNARY = re.compile(r"\sif\s.*\selse\s")
EXCEPT_AS = re.compile(r"\bexcept\b[^:#]*\bas\s+\w")
WITH = re.compile(r"^with\s")
DICTCOMP = re.compile(r"\{[^{}]*\bfor\b[^{}]*\}")
BYTES = re.compile(r"\bb(['\"])")
OCTAL = re.compile(r"\b0o[0-7]+")
NON_ASCII = re.compile(r"[^\x00-\x7F]")
DEBUGGER = re.compile(r"\bDEBUG\b")

SKIP_STARTS = ("if ", "if(", "elif ", "elif(", "else", "else:", "#")

def main():
    paths = sys.argv[1:]
    if not paths:
        # Container check mounts the maps at /maps; host runs use the
        # repo-relative directory.
        if os.path.isdir("/maps"):
            paths = sorted(glob.glob("/maps/*.py"))
        else:
            paths = sorted(glob.glob("maps/*.py"))
    bad = 0
    for path in paths:
        fh = open(path, "r")
        lines = fh.readlines()
        fh.close()
        for num, line in enumerate(lines, 1):
            stripped = line.strip()
            loc = "%s:%d" % (path, num)
            if NON_ASCII.search(line):
                print("%s: non-ASCII character (needs encoding header in 2.4)" % loc)
                bad += 1
            skip = False
            for start in SKIP_STARTS:
                if stripped.startswith(start):
                    skip = True
                    break
            if skip:
                continue
            if TERNARY.search(line):
                print("%s: conditional expression (2.5+): use if/else statements" % loc)
                bad += 1
            if EXCEPT_AS.search(line):
                print("%s: 'except ... as ...' (2.6+): use 'except E, name'" % loc)
                bad += 1
            if WITH.match(stripped):
                print("%s: 'with' statement (2.6+)" % loc)
                bad += 1
            if BYTES.search(line):
                print("%s: bytes literal b'...' (2.6+)" % loc)
                bad += 1
            if OCTAL.search(line):
                print("%s: 0o octal literal (2.6+): use 0NN octal" % loc)
                bad += 1
            if DICTCOMP.search(line):
                print("%s: possible dict/set comprehension (2.7+)" % loc)
                bad += 1
            if DEBUGGER.search(line):
                print("%s: DEBUG print left in map script" % loc)
                bad += 1
    if bad:
        print("py24lint: %d finding(s)" % bad)
        sys.exit(1)
    print("py24lint: clean")
    sys.exit(0)

main()
