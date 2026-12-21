# I19: Top menu instead of the left-hand panel (2026-12-20)

## Idea (user)

Redesign the left-hand panel of the admin into a horizontal top menu. Each
menu item opens its options in the left-hand panel; when no option is open,
the left-hand panel is hidden.

## Condition

When this item is started, first make a **mock-up** to check that the idea
has come across correctly and works as the user has it in mind. Build only
after the user approves the mock-up.

## Mock-up (2026-12-21)

An interactive mock-up on a design canvas
(https://claude.ai/artifact/F5yhzUVYQTQbYHUB2vehcF):
- A menu bar under the header holds the campaign name, the map switcher, the
  sidebar's sections as items (Players, Parties, Fog, Map passages, Walls,
  Alignment, Wall sources, Wall types, Replace image) and Help (?) at the far
  right.
- Clicking an item opens its options in the left-hand panel. Clicking it
  again, or the panel's ×, hides the panel, and the map takes the full width.
- A tweak switches between the panel pushing the map aside and lying over it.
- Room notes stay on the right.
- Open questions for the user:
  1. Push or overlay?
  2. The switcher at the start of the bar?
  3. Wall types as an item?
  4. Should the panel stay open across map switches?
  5. Help as an item or the "?"?

## Decisions (user, 2026-12-21)

1. **Overlay:** the panel lies over the map, and the map keeps its size.
2. **Map switcher** (with the campaign name) at the start of the menu bar.
3. **Wall types** becomes a menu item at the right, just before the "?".
4. **Switching maps** keeps the open section open.
5. **Help** is the "?" at the far right.

The mock-up was updated to match.

## Status

Built in 3.8.0 ([handover 129](../handover/129-i19-top-menu-2026-12-21.md)); waiting for the user's test.
