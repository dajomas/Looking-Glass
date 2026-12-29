# SPEC-001: Portals, accounts and roles

Looking Glass runs two web portals from one server process: the admin portal
for DMs (default port 5000) and the viewer portal for players (default port
5100). Players only ever receive a fogged image rendered by the server.

## Behaviour

- The admin portal is for superadmins and admins; the viewer portal is for
  anyone assigned to a campaign. Map artwork, walls and DM notes never leave
  the server.
- The admin header shows the application name, version and a **DM** badge; the
  viewer header shows a **Players** badge (and the version on its campaigns page).
- Action results show at the top of the admin page: green messages fade after a
  few seconds, red ones stay until closed; a reload does not show them again.
- First start with an empty database creates a superadmin (`superadmin` unless
  configured) with a generated password in the server log, to be changed at the
  first sign-in; `LG_SUPERADMIN_PASSWORD` sets it instead, without a forced change.
- Three roles, ordered: **superadmin** (manages users and every campaign),
  **admin** (a DM: creates and manages own campaigns), **viewer** (a player:
  watches assigned campaigns).
- Superadmins create accounts on the Users page; admins can create viewer
  accounts from a campaign page when `security.admins_can_create_viewers` is on.
  New accounts change their password at the first sign-in, then continue to the
  page they were opening.
- Every user can change their display name and password (**Account**); a password
  change signs out that user's other sessions.
- Any active user can be assigned to a campaign, so an admin can play in someone
  else's campaign. There is always at least one active superadmin; nobody can
  demote, disable or delete themselves.
- Changing a user's role, disabling them or resetting their password ends all
  their sessions and closes their player screens; removing a user from a
  campaign closes their screens for that campaign.
- A player opening a campaign they are not assigned to gets "not found", so
  campaign numbers cannot be probed.
- Everything DM-only (notes, walls, passages, search, readiness, checkpoints,
  backups, alternate artwork, synchronization status) exists only on the admin
  portal and is checked against campaign management rights on every request.

## Permissions

| Action | Superadmin | Admin | Viewer |
|---|:-:|:-:|:-:|
| Sign in to the admin portal | yes | yes | no |
| Sign in to the viewer portal | yes | yes | yes |
| Manage users, roles and passwords | yes | no | no |
| Create campaigns | yes | yes | no |
| Manage a campaign | all | own | no |
| Transfer campaign ownership | yes | no | no |
| Assign a campaign's viewers | all | own | no |
| Create viewer accounts from a campaign | yes | when allowed | no |
| Watch a campaign | all | own and assigned | assigned |

## Sources

- [Getting started](../../wiki/user/getting-started.md)
- [Roles and permissions](../../wiki/user/roles-and-permissions.md)
- [Security](../../wiki/technical/security.md) (sessions, CSRF, sign-in throttling): see [SPEC-019](019-security.md)
- [docs/rbac.md](../rbac.md)
