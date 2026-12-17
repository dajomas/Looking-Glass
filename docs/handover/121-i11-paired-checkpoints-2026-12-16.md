# I11: paired checkpoints, version 2.8.0 (2026-12-16)

## What

For a campaign connected with a read-and-write campaign token (I14):

- **Saving:** "Also save a Scrying Glass checkpoint of …" (ticked by default)
  creates a Scrying Glass checkpoint of the linked campaign with the session
  checkpoint's name and notes. The pairing is stored.
- **List:** paired checkpoints are marked "+ Scrying Glass · <setup>".
- **Preview:** shows the pairing and Scrying Glass's own preview (label,
  setup, monster and combatant counts, battle running) and offers "Also
  restore the paired Scrying Glass checkpoint" (ticked). The typed campaign
  name confirms both.
- **Outcomes:** each side reports on its own. Looking Glass saves or restores
  first; the Scrying Glass side is attempted afterwards, and its failure
  appears as an error next to the success message. Neither side is rolled
  back.

## How

- `services/scrying_glass_checkpoints.py`:
  - `create` sends label (≤120), note (≤1000) and a fresh UUID `request_id`.
    It is not derived from the checkpoint ID, because IDs can repeat after a
    database restore and Scrying Glass would then return an old checkpoint.
  - `preview` returns the preview, or None on 404 `checkpoint_not_found` or
    `exists: false`.
  - `restore` sends `{"confirm": true, "revision"}`; the revision is numeric
    when it looks numeric.
  - `explain` gives DM texts for `campaign_not_active`, `stale_revision`,
    `checkpoint_not_found` and other errors.
  - `pair`, `pair_of`, `pairs_of` handle storage.
- Migration 22: `scrying_glass_checkpoint_pairs` (checkpoint_id PK, cascade
  with `campaign_checkpoints`). It is not in backups, like checkpoints. The
  backup schema is 22 (normalisation accepts 15–22).
- `web/admin/session_checkpoints.py`:
  - `_sg_link` returns the token, or a problem text for read-only or broken
    connections.
  - The list passes `pairs`, `sg_connection` and `sg_problem`.
  - Create takes the form field `scrying_glass`. It commits the Looking Glass
    checkpoint, then calls Scrying Glass and stores the pair if the checkpoint
    still exists, logging at INFO.
  - The preview fetches Scrying Glass's preview after the DB connection
    closes. It refuses a pair whose linked Scrying Glass campaign changed.
  - Restore takes `scrying_glass` and `sg_revision`. After the Looking Glass
    restore and notify, it runs `sg_side` in a thread.
- `campaigns._back` can now carry both `ok` and `err` (the flash partial
  already showed both).
- Templates: a checkbox or read-only note on the save form, the pill on the
  list, a "Paired Scrying Glass checkpoint" card, and a hidden `sg_revision`
  plus checkbox on the restore form.

## Tests

- `test_scrying_glass_checkpoints.py`: create (body, bounds, fresh UUIDs,
  invalid answers), preview (counts, 404 variants), restore (numeric
  revision, stale), explain, pair storage and cascade.
- `test_scrying_glass_connection_web.py`: paired save, list, preview and
  restore; save without the box; not active (ok plus err, no pair);
  restoring an unpaired checkpoint; a stale revision; a cleaned-up
  checkpoint; a read-only token.

## Live test and follow-up (2.8.1)

Steps 1–3 passed (paired save, paired restore, not-active message). In step 4
(preview, change HP in Scrying Glass, restore) only Looking Glass was
restored. The result message had no Scrying Glass part, so the form was sent
without `scrying_glass`. That means the checkpoint opened was not paired
(step 3's checkpoint, whose pairing Scrying Glass refused, or a safety
checkpoint), and its preview had no Scrying Glass section, which was correct
but silent. 2.8.1 adds an explicit "no paired Scrying Glass checkpoint …
Looking Glass only" card on the preview when the campaign is connected
(`sg_connected`). Step 4 is to be repeated on a checkpoint marked "+ Scrying
Glass".

Step 4, repeated on a paired checkpoint, behaved as designed: Looking Glass
restored (green) and Scrying Glass refused the stale preview (red, "changed
after the preview"); the user's HP change remained.

## Flash messages (2.8.2)

The user noted that the red message does not go away. Flash messages come
from `?ok=`/`?err=`. `common.js` faded only `.flash-ok` (opacity, the space
stayed) and nothing removed `.flash-err`; the query kept them on reload.
Now `common.js` drops `ok`/`err` from the address with
`history.replaceState`, keeping other parameters and the fragment. It
removes faded success messages and adds a `.flash-close` × button to error
messages. `common.css` styles it. `base.html` uses `common.js?v=flash-1`
and `common.css?v=flash-1`. This was checked in Chromium (address cleaned,
ok gone after the fade, × removes the error). The e2e checks of `.flash-ok`
run right after the redirect, well inside the 4 s fade.

## Status

Built in 2.8.0, preview note in 2.8.1, flash messages in 2.8.2. Accepted by
the user on 2026-12-17:

- **Live tests:** steps 1–4 pass.
- **Messages:** red messages close with ×, green ones fade and the page moves
  up, and a refresh clears both.

I11 closed; with it all Scrying Glass integration items (I8–I15) are closed.

E2E run 20261217T175238Z (commit a4cb605): 58/60. Both failures were
`test_voluntary_password_change_stays_on_the_account_page` (Chromium,
Firefox), which expected `/account?ok=`; 2.8.2 removes that from the address
on purpose. 2.9.1 updates the journey: the flash text, then `/account$`, then
a reload with no `.flash`.
