# Compressing instruction and memory files

Adapted from caveman's `caveman-compress` skill (Apache-2.0). caveman sends
the file to a model provider; SKELETON has you rewrite it in this session
and checks the result with caveman's own validator, so nothing leaves the
machine.

Use for prose files loaded on every turn: CLAUDE.md, AGENTS.md, GEMINI.md,
rules files, todo lists, preferences, project notes. Every token cut there is
saved on every future turn.

Do NOT compress: code, config (JSON, YAML, TOML), lockfiles, secrets files,
generated files, legal text, or a file the user did not name.

## Procedure

1. `python3 <skill>/scripts/compress_check.py backup FILE`
2. Rewrite FILE with the rules below. Edit in place.
3. `python3 <skill>/scripts/compress_check.py check FILE`
4. `INVALID`: fix exactly the listed items (put back the lost code, URL, path
   or number). Re-run check. Never re-compress from scratch.
5. Still invalid after 2 fixes: `restore` and report the error.
6. `VALID`: report the token change it printed.

## Remove

- Articles where meaning survives: a, an, the.
- Filler: just, really, basically, actually, simply, essentially, generally.
- Pleasantries: "sure", "of course", "happy to", "I'd recommend".
- Hedging: "it might be worth", "you could consider", "it would be good to".
- Wordy phrases: "in order to" → "to"; "make sure to" → "ensure";
  "the reason is because" → "because".
- Connective fluff: "however", "furthermore", "additionally".
- Repeated statements of the same rule.

## Preserve exactly (the validator checks these)

- Fenced and indented code blocks; inline `code`.
- URLs, links, file paths, commands, environment variables.
- Technical terms, library and API names, proper nouns.
- Dates, versions, numbers, units.
- Headings (same count and level), bullet structure.
- not/never/no/only/except, and every condition on a rule.

## Example

Before:
> Basically, you should really make sure to run `npm install` in order to
> install the dependencies before you start the dev server on port 8080.

After:
> Run `npm install` before starting the dev server on port 8080.
