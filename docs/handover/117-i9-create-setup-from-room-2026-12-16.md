# I9: create battle setup from room, version 2.4.0 (2026-12-16)

## What

In the map editor's room panel, a named room without a matching Scrying Glass
setup gets **Create battle setup in Scrying Glass** when the campaign is
connected (I14) with a token that has the `write` scope. It creates an empty
setup named after the room's slug in the linked campaign.

## How

- Client (`services/scrying_glass_connection.py`):
  - `_request(..., body=None)` sends a JSON POST when given a body (GET otherwise).
  - `create_setup(token, sg_campaign_id, name)` posts `{"name", "if_absent": true}`
    to `/api/integration/v1/campaigns/{id}/setups`; it validates `created` (bool)
    and `name` and returns `(created, name)`.
  - `writable(row)`: the stored scopes contain `write`.
- Routes (`web/admin/scrying_glass.py`):
  - `_room_name` is shared by `/check` and `/create-setup`: the point, area key
    and note revision must still match, as before.
  - `/check` adds `can_create` (writable connection, status `setup_not_found`,
    non-empty slug).
  - `POST /api/maps/{map}/scrying-glass/create-setup` (CSRF, campaign manager)
    sends Looking Glass's own `setup_slug` of the room name, so the result always
    matches. It refuses with 400 when there is no connection, a read-only token
    or no valid slug. It calls Scrying Glass outside the DB transaction and
    always forgets the campaign's setup cache. A `rejected` or `forbidden`
    answer is recorded on the connection (campaign page status). It logs the
    created or existing setup at INFO. The message warns if Scrying Glass
    returned a name that does not match the room.
- UI: button `#scrying-room-create` (hidden by default) in `map_editor.html`.
  `LGScryingGlassRoom.create()` guards against double clicks, clears its
  result cache, dispatches `lg-scrying-setups-changed` (room_notes.js refreshes
  the named-areas overlay when on) and re-checks. The match panel then shows a
  `.scrying-created` notice. List rooms reloads when opened. Asset versions are
  `scrying-create-1`.

## Tests

- `test_scrying_glass_connection.py`: POST shape and URL quoting, created and
  existing answers, invalid answers, a Scrying Glass 403 message with its code,
  GETs stay bodyless, `writable`.
- `test_scrying_glass_connection_web.py`: check, create, match, List rooms and
  the repeated click; CSRF, stale revision, another DM, read-only token, not
  connected; a failure is reported and recorded; the button is on the page.
- `test_scrying_glass_room.js`: button visibility, a single create on a
  double click, the event, the re-check and notice, error text, no button
  without `can_create`.

## Status

Built in 2.4.0, change feed in 2.5.0 (handover 118). Accepted by the user on
2026-12-16 after live tests against Scrying Glass; e2e for 2.4.0 passed 60/60.
I9 closed.
