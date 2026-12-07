# Roles and permissions

Roles are ordered: superadmin, then admin, then viewer.

| Action | Superadmin | Admin | Viewer |
|---|:-:|:-:|:-:|
| Sign in to the admin portal (5000) | ✔ | ✔ | ✘ |
| Sign in to the viewer portal (5100) | ✔ | ✔ | ✔ |
| Create, edit, disable and delete users; set roles; reset passwords | ✔ | ✘ | ✘ |
| Create campaigns | ✔ | ✔ | ✘ |
| Manage a campaign (maps, walls, fog, notes, passages, settings, tools, deletion) | all campaigns | own campaigns | ✘ |
| Transfer campaign ownership | ✔ | ✘ | ✘ |
| Assign and remove a campaign's viewers | all campaigns | own campaigns | ✘ |
| Create viewer accounts from a campaign page | ✔ | ✔ (when `security.admins_can_create_viewers` is on) | ✘ |
| Watch a campaign on the player screen | all campaigns | own and assigned campaigns | assigned campaigns |

Details:

- Any active user can be assigned to a campaign, so an admin can be a player in
  someone else's campaign.
- There is always at least one active superadmin. You cannot demote, disable or
  delete yourself.
- Changing a user's role, disabling the user or resetting their password ends
  all their sessions and closes their player screens. Removing a user from a
  campaign closes their screens for that campaign.
- Accounts created by an admin, and by default by a superadmin, must change
  their password at the first sign-in.
- A player who opens a campaign they are not assigned to gets "not found", so
  campaign numbers cannot be probed.
- Everything DM-only (notes, walls, passages, search, readiness, checkpoints,
  backups, alternate artwork, synchronization status) exists only on the admin
  portal and is checked against campaign management rights on every request.

See [Security](../technical/security.md) for sessions, CSRF protection and
login throttling.
