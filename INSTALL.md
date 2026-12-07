# Install

## One command (recommended)

Unzip so the folder is named `skeleton`, then from your project folder:

```bash
python3 path/to/skeleton/scripts/install.py              # Claude Code (Mac / Linux)
python  path\to\skeleton\scripts\install.py              # Claude Code (Windows)
python3 path/to/skeleton/scripts/install.py --host agents  # Codex, OpenCode, Antigravity, other AGENTS.md hosts
```

For Claude Code it copies the skill to `.claude/skills/skeleton/`, merges the
hooks into `.claude/settings.json` (your other settings are kept; a backup is
written to `settings.json.bak-skeleton`), adds the `/skeleton` commands and the
always-on rules (`CLAUDE.md`), then runs the doctor. It picks the settings
file for your OS and probes the Python command; if `python3` or `python` is not
a working Python (on Windows it is often the Microsoft Store placeholder), it
writes the full path of a Python that works. No JSON editing. It must end with
`all checks OK`. Then restart Claude Code.

Run it again to update; old SKELETON hooks are replaced, nothing else changes.

## Check an install

```bash
python3 .claude/skills/skeleton/scripts/doctor.py       # Windows: python .claude\skills\skeleton\scripts\doctor.py
```

It checks the Python version, the skill files, the token budget, that the hook
interpreter really starts (not only that it is on PATH), that every hook
answers, the cache budget, permissions and secret-like content, and a live
compress → recover → SHA-256 round trip. `--fix` prunes an expired or
over-budget cache.

## Manual install (other tools)

| Tool | Skill folder | Always-on rule (optional) | Commands |
|---|---|---|---|
| Google Antigravity | `.agents/skills/skeleton/` (global: `~/.gemini/config/skills/skeleton/`) | `adapters/antigravity-rule.md` → `.agents/rules/skeleton.md` | Use the command text as a workflow, if your version supports workflows |
| Claude Code | `.claude/skills/skeleton/` (personal: `~/.claude/skills/skeleton/`) | `adapters/CLAUDE.md` → project root | `commands/claude/*.md` → `.claude/commands/` |
| Cursor | `.cursor/skills/skeleton/` | `adapters/skeleton.mdc` → `.cursor/rules/` | `commands/claude/*.md` → `.cursor/commands/` |
| VS Code Copilot | `.github/skills/skeleton/` | `adapters/copilot-instructions.md` → `.github/` | — |
| Codex / OpenCode / others | `.agents/skills/skeleton/` | `adapters/AGENTS.md` → project root | — |
| Gemini CLI | any folder | `adapters/GEMINI.md` → project root | `commands/gemini/*.toml` → `.gemini/commands/` |

You can delete `bench/` from an installed copy; it only measures the skill.
The installer leaves it out.

## Claude Code hooks

The hooks remember the reply level across sessions, handle
`/skeleton lite|standard|ultra|off|status`, and shrink long Bash output before
Claude reads it. Each shrunk block is stored first, framed with its recovery
ID, and marked as untrusted tool output.

Manual setup, if you do not use `install.py`: merge
`hooks/claude-settings.windows.json` (Windows, runs `python`) or
`hooks/claude-settings.json` (Mac / Linux, runs `python3`) into
`.claude/settings.json`, then run `hooks/check_install.py` from the project
folder until it prints `All SKELETON hooks work.` A hook that cannot start
fails silently inside Claude Code.

The settings use exec form (`command` plus `args`, no shell), so they work the
same under Git Bash, PowerShell, bash and zsh. For a personal install
(`~/.claude/skills/skeleton/`), replace `${CLAUDE_PROJECT_DIR}/.claude` in the
three `args` with the full path of your home `.claude` folder.

| Variable | Default | Effect |
|---|---|---|
| `SKELETON_MAX_LINES` / `SKELETON_MAX_CHARS` | 150 / 12000 | output longer than this is shrunk |
| `SKELETON_RAW=1` | off | turn shrinking off |
| `SKELETON_NO_STORE=1` | off | never store originals (so nothing piped is shrunk) |
| `SKELETON_PROTECT_RECENT` | 2 | an identical repeat of one of the last N shrunk outputs comes back in full |
| `SKELETON_CACHE_TTL_DAYS` / `_MAX_MB` / `_MAX_FILES` | 7 / 100 / 200 | cache lifecycle |

Add `# skeleton:raw` to one command to get its output unshrunk. State lives
in `.skeleton/` (git-ignored automatically).

## Check it works (developers)

```bash
cd skeleton/scripts && python3 test_squeeze.py && python3 test_properties.py && python3 tokens.py --budget
cd ../hooks && python3 test_hook.py
cd ../bench && python3 test_harness.py && python3 make_fixture.py --check
```

On Windows use `python` instead of `python3`. Needs Python 3.10 or newer.
Nothing to pip install; `tokens.py` uses `tiktoken` if it is installed,
otherwise an estimate it labels as such. CI runs all of this on Ubuntu,
Windows and macOS with Python 3.10 to 3.13.
