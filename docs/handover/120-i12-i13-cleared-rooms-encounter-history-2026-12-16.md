# I12 and I13: cleared rooms and encounter history, version 2.7.0 (2026-12-16)

## What

For a campaign connected with a campaign token (I14), from Scrying Glass's
battle history (`GET /api/integration/v1/campaigns/{id}/battles`):

- **I12, cleared rooms:** when a room's latest battle ended `cleared`, the
  room panel shows **✓ Cleared**, the room is grey in the named-areas overlay
  (grey wins over blue) and List rooms says "cleared". The DM can remove the
  marker for that battle or show it again; a newer cleared battle marks the
  room again. The panel shows "Battle in progress" while the latest battle
  runs.
- **I13, encounter history:** the room panel lists the newest 20 battles of
  the room's setups (outcome, start and end, rounds, defeated foes with XP,
  "estimated"). The export with Scrying Glass details adds an "Encounter
  history" section for rooms that saw battles.

## Decisions (TODO 022 open questions closed)

- The event feed is polled about every 15 s only while a DM editor of a
  token-connected campaign is open (since 2.5.0).
- Cleared state is derived live (cached). Only the DM's removal of a marker is
  stored: migration 21, table `scrying_glass_cleared_dismissals`
  (campaign_id, room_slug) → battle_id, who and when. It is keyed by setup
  slug, not area, because battles match rooms by name and wall edits must not
  orphan it. It is not in backups or copies; restoring shows the marker again.
  The backup schema is 21 (normalisation accepts 15–21; nothing to convert).

## How

- `services/scrying_glass_history.py`:
  - `parse_battles`: the battle id is required and the outcome comes from
    `OUTCOMES` or becomes `unknown`. Times and texts are bounded. Foes: at
    most 200, with name, species, state, defeated and xp. Notes are a string
    or a list, at most 5.
  - `campaign_battles` (limit 50, cursor) and `fetch_history`: up to 4 pages,
    newest first, without duplicates; `complete` is false when more remain.
  - `HistoryCache`/`history`: 60 s, failures 15 s, 64 entries; it fetches
    outside its lock. `sgc.forget_campaign` also forgets it (lazy import).
  - `matches`/`room_battles` use the setup lookup rule (slug, or slug plus
    `-` and a suffix) on `current_setup` or `setup`. `room_state` returns
    battles, latest id, cleared, dismissed and running.
  - `linked` (DB only), `history_for` (network; a failure gives None, so
    markers hide), `cleared_names`; `dismissals`, `dismiss`, `undismiss`.
- Change feed: `SETUP_EVENTS` now also includes battle-started, battle-ended,
  history-changed and checkpoint-restored. These forget the caches and bump
  the version, so the panel, overlay and List rooms reload.
- Routes:
  - `POST /api/maps/{map}/scrying-glass/history` (room re-check) returns the
    state and battles, or `enabled: false`, or `error`.
  - `POST /api/maps/{map}/scrying-glass/cleared` (`battle_id`, `show`)
    requires that the battle is still the room's latest and is cleared or
    dismissed, otherwise 400. It logs at INFO.
  - `room-name-overlay` passes `cleared_names` to
    `room_notes.name_status_png`, which now returns
    `(png, named, unnamed, battle, cleared)` with `battle` counting blue only.
    The JSON gains `cleared`.
  - `room-list` rooms gain `cleared`, only for a campaign-token connection
    (the first CI run caught this: an exact-match test of the response
    without a connection).
  - The POST export adds `room_overview.history_section` (UTC times).
- UI:
  - `LGScryingGlassRoom.loadHistory` runs after every check, for matched rooms
    and others. `renderHistory` uses text nodes only and draws into
    `#scrying-room-history`. `setCleared` posts, then dispatches
    `lg-scrying-setups-changed`.
  - The legend has "Grey: cleared (n)"; green is named − blue − grey.
  - List rooms shows "· cleared".
  - The export checkbox reads "Export with Scrying Glass details (monsters,
    battles)".
  - Asset versions are `scrying-history-1`.

## Tests

- `test_scrying_glass_history.py`: parsing, URL, pages and the limit, the
  cache, forget, matching (renamed and suffixed setups), cleared and dismissed
  state, `cleared_names`, the feed events.
- `test_room_name_overlay.py`: grey and its priority, the 5-tuple.
- `test_scrying_glass_connection_web.py`: history, the overlay and List rooms
  flags, one cached fetch, remove, show, a stale battle (400), a newer cleared
  battle, not connected, a failure hiding markers, the export section.
- `test_scrying_glass_room.js`: badge and buttons, history lines (UTC),
  shortened, incomplete and notes, running, none, error, a failed marker
  request.
- `test_room_overview.js`, `test_room_name_overlay_battle.js`: the cleared
  cell and the legend.

## Follow-ups

- 2.7.1: the export checkbox label ("Export with Scrying Glass details
  (monsters, battles)") was wider than the room panel because `label.check`
  does not wrap (user screenshot). It is now "Include monsters and battles
  from Scrying Glass", with class `room-export-option` and wrapping rules in
  `scrying_glass.css` (`scrying-history-2`). It was checked in a 300 px panel.
- CI run 49895059244: all code jobs green. The Recovery job's container build
  failed twice (also on a re-run) because Docker Hub answered the anonymous
  base-image token request with 401 "incorrect username or password". That is
  external; the same build passed at 19:53.

## Status

Built in 2.7.0, label in 2.7.1. Accepted by the user on 2026-12-16:

- **Live tests:** all four passed (cleared marker, not cleared or in
  progress, remove and show the marker, history and export).
- **Label:** the 2.7.1 label fits the panel.

I12 and I13 closed. CI run 49897421636 for 2.7.1: the code jobs are green; the
Recovery container build is still blocked by Docker Hub, now with 429 "too
many failed login attempts for username" (the runner's own stored login; the
workflow does not log in).

## CI follow-up (2.7.2)

At the user's request, `python/looking_glass_test_container.py` now runs
`build` and `pull` (`REGISTRY_COMMANDS`) with `Engine.anonymous_env`: a
temporary empty `DOCKER_CONFIG` (`config.json` `{}`) or, for Podman, an
empty `REGISTRY_AUTH_FILE` (`{"auths": {}}`). The rest of the environment
is inherited, and other commands are unchanged. Test:
`test_registry_commands_run_without_stored_logins`. The wiki testing page
notes it.
