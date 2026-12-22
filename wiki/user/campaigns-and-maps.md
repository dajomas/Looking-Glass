# Campaigns and maps

A **campaign** is a set of battle maps, the players assigned to it, and the
campaign's play state: which map the players see and how much of each map is
revealed. Each campaign has one owner (its DM). The players of a campaign all
see the same map at the same time.

## The Campaigns page

The admin portal opens on **Campaigns**, which lists the campaigns you can
manage and a **New campaign** form (name and optional description). Superadmins
see every campaign; admins see their own. The page also links to the player
screen.

## The campaign page

Open a campaign to see:

- **Battle maps**: every map in play order, with buttons to open its editor,
  **Show** it to players, move it up or down, rename it, copy it, or delete it.
  **Blank viewer screen** shows the players the waiting screen. The map currently
  shown to players is marked.
- **Import map** forms (single and batch, see below).
- **Viewers**: the accounts assigned to the campaign. Add an existing user,
  remove one, or create a new viewer account and assign it in one step.
- **Viewer synchronization**: which player screens are connected and whether
  they show the current image ([The player screen](player-screen.md#synchronization-status)).
- **Map passage connections**: every cross-map passage endpoint, its direction,
  state and any broken links ([Map passages](map-passages.md)).
- **Settings**: campaign name, description and (for superadmins) owner;
  **Scrying Glass connection**; **Blank screen background**; **Duplicate
  campaign**; **Backup / Restore**; **Delete campaign**.
- Links to **Check campaign**, **Search campaign** and **Session checkpoints**
  ([Campaign tools](campaign-tools.md)).

Deleting a campaign requires typing its name and removes all its maps, notes,
checkpoints, saved wall sources and its background image.

## Scrying Glass connection

A campaign can be connected to one campaign in
[Scrying Glass](room-notes.md#scrying-glass-setup-lookup), the encounter
manager, so that rooms find their battle setups there.

1. In Scrying Glass, the owner of the campaign (or a superadmin) opens
   **Campaign Setup → Integration tokens (Looking Glass)**, gives the token a
   name, chooses **Read only** or **Read and write** (needed for features that
   create things in Scrying Glass), optionally an expiry, and presses **Create
   token**. Copy it: Scrying Glass shows it only once.
2. In Looking Glass, open **Settings → Scrying Glass connection** on the
   campaign page, choose the Scrying Glass server, paste the token and press
   **Connect**.

Looking Glass asks Scrying Glass which campaign the token belongs to and shows
it: name, ID, server, token name, permissions, expiry, and when the connection
was made and last checked. From then on the campaigns are linked by that ID, so
renaming either one does not break the link.

- **Test connection** checks the token again and shows the result.
- **Replace token** (the same form) connects with a new token, for example
  after rotating it in Scrying Glass.
- **Disconnect** deletes the stored token.

The token is stored encrypted on the server. It is never shown again, never sent
to a browser, and never copied into backups, campaign copies or checkpoints.
A restored backup or a campaign copy is therefore not connected: the section
shows which Scrying Glass campaign the original was linked to, and you connect
it with a new token. Restoring a backup into a campaign that is already
connected keeps its connection.

Messages from Scrying Glass, for example about a revoked or expired token, are
shown as Scrying Glass wrote them. Changing a campaign's owner in Scrying Glass
revokes its tokens; connect again with a token from the new owner.

The section is available to the campaign's DM and superadmins. Connecting needs
the server operator to allow the Scrying Glass address and to provide an
encryption key ([configuration](../technical/configuration.md#scrying_glass));
otherwise the section explains what is missing. A connection that stops
working (revoked or expired token, unreachable server) is shown in the section
and reported by [Check campaign](campaign-tools.md#readiness-check).

## Blank screen background

While no map is shown (after **Blank**, or before the first map), players see a
waiting screen. By default it shows the campaign name and "The Dungeon Master is
preparing the scene…". A campaign can have its own background image instead:

1. On the campaign page open **Settings → Blank screen background**.
2. Choose a PNG, JPEG or WebP image and press **Upload background** (or
   **Replace background**).

Connected player screens update straight away. The whole image is fitted inside
the screen on black, without cropping, and the campaign name and waiting text
are not shown over it. Players receive it scaled and encoded like a map image
(at most 4,096 pixels on the longest side by default). The panel shows a
preview of exactly that image; click it to open it full size.

**Remove background** returns to the default waiting screen. The image is part
of campaign backups and campaign copies, and the readiness check reports it if
its file is missing or unreadable.

## Importing a map

The single-map form takes:

- a map image (PNG, JPEG or WebP),
- optionally a wall file (Foundry VTT JSON or `.db`, or Universal VTT
  `.dd2vtt`, `.uvtt`, `.df2vtt`),
- optionally a name (the file name is used otherwise).

Every image is stored as a static RGB PNG (the first frame of an animated
image, rotated according to its orientation tag). The upload size and pixel
count are limited by the configuration (150 MB and 400 million pixels by
default).

A wall file uploaded with the map is also saved in the campaign's wall-source
library. If it holds one wall set, it is applied straight away; if it holds
several scenes, choose one later in the editor. See [Walls](walls.md).

After the import the fog editor opens with a message at the bottom of the map.
Upload forms show "Uploading and processing files… Please wait" and block
repeated submits while the server works.

### Importing several maps at once

**Import multiple maps and assign walls** accepts several images and several
wall files (including ZIP packs) in one go, or either kind alone. Map names
default to file names. Wall files are saved as sources first, then the images
are imported one by one. A progress line shows the current file and a summary
at the end. A failed file does not undo the successful ones; retry only the
failures.

Nothing is paired automatically by file name or order. The assignment table
then lists the new maps and the campaign's existing maps: pick a source, a
wall set and whether to auto-align for each map, and press **Apply selected
wall assignments**. One source or wall set can serve many maps. Your choices in
the table are remembered in the browser. Batch import needs JavaScript; the
single-map form does not.

## Showing a map to players

**Show** on the campaign page (or **Show to players** in the editor) makes a map
the campaign's active map. If the map has saved reveals from an earlier
session, you choose:

- **Restore saved reveals**: show the map as it was last shown,
- **Reset fog and show map**: discard the map's reveal history, restore door
  locks and secret discovery to their designed state, and show it fully fogged,
- **Cancel**: change nothing.

A map with no effective reveals is shown fully fogged without asking. Switching
maps from the editor's map dropdown applies the same choice. See
[Fog of war](fog-of-war.md#showing-maps-to-players).

## Replacing a map image

In the editor, **Replace image** (menu bar) uploads new artwork for the map. The
image dimensions, caches and player image update; walls, fog history and
notes stay. Check the wall alignment and the player preview afterwards. If the
map has [double-reveal](double-reveal.md) artwork, the replacement must have
the same pixel dimensions as the current image.

Passage endpoints keep their pixel positions: move any that end up in the
wrong place.

## Copying maps and campaigns

- **Duplicate map** (beside a map) adds a clean copy to the same campaign.
- **Duplicate campaign** (Settings) creates a clean copy owned by you.

A clean copy keeps the artwork (as separate files), alignment, walls, door and
portal design, passage endpoints, appearance settings, boundary settings,
free-hand areas, room names and notes, retained notes and the imported note library. A campaign
copy also keeps the map order, description, saved wall sources and the
blank screen background.

A copy starts fully fogged, with no reveal history, no runtime door or passage
state, no checkpoints and no active map. A campaign copy has no viewers.
Passages between copied maps are reconnected to the copies; a single-map copy
drops links to other maps. Copy names are 1 to 120 characters.

## Deleting a map

**Delete** removes the map, its walls, fog history, notes and passage
endpoints. Passages on other maps that pointed to it stay, marked as broken.
The artwork file is kept on disk until an operator collects retired artwork
([Operations](../technical/operations.md#retired-artwork)).
