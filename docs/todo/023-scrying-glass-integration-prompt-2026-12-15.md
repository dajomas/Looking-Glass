# Prompt for the Scrying Glass project: integration API for Looking Glass

Paste everything below the line into the Scrying Glass project.

---

## Goal

Add an **integration API** to Scrying Glass so that Looking Glass (my
fog-of-war tool, a separate application on its own server) can work with
Scrying Glass campaigns, connected **per campaign with a token**. Looking Glass will
use it for six features. The work
in this project is only the Scrying Glass side: the API, its authentication,
the token management UI, tests and documentation. Looking Glass is changed
separately.

Follow this repository's own instructions (`CLAUDE_INSTRUCTIONS.md`,
`PERPLEXITY_INSTRUCTIONS.md`, `HANDOVER.md`, `TODO.md`): branch, approval
before pushing, commit message format, handover records, wiki updates and
tests. Add this request to `TODO.md` first, read the code before designing,
and tell me before you start building if anything below conflicts with how
Scrying Glass works. In particular, tell me if it conflicts with the shared
active campaign, setup storage, checkpoints, the activity log or the
ownership rules.

## How Looking Glass uses Scrying Glass today

- Looking Glass has an optional, read-only lookup configured with one Scrying
  Glass account (username and password, an admin assigned to the campaign or a
  superadmin). It sends `POST /login` (form fields `username`, `password`),
  keeps the session cookie in memory for one fetch, and reads
  `GET /api/campaigns` (`Accept: application/json`). It never follows
  redirects, and it expects the 303 login `Location` to be `/` or `/users`.
- From that response it uses, per campaign, `id`, `name` and the list of setup
  names (`setups`). The catalog is cached for up to 60 seconds; failures back
  off for 30 seconds. Responses larger than 2 MiB are refused.
- Campaigns are matched by **exact display name** (after trimming spaces).
  Setups are matched to Looking Glass rooms by the room name converted with
  Scrying Glass's `setup_slug` rules (trim, lowercase, runs outside `a-z0-9`
  become `-`, strip edge hyphens, at most 80 characters, no trailing hyphen).
  A setup matches when its name equals that slug, or equals the slug followed by
  `-` and a non-empty suffix (`04-silent-room`, `04-silent-room-1-4`,
  `04-silent-room-reinforcements`).

**This must keep working unchanged.** Do not change `/login`,
`GET /api/campaigns` or the setup slug rules in a way that breaks it.

## Features Looking Glass will build on this API

1. **Per-campaign connection by token (links campaigns by ID).** The DM
   connects one Looking Glass campaign to one Scrying Glass campaign by pasting
   a **campaign token** created in Scrying Glass into the Looking Glass campaign
   settings. The token itself identifies the Scrying Glass campaign, so
   Looking Glass stores that campaign's stable ID (which survives renames) and
   no longer matches by name. Each campaign has its own connection: different
   DMs, different Scrying Glass owners and different permissions per campaign,
   with no shared account password on the Looking Glass server.
2. **Create setup from room.** A button in Looking Glass creates an **empty**
   battle setup with a given name in a given campaign.
3. **Monsters in the room panel.** Looking Glass shows, read-only, the monsters
   of the setups that match a room. For the setup that is loaded in the active
   campaign it shows live values, otherwise the saved values.
4. **Paired checkpoints.** When the DM saves a session checkpoint in Looking
   Glass, Looking Glass can also create a Scrying Glass checkpoint and keep its
   ID. When the DM restores the Looking Glass checkpoint, Looking Glass can
   preview and restore the paired Scrying Glass checkpoint as well.
5. **Cleared rooms.** Looking Glass marks a room as cleared when the latest
   battle of its setup ended with every hostile monster defeated.
6. **Encounter history per room.** Looking Glass lists the battles fought with
   a setup: start and end time, rounds, outcome and the foes defeated (with XP
   when known).

Two features were considered and rejected: loading a setup automatically when
Looking Glass reveals a room, and Looking Glass following the setup that is
loaded in Scrying Glass. Do not build anything for those.

## Requirements for the integration API

### General

- Put it under a versioned prefix on the Admin listener, for example
  `/api/integration/v1/`, and document it in the wiki's HTTP API page and in a
  new wiki page for the integration.
- It is used by a server, not a browser: JSON in and out, no HTML, no
  redirects, no dependence on cookies, CSRF or the browser origin check.
- Errors are JSON with a message and the right status: 400/422 invalid input,
  401 missing or invalid token, 403 not allowed, 404 unknown campaign or setup,
  409 conflict (for example a campaign that is not active), 429 rate limited.
  Looking Glass shows these messages to the DM, so make them understandable.
- Responses never contain credentials, token values, session data or player
  account details beyond what is listed below.
- Keep responses small (Looking Glass refuses anything over 2 MiB). Paginate
  history.
- No API call may change the **active campaign**, **load a setup**, start or
  end a battle, or change the Client Display or the statblock viewer, except
  checkpoint restore (see below), and only when explicitly requested.

### Authentication: campaign tokens

The connection is **per campaign**. A token belongs to exactly one Scrying
Glass campaign and gives access to that campaign only.

- The owner of a campaign creates its tokens in that campaign's settings (for
  example a **Connections** or **Integration tokens** section in Campaign
  Setup). Superadmins may list and revoke them but should not need to create
  them. Each token has a name (for example "Looking Glass – Thursday group"),
  scopes, an optional expiry, and is shown **exactly once** when it is created.
  Only a hash is stored.
- The section lists each token's name, scopes, creation time, creator, last use
  (time and remote address) and expiry, and can revoke it. A token can be
  replaced ("rotate") without changing the others.
- Requests carry the token as `Authorization: Bearer <token>`. Make the token
  format recognisable (for example a `sgc_` prefix) so it can be found by
  secret scanners, and long enough to be unguessable.
- Scopes: `read` (campaign, setups, monsters, history, events) and `write`
  (create setups, create and restore checkpoints). A read-only token gets 403
  on write calls.
- The token acts within its campaign with the rights of the campaign owner,
  but only through the integration API: it can never sign in to the Admin, the
  Client Display or the statblock viewer, see other campaigns, or manage users.
- A token stops working at once when it is revoked or expires, when its
  campaign is deleted, and when the campaign's owner is disabled or deleted.
  Decide and document what happens when the campaign is transferred to another
  owner; I would prefer that its tokens are revoked and the new owner creates
  new ones.
- Campaign tokens are never part of campaign bundles, backups exported for
  sharing, or campaign copies.
- Rate-limit failed authentication. Never log token values; log the token's
  name and ID.
- Tokens are sent over the network: document that HTTPS (or a trusted LAN)
  is required.

### Endpoints (proposal, adjust names to the code base)

Every path below contains `{campaign_id}`. A request whose `campaign_id` is
not the token's campaign answers 404, exactly as for a campaign that does not
exist, so a token cannot probe other campaigns.

1. `GET /api/integration/v1/whoami`: the API version, the token's name, scopes
   and expiry, and its campaign's `id` and `name`. Looking Glass calls it when
   the DM pastes a token, to learn which campaign the token connects to and to
   test the connection.
2. `GET /api/integration/v1/campaigns/{campaign_id}`: the token's campaign with
   `id` (stable, never reused, unchanged by renames), `name`, `active`
   (whether it is the server's active campaign), `active_setup` (the setup name
   loaded in the working encounter when active, else `null`), `battle_running`,
   a `revision` that changes when the campaign or its setup list changes, and
   `setups`: names, plus a stable setup identity if setups have one.
3. `POST /api/integration/v1/campaigns/{campaign_id}/setups` with
   `{"name": "...", "if_absent": true}` (write): create an **empty** saved setup,
   with no monsters and default display settings, using the normal slug rules.
   - Respond 201 with the stored name when it was created. When `if_absent` is
     true and a setup with that name exists, respond 200 with
     `"created": false` and do not overwrite it.
   - It must work when the campaign is **not** the active campaign, and must
     never touch the working encounter, the active campaign or the display.
   - If creating a setup normally requires the campaign to be active, explain
     the options before building.
4. `GET /api/integration/v1/campaigns/{campaign_id}/setups/{name}/monsters`
   (read): the monsters of a saved setup. Per monster: `id`, `name`, `species`,
   `ac`, `hp`, `max_hp`, `temp_hp`, `alive` / `defeated`, `ally` (true for allied
   monsters), and whether it has a statblock.
   - When this setup is the one loaded in the active campaign, return the live
     tracker values and `"live": true`; otherwise the saved values and
     `"live": false`.
   - Characters (the party) are not needed. Never include hidden player-facing
     flags as if they were player data: this is GM-only data for the DM.
5. Checkpoints (write):
   - `POST /api/integration/v1/campaigns/{campaign_id}/checkpoints` with
     `{"label": "...", "note": "...", "request_id": "<uuid>"}`: create a
     checkpoint of the working encounter, exactly like the existing checkpoint
     feature. Only allowed when the campaign is the active one; otherwise 409
     with a clear message.
     - Idempotent by `request_id`: a retry returns the same checkpoint.
     - Respond with `checkpoint_id`, `created_at`, `setup` and
       `battle_running`.
   - `GET /api/integration/v1/campaigns/{campaign_id}/checkpoints/{checkpoint_id}`:
     whether it still exists, plus the preview data and revision that the
     existing restore flow needs.
   - `POST /api/integration/v1/campaigns/{campaign_id}/checkpoints/{checkpoint_id}/restore`
     with `{"confirm": true, "revision": ...}`: restore it with the same rules,
     checks and side effects as the Admin restore. Only for the active campaign.
     A stale revision gives 409.
   - Make sure checkpoints created this way appear in the normal Admin
     checkpoint list, labelled as created by Looking Glass (or by the token
     name), and are cleaned up like other checkpoints.
6. Battle history (read):
   `GET /api/integration/v1/campaigns/{campaign_id}/battles?setup=<name>&limit=&cursor=`
   returns battles, newest first. Per battle:
   - `battle_id` (stable) and the `setup` name at the time,
   - `started_at`, `ended_at` (or `null` while running) and `rounds`,
   - `outcome`: `"cleared"` when it ended with every hostile (non-ally) monster
     that took part defeated, `"ended"` when it ended otherwise, `"running"`
     while it runs,
   - `foes`: name, species, defeated or not, and XP if known.

   Build this from the activity log's `battle-start` / `battle-end` entries and
   the existing foes-defeated and insights data. Document exactly how
   "defeated" and "cleared" are decided, including monsters that left the
   battle, allies, and battles that were undone or reset.
   - Handle missing or cleared activity logs gracefully: say so in the
     response instead of inventing data.
   - Handle setups that were renamed, by reporting the name at battle time
     and, if available, the current name.
7. Event feed (read):
   `GET /api/integration/v1/campaigns/{campaign_id}/events?after=<cursor>`
   returns events after a cursor, oldest first, with a `next` cursor. Looking
   Glass polls it, about every 15 seconds while a DM has that campaign open, so
   it needs no inbound connection.
   - Events: `battle-started`, `battle-ended` (with `battle_id`, `setup` and
     `outcome`), `setup-created`, `setup-renamed` (old and new name),
     `setup-deleted`, `campaign-renamed` and `checkpoint-restored`.
   - A cursor that is too old answers 410, so Looking Glass knows to resync
     through the history endpoint.
   - Keep events for a bounded time or count, and document the limits.

### Compatibility, data and safety

- Use database migrations for any new tables (campaign tokens, events,
  checkpoint request IDs); include them in backups and campaign bundles only
  where that makes sense. Tokens must **not** travel in campaign bundles.
- Existing behaviour must not change for users who never create a token.
- Concurrency: the API runs alongside the Admin UI and its WebSockets. Use the
  same locks and revision checks as the Admin routes, so an integration call
  can never corrupt or silently overwrite a battle in progress.
- When a setup is created or a checkpoint is restored through the API, connected
  Admin pages update as they do after the equivalent action in the UI.
- Log integration actions in the server log with the token name (never its
  value). Add them to the activity log only if that fits its purpose.

## Tests and documentation

- Unit and HTTP tests for every endpoint, including:
  - authentication failures, revoked and expired tokens, disabled or deleted
    owners, deleted and transferred campaigns,
  - a token of campaign A used on campaign B (404, nothing revealed), scope
    checks, and proof that a token cannot sign in to any web page,
  - inactive campaigns (409), idempotent retries, stale revisions,
  - `if_absent`, rename and delete events, cursor expiry,
  - the "cleared" rules (allies, fled monsters, undo, reset),
  - response size limits,
  - proof that no read call changes the active campaign, the working
    encounter or the display.
- A test that the existing `POST /login` + `GET /api/campaigns` flow used by
  Looking Glass still works unchanged.
- End-to-end journeys for creating, using, rotating and revoking a campaign
  token in the UI, if this repository has an e2e suite.
- Wiki: the integration page (connecting a campaign, scopes, security, every
  endpoint with examples), HTTP API page, campaign setup documentation. Release notes and
  version as this repository requires.

## When you are done

Give me:
- a short summary for the Looking Glass side: base path, the campaign token
  format and how a DM creates one, authentication header, every endpoint with one example request and response, error codes,
  limits, polling advice and the exact "cleared" definition,
- anything you decided differently from this prompt, and why.

I will hand that summary to the Looking Glass project.
