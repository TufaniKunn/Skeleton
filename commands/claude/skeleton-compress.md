---
description: "Compress a prose memory file (CLAUDE.md, AGENTS.md, notes), validated with backup"
argument-hint: "<file>"
---

Compress the prose file $ARGUMENTS to cut the tokens it costs on every turn, following the skeleton skill's references/compress.md. Refuse code, config, lockfiles, generated files, secrets files and legal text. No file named: ask for the path. Use python instead of python3 if python3 is not a working Python (common on Windows). Steps: 1) run 'python3 <skill folder>/scripts/compress_check.py backup $ARGUMENTS'; 2) rewrite the file in place: remove articles where meaning survives, filler, pleasantries, hedging, wordy phrases and repeats; keep exactly every code block, inline code, URL, path, command, env variable, technical term, proper noun, date, version, number, heading and bullet structure, and every not/never/no/only/except and condition; 3) run 'python3 <skill folder>/scripts/compress_check.py check $ARGUMENTS'; 4) INVALID: put back exactly the listed items and check again, never re-compress from scratch; still invalid after 2 fixes: run 'restore' and report; 5) VALID: report the token change it printed in one line.
