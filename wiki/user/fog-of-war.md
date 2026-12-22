# Fog of war

The fog editor is the admin page of a map. A menu bar runs across the top, the
map fills the space below it, and the right panel holds
[room notes](room-notes.md).

## Areas

Looking Glass divides the map into areas using the walls (see [Walls](walls.md)).
A click reveals or hides one whole area. The walls around a revealed area are
revealed with it, so players see the room's edges. Each wall is shown only on
the side of the room it belongs to: a revealed room does not expose a sliver of
the hidden room behind a shared wall or doorway.

## Revealing and hiding

In the **Fog** panel choose a mode:

- **Reveal area** (shortcut R): a left click reveals the area under the pointer.
- **Hide area** (shortcut H): a left click hides it.

A stationary right-click does the opposite of the selected mode for that one
click, without changing the mode. Right-drag pans instead.

A single left click waits 400 ms before it acts, so that a double-click can be
recognised: a double-click on a revealed area zooms the player screens to it
instead ([The player screen](player-screen.md#dm-controlled-zoom)). Right-clicks
act immediately.

Clicking an already revealed room in Reveal mode does not change the fog; it
selects the room so its notes show in the right panel.

Other fog controls:

| Control | Effect |
|---|---|
| **Undo** (Ctrl+Z) | Undoes the last fog action (reveal, hide, Reveal all, Reset, or one [eraser stroke](#free-hand-areas)) |
| **Reveal all** | Reveals the whole map |
| **Reset** | Hides the whole map (asks for confirmation; can be undone) |
| **Fog opacity (DM view)** | How dark the fog looks to you; players always get opaque fog |
| **Player preview (opaque fog)** | Shows your view with fully opaque fog |

If a click reveals more than 60% of the map (configurable), a warning suggests
that a wall has a gap. Press Ctrl+Z and fix the walls.

The fog is stored as the list of actions you took (each reveal or hide is a
point), not as a picture. That is why Undo is simple and why fog follows the
rooms when walls are aligned or edited: the actions are replayed against the
current walls. It also means that merging two rooms by changing walls can
reveal more than before.

Fog actions on a map that is not shown to players are saved for that map; the
editor shows a warning that the players do not see it.

## Free-hand areas

Some places are better uncovered bit by bit than room by room: a cave, a
forest, a wide hall. Make such an area a **free-hand area**: it keeps
old-fashioned fog that you rub away with the mouse. The **Eraser** menu, right
of **Fog**, holds its options:

| Control | Effect |
|---|---|
| **Mark areas** | While on, a click on an area makes it a free-hand area, and a click on a free-hand area makes it an ordinary area again. **Done marking** ends it |
| **Erase fog** / **Paint fog back** | The brush for a left drag. A right drag uses the other one |
| **Circle** / **Square** | The eraser's shape |
| **Eraser size** | Its width, 4 to 400 map pixels |
| **Uncover entire area** | Uncovers the whole free-hand area the active party is in (one Undo step); unavailable while the party is not in one |
| **Cover current area** | Covers the whole free-hand area the active party is in again (one Undo step); unavailable while the party is not in one |
| **Cover free-hand areas again** | Paints fog over all free-hand areas (one Undo step) |

The Eraser panel opens by itself when a party enters a free-hand area, and
closes by itself when every party on the map has left the free-hand areas (not
while **Mark areas** is on). You can still open and close it yourself in
between.

The eraser works while the Eraser panel is open:

- Free-hand areas are hatched (cyan) on your map, and the eraser outline
  follows the mouse over them.
- Left-drag inside a free-hand area to erase with the selected brush, or
  right-drag to use the other brush. A click makes one dab. Dragging outside a
  free-hand area still pans the map.
- A stroke stays in the area it starts in: it never goes past that area's
  walls, however large the eraser, not even into another free-hand area.
- The party marker goes to where the stroke ended (its last point in the area).
- The players see a stroke when you let go of the mouse. Hold **Ctrl** while
  you drag to show it to them as you draw.
- Each stroke is one fog action: **Undo** (Ctrl+Z) takes back one stroke at a
  time.
- Brush, shape and size are remembered in your browser.

A free-hand area counts as one area. A click in it (Reveal mode) or an erase
stroke makes it the party's current area, which matters for
[labyrinth mode](#labyrinth-mode), the party's location and room notes; it
uncovers nothing by itself (with the Eraser panel open, a click in a free-hand
area is a dab instead). **Hide area** covers the whole area, but what was
erased in it is remembered: when the area is entered again (a click, a stroke,
or labyrinth mode bringing it back) the erased parts show again. **Reveal all**
uncovers free-hand areas completely; **Reset** covers them completely.

In labyrinth mode a free-hand area takes one place in the window, however much
of it is erased. When it drops out of the window it is covered again (or shown
dimmed, if players see areas seen before, with only the erased parts dimmed),
and it comes back with its erased parts when the party enters it again.

While the party is split, strokes are per party like other fog actions: each
party has its own erased parts, you see all of them together, and when parties
join the joined party keeps what each of them erased.

## Labyrinth mode

In labyrinth mode only the last few areas you uncovered stay uncovered for the
players. When one more area is uncovered, the oldest is covered again. It is a
setting per map, in the **Labyrinth mode** box of the Fog panel:

- **Only the last areas stay uncovered** turns it on; **Areas that stay
  uncovered** is the number of areas (1 to 99, default 3). Press **Apply**.
- **Players see areas seen before, dimmed** (off by default): instead of full
  fog, areas uncovered earlier show to the players in grey, as they look now.
  While the party is split, scribes decide this per party instead (see
  **Scribes** below).

How the window works:

- Revealing an area that is still uncovered makes it the newest again; it does
  not count as an extra area.
- Revealing the area behind a door (an arrow click) or arriving through a
  passage counts like any reveal.
- **Hide area** covers an area and takes it out of the window.
- **Reveal all** uncovers everything; the next reveal shrinks the map back to
  the last areas (including that one).
- **Reset** covers everything and starts the labyrinth over.
- **Undo** undoes the last action, so an area covered by the last reveal comes
  back.

On your map, areas the players saw before but that are covered again are
tinted purple (while the party is split: each party's areas in its own colour,
with stripes where several parties went); never-seen areas show the normal fog. **Player preview** hides
the tint. The box shows how many areas are uncovered and how many were seen
before.

Changing the number applies at once: a smaller number covers the oldest areas.
Turning labyrinth mode off keeps the map as it is: the areas uncovered at that
moment stay uncovered, the others stay covered (and can be revealed as usual).
When **Players see areas seen before, dimmed** is on and players see dimmed
areas, turning off asks what to do with them: **Hide them** (full fog, as
above) or **Reveal them** (they stay uncovered along with the current areas,
including areas you hid by hand during the labyrinth, since the players saw
those dimmed too).
The players' automatic fit (and **F** on the player screen) follows what they
can see: the uncovered areas, plus the dimmed areas when **Players see areas
seen before, dimmed** is on. Without that option it moves along as the oldest
areas are covered.

Double-reveal rooms can return to their initial look when they are covered in
labyrinth mode; see [Double reveal](double-reveal.md#labyrinth-mode).

## Split party

When the party splits up, each group can have its own fog: at most three
parties per campaign. The **Parties** panel (between **Players** and **Fog**) holds
them.

- **Split the party** turns everyone into **Party 1** and a second party, or
  (with two parties) splits a third off the active party. Type a name first if
  you like. A new party knows everything the party it split from knew, on every
  map of the campaign.
- Each party has the colour of its slot: coral (1), lavender (2) or lime (3).
- One party is **active** (outlined; keys **1**, **2** and **3** pick the party
  in that colour slot). Everything you do in the fog (reveals, hides, door
  arrows, passages, Undo) is for the active party only, and the player screen
  shows the active party's fog.
- **Reveal all** and **Reset** are for the active party too, unless you tick
  **Reveal all and Reset apply to every party** (below those buttons in the
  Fog panel). A party's own Reset leaves
  doors and passages as they are; Reset for every party resets them, as without
  parties.
- **Undo** undoes the active party's last action since the last split or join.
- Your map shows what all parties together have uncovered. A numbered circle
  in each party's colour marks where it is: the area it uncovered last. Only you
  see the circles. If a party went back, press **Move party** and click the area
  where it is now.
- **Join** (with the party to join chosen next to it) ends the active party:
  the other party then knows everything both saw and becomes the active party.
  It stays where it was (the joining party came to it); in labyrinth mode its
  area stays uncovered. After the last join the
  campaign has one party again; it keeps its name, and **Split off a party**
  splits it again.
- **Active party settings**: its name and, in labyrinth mode, its own number of
  areas that stay uncovered (empty: the map's setting). Turning labyrinth mode
  off keeps each party's map as it is.
- **Open exact player image** shows the active party's view.

### Party maps and party screens

- **Each party is on its own map.** A new party starts on the map of the party
  it split from. When a party is on another map than the one you are looking
  at, its button says which (for example *on Cellar*).
- **The shared screen** shows the active party: its map and its fog. Choosing
  another active party takes you (and the shared screen) to that party's map.
  **Show this map**, **Blank screen** and travelling through a passage move the
  active party only; the other parties stay where they are.
- **Party screens.** Under **Active party settings**, tick the players who
  should see this party's screen, and press **Save players**. When they log in
  on the player screen they see their party's map and fog instead of the
  shared screen. A player belongs to at most one party; ticking them in
  another party moves them. Players without a party (and you, on the player
  screen) see the shared screen. A screen for a group of players at the table
  is simply a player account in that party.
- **Shared screen shows only the background**: while the party is split, the
  shared screen can show the campaign background instead of a map, so a
  party's screen at the table is the only one showing their map.
- **Scribes.** Next to each ticked player is a **Scribe** tickbox: a scribe
  keeps notes for the party, like a player drawing the route on paper. While the
  party is split, a party with a scribe sees its areas seen before dimmed (in
  labyrinth mode), whatever **Players see areas seen before, dimmed** says, and
  those areas are exactly what its scribes noted. A party without a scribe sees
  no dimmed areas.
  - A scribe's notes start with everything their party had seen when they
    became scribe (also from before the split), and grow with everything the
    party sees while they are with it, on every map.
  - The notes go with the scribe: tick them in another party and that party
    sees their notes dimmed; the party they left no longer does (unless
    another scribe noted the same).
  - A party's own **Reset** starts its scribes' notes over.
  - Only a player who sees the party's screen can be its scribe; several are
    fine.
- When a party joins another, its players and scribes come along. If the remaining
  party is on another map, you go along to that map (the shared screen shows
  it too). Once one party remains,
  every player sees the shared screen again.

Party numbers are never reused within a campaign. Backups and session
checkpoints keep the parties, their maps and their fog, and the shared-screen
setting. Which players are in which party is not part of a backup (like player
access); a checkpoint leaves it as it is.

## Showing maps to players

The **Players** panel holds:

- **Show to players**: make this map the campaign's active map.
- **Blank**: show the players the waiting screen.
- **Open exact player image**: open, in a new tab, exactly the image the
  players receive (fog colour, feathering and player arrow settings included).
- the live viewer count and the [synchronization status](player-screen.md#synchronization-status).

The map dropdown at the top of the editor switches to another map and makes it
the active map.

Each map remembers the fog it had the last time it was shown. When you show a
map with saved reveals, you choose:

- **Restore saved reveals**: continue where you left off.
- **Reset fog and show map**: discard the map's fog history (this cannot be
  undone with Undo), return door locks and secret doors to their designed state
  and show the map fully fogged. Map passage session states are not affected.
- **Cancel**: change nothing.

A map whose history reveals nothing is shown fully fogged without asking.
Opening an editor directly never changes what the players see.

## The player image

The server builds the player image from the map artwork, the revealed areas,
the fog colour, a soft fog edge (feathering inward, so it never exposes hidden
pixels), the door arrows and passage markers that players may see. The image is
scaled down to at most 4096 pixels on its longest side and sent as WebP (or
JPEG or PNG, per configuration). Players never receive the artwork, walls,
notes or anything else.

## The menu bar

The menu bar starts with the campaign and the map switcher, followed by
**Players**, **Parties**, **Fog**, **Eraser**, **Double reveal**, **Map passages**,
**Walls**, **Alignment**, **Wall sources** and **Replace image**. On the right
are **Reload map**, **Wall types** and **?** (help). **Map passages** only
appears when the campaign has at least two maps.

- Clicking a menu item opens its options in a panel on the left. The map
  moves over and fits between that panel and Room notes; it fits again when
  the panel closes and when Room notes is folded in or out. One panel is open
  at a time. On a narrow window (1000 pixels or less) the panel lies over the
  map instead.
- Clicking the item again, or the panel's **×**, closes it. With no panel open
  you see the whole map.
- The open panel stays open when you switch to another map (with the map
  switcher, through a passage, or by choosing a party on another map) and when
  you reload the page. That is remembered per browser tab.
- **?** holds collapsible help topics (Players, Fog and navigation, Eraser
  (free-hand areas), Door arrows, Wall alignment, Wall types, Map passages, Saved wall sources, Replace
  map image). They start closed and open independently.

If the map fails to load, an error message appears over the map; use **Reload
map**. The editor also retries on its 15-second poll.

## Multiple DM tabs

The editor polls the server every 15 seconds, so another tab's changes (fog,
walls, notes) appear without reloading. Unsaved drafts are never overwritten by
a poll.
