# I24: Party 1 marker colour too close to the double-reveal marker (2026-12-22)

## Request (user)

"Party 1 marker colour is too close to multi-reveal marker colour."

![Party 1 marker next to a double-reveal badge](img/031-party-1-marker-vs-double-reveal.png)

## Findings

- Party colours (`services/parties.py`, `SLOT_COLOURS`): slot 1 amber `#f5a524`,
  slot 2 cyan `#22c3e6`, slot 3 lime `#8bd450`.
- DM badges (`static/css/admin.css`): the double-reveal "2" badge is amber
  `#ffc107`; the travel "↗" badge is cyan `#5ee0f0`.
- Both shapes are filled circles with a dark number, so party 1 and a
  double-reveal room, and party 2 and a travel destination, look nearly the
  same.

## Decision (2026-12-22)

![The new colours next to the badges, and the old colours](img/031-new-party-colours.png)

Different party colours. Built in 3.10.1: coral `#ff6b6b`, lavender `#b197fc`,
lime `#8bd450`, chosen to stay readable with the markers' dark numbers and apart
from the amber and cyan badges and the purple labyrinth tint. Colours come from
the party's slot at runtime, so existing campaigns change too; nothing is
stored.

## Options considered

- Give the party slots colours that no badge uses (for example red, violet and
  lime), or
- keep the colours but change the party marker's shape (for example a pin or a
  shield instead of a circle).

The party colours are also used in the labyrinth tint, the party bar and the
party screens, so a colour change shows there too.

## Status

Closed: built in 3.10.1, accepted by the user on 2026-12-22.
