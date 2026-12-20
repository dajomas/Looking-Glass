# I17: restore a backup as a new campaign, version 3.3.0 (2026-12-20)

## Request

The user wanted a restore button on the Campaigns page (where campaigns are
selected or created) that loads a backup into a brand-new campaign. Before
this, a backup could only replace an existing campaign (inspect, then confirm
by typing its name).

This came up while restoring "The amazing maze" (30 MB) failed with nginx's
"413 Request Entity Too Large". That was the user's reverse proxy
(`client_max_body_size`); port 5000 directly worked. The user was pointed to
the setting already shown on the wiki's deployment page.

## How

- `POST /campaigns/restore` (`web/admin/campaigns.py`, `restore_as_new_campaign`):
  - It takes CSRF, `rbac.can_create_campaign` (admin and up), multipart
    `backup` and an optional `name` (at most 120 characters).
  - In one `BEGIN IMMEDIATE`, it creates a campaign owned by the user, then
    runs the existing `campaign_backup.restore_campaign`, which does all
    validation, name and description, maps, background and the Scrying Glass
    hint.
  - Name: the typed name with whitespace collapsed; otherwise the backup's
    name, plus " (restored)" when another campaign has that name.
  - It runs a foreign key check.
  - On failure: rollback, delete `created_files`, then a redirect to `/` with
    `failure_reason` and "No campaign was created".
  - On success it logs at INFO and redirects to the new campaign. The ok
    message mentions players and Scrying Glass.
  - No preview, typed confirmation or recovery backup is needed, because
    nothing existing is replaced. Viewers and tokens are not in backups. No
    notify, because the new campaign has no viewers.
- `web_html/admin/dashboard.html`: the New campaign card gains "Restore a
  backup as a new campaign" (file, optional name, button).

## Tests

`test_restore_new_campaign_web.py` (CI):

- a new campaign with the source's maps, the " (restored)" suffix, the user as
  owner, no viewers and the source untouched
- a typed name
- refusals: CSRF, a player (403), a broken ZIP and a missing image, each
  creating no campaign

## Status

Built in 3.3.0 (CI run 50610206438 green). Accepted by the user on
2026-12-20: restoring "The amazing maze" as a new campaign works as intended.
I17 closed.
