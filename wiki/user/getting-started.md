# Getting started

## Two portals

Looking Glass runs two web portals from one server process:

| Portal | Default address | Who uses it |
|---|---|---|
| Admin (DM) | `http://<host>:5000` | Superadmins and admins: prepare campaigns and run the fog |
| Viewer (players) | `http://<host>:5100` | Anyone assigned to a campaign: the player screen |

The player screen is usually a TV or monitor at the table, or each player's own
device. It shows a fogged image rendered by the server. The map artwork, the
walls and the DM's notes never leave the server, so nothing hidden can be found
by inspecting the browser.

The admin header shows the application name, its version number and a **DM**
badge; the viewer header shows a **Players** badge, and on the campaigns page
also the version number.

After an action, the admin shows its result at the top of the page: a green
message fades out after a few seconds, a red one stays until you close it with
**×**. Reloading the page does not show them again. An action with two sides,
such as a paired checkpoint, can show both: green for what worked, red for what
did not.

## First sign-in

On its first start with an empty database, Looking Glass creates a superadmin
account (named `superadmin` unless configured otherwise) and prints a generated
password in the server log; this account must choose a new password at the
first sign-in. If the environment variable `LG_SUPERADMIN_PASSWORD` is set at
that moment, that password is used instead and no change is forced.

See [Installation and deployment](../technical/deployment.md) for how to start
the server and find the log.

## Accounts

There are three roles. See [Roles and permissions](roles-and-permissions.md) for
the full table.

- **Superadmin** manages user accounts and can manage every campaign.
- **Admin** is a DM: creates campaigns and manages their own campaigns.
- **Viewer** is a player: watches the campaigns they are assigned to.

Superadmins create accounts on the **Users** page. Admins can create viewer
accounts from a campaign page (unless that is switched off in the
configuration). New accounts must change their password at the first sign-in;
after the change they continue to the page they were opening.

Every user can open **Account** to change their display name and password.
Changing the password signs out that user's other sessions.

## Preparing a game

1. Sign in to the admin portal and create a campaign on the **Campaigns** page.
2. Import one or more maps into the campaign. A map is an image, optionally with
   a Foundry VTT or Universal VTT wall file. See [Campaigns and maps](campaigns-and-maps.md)
   and [Walls](walls.md).
3. Open a map's fog editor. Check that the walls line up with the artwork and
   adjust the alignment if needed. Draw missing walls in the
   [wall editor](wall-editor.md).
4. Optionally name rooms and write DM notes ([Room notes](room-notes.md)),
   configure doors and portals ([Doors and portals](doors-and-portals.md)) and
   connect maps with passages ([Map passages](map-passages.md)).
5. Assign the players' accounts to the campaign on the campaign page.
6. Run **Check campaign** to catch problems before the session
   ([Campaign tools](campaign-tools.md)).

## Running a session

1. Players open the viewer portal and sign in. With one campaign they go
   straight to it; otherwise they pick one. Until the DM shows a map they see a
   waiting screen.
2. In the fog editor, open **Players** and press **Show to players**.
3. Click inside a room to reveal it. The player screen updates within a moment.
   See [Fog of war](fog-of-war.md).
4. Use door arrows, map passages and double-click zoom as the party explores.
5. Press **Blank** in the Players panel to show the waiting screen again, for
   example while changing walls.
6. Save a [session checkpoint](campaign-tools.md#session-checkpoints) at the end
   of the session.
