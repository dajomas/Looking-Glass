# Scrying Glass integration API v1 (received 2026-12-15)

Summary received from the Scrying Glass project on 2026-12-15, in answer to
[the prompt](023-scrying-glass-integration-prompt-2026-12-15.md). This is the
contract the Looking Glass items I8–I14 build on.

## Connection

- Base path `/api/integration/v1` on the Scrying Glass **Admin** listener
  (default port 3000). HTTPS or a trusted LAN.
- Tokens: the campaign owner (or a superadmin) opens **Campaign Setup →
  Integration tokens (Looking Glass)**, names the token, chooses **Read only** or
  **Read and write**, optionally an expiry, and presses **Create token**. Shown
  once.
- Format `sgc_` + 43 URL-safe characters. Header `Authorization: Bearer sgc_…`.
  JSON only; no cookies, no redirects.

## Endpoints

| Call | Response (abridged) |
|---|---|
| `GET /whoami` | `{"api_version": "v1", "token": {"id", "name", "scopes": ["read", "write"], "expires_at": null}, "campaign": {"id": "2", "name": …}}` |
| `GET /campaigns/{id}` | `{"id", "name", "active", "active_setup", "battle_running", "revision" (opaque string), "setups": [{"id", "name"}]}` |
| `POST /campaigns/{id}/setups` (write) | `{"name": "04 Silent Room", "if_absent": true}` → 201 `{"created": true, "name": "04-silent-room", "id", "campaign_id"}`, or 200 `"created": false` |
| `GET /campaigns/{id}/setups/{name}/monsters` | `{"live": bool, "monsters": [{"id", "name", "species", "ac", "hp", "max_hp", "temp_hp", "state", "alive", "defeated", "ally", "in_battle", "has_statblock"}], "truncated": bool}` |
| `POST /campaigns/{id}/checkpoints` (write, active campaign only) | `{"label", "note", "request_id"}` → 201 `{"checkpoint_id", "created_at", "setup", "battle_running", …}`; same `request_id` → 200, same checkpoint |
| `GET /campaigns/{id}/checkpoints/{cp}` | `{"exists": true, "label", "setup", "monsters", "combatants", "revision" (number), …}`; cleaned up → 404 `checkpoint_not_found` |
| `POST /campaigns/{id}/checkpoints/{cp}/restore` (write) | `{"confirm": true, "revision"}` → `{"restored": true, "checkpoint_id", …}` |
| `GET /campaigns/{id}/battles?setup=&limit=&cursor=` | `{"battles": [{"battle_id", "setup", "current_setup", "started_at", "ended_at", "rounds", "outcome", "estimated", "foes": [{"name", "species", "state", "defeated", "xp"}]}], "next", "notes"}` |
| `GET /campaigns/{id}/events?after=` | `{"events": [{"cursor", "type", …}], "next", "more"}` |

Event types: `battle-started`, `battle-ended`, `setup-created`, `setup-renamed`,
`setup-deleted`, `campaign-renamed`, `checkpoint-restored`, `history-changed`.

## Errors

JSON `{"error": code, "message": text}`; the message is written for the DM.

| Status | Meaning |
|---|---|
| 400 | Body is not JSON; bad cursor or limit |
| 401 | No token; unknown, revoked or expired token; creator lost access |
| 403 | Read-only token on a write call |
| 404 | Unknown campaign, setup or checkpoint; any other campaign than the token's own answers the same |
| 409 | `campaign_not_active` (checkpoints), `setup_exists`, `stale_revision` |
| 410 | `cursor_expired` |
| 413 | Body over 16 KiB |
| 422 | Invalid fields |
| 429 | Rate limited (failed sign-ins: 10 per minute per address) |

## Limits

- Battle history: up to 50 per page (default 20).
- Events: up to 200 per page; 1,000 kept per campaign, at most 30 days.
- Monster lists: at most 2,000. Tokens: at most 20 per campaign.
- Checkpoints: 50 newest kept per campaign, including an automatic one at every
  battle start, so a paired checkpoint can disappear (404).
- Restore: preview right before restoring; the revision changes with almost
  every tracker action.

## Polling

1. Call `events` without `after`: no events, only the current cursor.
2. Load the campaign and the battle history.
3. Poll about every 15 s with `after=<next>`; when `more` is true, poll again at once.
4. On 410, or after `history-changed`, `setup-deleted` or `checkpoint-restored`,
   reload the history.

## "Cleared"

At least one foe took part, and every foe still hostile at the end is defeated
(dead) or captured.

- Turned foes (set as an ally during the battle) count as overcome.
- Fled, left (taken out without an answer) and standing foes make the outcome
  `ended`.
- A monster that was an ally all along is not a foe.
- Other outcomes: `interrupted` (Reset all during a battle, or a new start while
  one was open) and `running`.
- Undoing Battle end reopens the battle; undoing Battle start removes it.

## Differences from the prompt

- Captured, Fled and Turned states exist; captured and turned foes earn XP in
  Campaign insights.
- Owner change revokes all of the campaign's tokens. A superadmin's tokens keep
  working even if the campaign's owner is deleted.
- A cleaned-up checkpoint gives 404 `checkpoint_not_found`, not `"exists": false`.
- The campaign revision is an opaque string.
- `events` without `after` returns the current cursor, not the kept history.
- Battles from before the update are derived from the activity log and marked
  `"estimated": true`.
- The new tables are created on first use; Scrying Glass's schema version does
  not change.
- Failed-authentication limit configurable with
  `security.integration_failure_limit`.

## Display names (SG-TODO-046, received 2026-12-17)

A battle setup has two names:

- **Setup name** (`name`): the identifier. It is the typed name trimmed and
  lowercased, with every run of characters other than a–z and 0–9 replaced by
  one `-`, leading and trailing `-` removed, and cut to 80 characters with no
  trailing `-` (the unchanged `setup_slug` rule). It is unique within a
  campaign, used in URLs and for matching.
- **Display name** (`display_name`): the name as typed, with whitespace runs
  collapsed, at most 100 characters. It equals `name` when there is no typed
  name.

New fields:

| Where | New field |
|---|---|
| `GET /campaigns/{id}` | each `setups` item `{"id", "name", "display_name"}` |
| `POST /campaigns/{id}/setups` | answer has `display_name`; the sent name becomes a new setup's display name; 422 for a name without letters or digits |
| `GET .../setups/{name}/monsters` | `setup_display_name` |
| `GET .../battles` | `current_setup_display_name` per battle |
| Old `GET /api/campaigns` (session) | per campaign `setup_display_names`: {setup name: display name}, only where they differ |

`active_setup`, battle `setup`/`current_setup`, event names and the `{name}`
path segment are setup names. A rename to another spelling of the same setup
name changes only the display name. That sends no `setup-renamed` event, but
it does change the campaign revision.

Looking Glass (2.9.0): matching stays on setup names; display names are only
shown (with a fallback to the setup name); create from room sends the room's
own name.
