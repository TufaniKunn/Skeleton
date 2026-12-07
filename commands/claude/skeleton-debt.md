---
description: "List every shortcut: comment as a debt ledger"
argument-hint: "[marker word]"
---

Harvest every 'shortcut:' comment (and older 'ponytail:' ones) in this repository into a debt ledger so deferrals do not rot. If the user names their own marker word ($ARGUMENTS), grep for that instead. Use: git grep -nE '(#|//|/[*]|--) ?(shortcut|ponytail):' (skip .git and ignored files; outside git use grep -rnE with the same pattern and exclude node_modules, dist, build). Skip hits that are not a deferral, such as a keyboard-shortcut note. One row per marker, grouped by file: '<file>:<line>: <what was simplified>. limit: <the limit named>. upgrade: <the trigger to revisit>.' Tag any marker without an upgrade trigger as no-trigger. End with the marker count and how many lack a trigger. None found: 'No shortcut debt.' Report only, change nothing.
