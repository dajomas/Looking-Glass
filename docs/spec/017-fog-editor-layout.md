# SPEC-017: Fog editor layout and menu

The fog editor is the admin page of a map: a menu bar across the top, the map
below it, and room notes on the right.

## Behaviour

- The menu bar: campaign and map switcher, then **Players**, **Parties**,
  **Fog**, **Eraser**, **Double reveal**, **Map passages** (only with at least two
  maps), **Walls**, **Alignment**, **Wall sources**, **Replace image**; on the
  right **Reload map**, **Wall types** and **?** (help).
- A menu item opens its options in a panel on the left; the map fits between
  that panel and Room notes, and fits again when the panel closes or Room notes
  folds in or out. One panel is open at a time. At 1000 pixels wide or less the
  panel lies over the map instead.
- The item again, or the panel's **×**, closes it; with no panel open the whole
  map shows.
- The open panel stays open when switching maps (switcher, passage, choosing a
  party on another map) and on reload, remembered per browser tab.
- **?** holds collapsible help topics (Players, Fog and navigation, Eraser, Door
  arrows, Wall alignment, Wall types, Map passages, Saved wall sources, Replace
  map image), closed at the start and opening independently.
- If the map fails to load, an error shows over the map with **Reload map**; the
  editor also retries on its 15-second poll.
- Mouse and keyboard controls of the fog editor, wall editor and player screen
  are listed in the controls reference.

## Sources

- [Fog of war: The menu bar](../../wiki/user/fog-of-war.md#the-menu-bar)
- [Controls reference](../../wiki/user/controls-reference.md)
- [docs/todo/027-top-menu-redesign-2026-12-20.md](../todo/027-top-menu-redesign-2026-12-20.md) (I19)
