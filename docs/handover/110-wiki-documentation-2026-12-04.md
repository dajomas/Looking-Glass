# Wiki: user and technical documentation (2026-12-04)

Requested 2026-12-04: create a `wiki/` directory with all user and technical
documentation. The README and the documentation describe how the tool works
now, with no references to changes. The `docs/` directory stays intact and
records keep being added there as before.

Record number 110 is used because 109 exists on `features/claude-battle-viewer`.

## Result

- `wiki/README.md`: index.
- `wiki/user/`: getting started, campaigns and maps, walls, wall editor, fog of
  war, doors and portals, map passages, room notes, double reveal, the player
  screen, campaign tools, controls reference, roles and permissions.
- `wiki/technical/`: deployment, configuration, operations, architecture, data
  model, security, HTTP API, file formats, testing.
- `README.md` rewritten: overview, quick start, CLI, links into the wiki,
  repository layout, tests. No change history.
- `e2e/README.md` links to the wiki testing page.

Sources: the existing `docs/` guides, checked against the code (configuration
defaults, CLI, routes, templates, schema, WebSocket close codes, bootstrap).
Corrections found while checking: `LG_SUPERADMIN_PASSWORD` does not force a
password change; the wall-set pack-image option has no UI; UVTT
`objects_line_of_sight` imports as ordinary walls.

## Directive

The wiki describes the current state. With every code change that alters
behaviour, the affected wiki pages are updated in the same commit, without
change history ("now", "added in", version notes). Change history belongs in
`docs/release-notes.md` and handover records.

## Verification

All relative links and anchors in `wiki/`, `README.md` and `e2e/README.md`
resolve (script check). Documentation only: no version change, `[skip ci]`.
