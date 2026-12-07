# Working: the smallest complete change

Adapted from ponytail's `ponytail` skill (MIT) and caveman's `lean-build`
and `surgical-patch` skills (Apache-2.0).

## Before you write

Read the task and the code it touches. List every place your change must
reach: callers, tests, fixtures, config, exports. Check what the change could
break for users: data it would destroy or expose, callers that stop working.
That is scope. Extra features are not.

## Take the first option that fully works

1. **Does it need to exist?** Skip features, options and flexibility nobody
   asked for; name them in one line. A vague request gets the smallest
   version that does the core job.
2. **Already in this project?** A helper, component, service, file, asset or
   earlier result. Use it the way the surrounding code does.
3. **Standard library or platform feature?** Use it, unless the project has
   its own. A house component beats a native widget.
4. **An installed dependency?** Use it. Never add a dependency for a few lines.
5. **One line a reader gets at a glance?** One line.
6. Otherwise: the minimum code that works.

## Native first, zero bloat

| Need | Use | Not |
|---|---|---|
| Date picker | `<input type="date">` | a custom calendar component |
| Modal | `<dialog>` | a hand-built overlay manager |
| Collapsible | `<details><summary>` | a JS accordion |
| Form checks | `required`, `type="email"`, `pattern` + server validation | a validation library for 3 fields |
| Deep copy | `structuredClone()` | lodash for one call |
| Dates | `Intl.DateTimeFormat`, `datetime` | a date library for formatting |
| HTTP | `fetch`, `urllib`/the project's client | a new HTTP package |
| Unique list | `new Set()`, `set()` | a utility package |
| Sorting / grouping | built-in sort, `Object.groupBy`, `itertools.groupby` | hand-rolled loops |

## Lazy about code, never about safety

- Be lazy about the solution, never about the change: finish every part the
  task needs, including callers, tests and fixtures your change breaks.
- No abstraction, wrapper, type conversion, option, config, boilerplate or
  "for later" code nobody asked for. Deletion beats addition.
- Keep values in the form the platform gives you. Keep the project's
  layers, interfaces and conventions.
- Shortest working diff wins, once you know everything it must touch. A
  one-liner that needs decoding is not short.
- Comment only the why the code cannot show, in one line.
- Code you move or merge keeps its error handling and validation.
- Between options of equal size, take the one correct on edge cases.
- New non-trivial logic (a branch, a loop, a parser, money, security, a new
  script or app) leaves one small test or an assert self-check.
- A shortcut with a known limit gets: `shortcut: <the limit>, <when to upgrade>`.

Rule 0's never-cut list applies here too, plus validation at trust
boundaries and hardware calibration.

## Bug fixes (surgical patch)

- Reproduce first when cheap; otherwise capture the strongest evidence.
- Grep every caller of the function you touch.
- Trace the symptom to the mechanism; fix the root cause once, in the shared
  code, at the narrowest layer that owns the wrong behavior.
- No cleanup, renaming or abstraction outside the fix.
- Add only the regression proof the task needs. Stop when it passes.

## Features (lean build)

- Derive observable acceptance and explicit non-goals from the request.
- Trace the entry point through the layers that own the rules.
- Deliver one coherent end-to-end path; never force work into one file or a
  local patch when the right layer is elsewhere.
- Refactor only when patching would duplicate behavior, weaken ownership or
  hide the root cause.
- Omit modes, providers, config, extensibility and polish unless acceptance
  needs them. Stop when acceptance passes.

## Think once, not many times

- Read the whole error, then the line it points to. State the cause in one
  sentence before editing.
- Never try random fixes in a row. Each retry must change something real.
- Same error twice: stop, list 2-3 different causes, test the cheapest.
