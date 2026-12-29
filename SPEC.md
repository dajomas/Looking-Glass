# Looking Glass specification

One spec per feature: what it does, its rules and limits, and where the full
description lives. The specs describe how Looking Glass works now, like the
[wiki](wiki/README.md); a change in behaviour updates its spec in the same commit.
History is in [docs/release-notes.md](docs/release-notes.md) and
[HANDOVER.md](HANDOVER.md), open ideas in [TODO.md](TODO.md).

| Spec | Feature | In short |
|---|---|---|
| SPEC-001 | [Portals, accounts and roles](docs/spec/001-portals-accounts-and-roles.md) | Looking Glass runs two web portals from one server process |
| SPEC-002 | [Campaigns and maps](docs/spec/002-campaigns-and-maps.md) | A campaign is a set of battle maps, its assigned players and its play state |
| SPEC-003 | [Areas and fog of war](docs/spec/003-areas-and-fog-of-war.md) | The map is divided into areas by its walls |
| SPEC-004 | [Walls, wall sources and alignment](docs/spec/004-walls-and-wall-sources.md) | Walls divide a map into areas |
| SPEC-005 | [Wall editor](docs/spec/005-wall-editor.md) | A separate admin screen for drawing and correcting a map's walls on a draft, saved in one step |
| SPEC-006 | [Doors, secret doors and portals in play](docs/spec/006-doors-and-portals.md) | Doors, secret doors and portals are walls with arrows |
| SPEC-007 | [Double reveal](docs/spec/007-double-reveal.md) | Selected rooms get a second appearance |
| SPEC-008 | [Labyrinth mode](docs/spec/008-labyrinth-mode.md) | In labyrinth mode only the last few areas uncovered stay uncovered for the players; uncovering one more covers the oldest again |
| SPEC-009 | [Split party](docs/spec/009-split-party.md) | When the party splits up, each group gets its own fog, location, map and player screen |
| SPEC-010 | [Free-hand fog areas](docs/spec/010-free-hand-fog-areas.md) | Chosen areas keep old-fashioned fog that the DM rubs away with the mouse instead of revealing the whole area with a click |
| SPEC-011 | [Map passages](docs/spec/011-map-passages.md) | Passages connect points on different maps of the same campaign (stairs, a ladder, a hole, a magic portal, a climb) |
| SPEC-012 | [Player screen](docs/spec/012-player-screen.md) | Players watch the campaign on the viewer portal |
| SPEC-013 | [Room notes](docs/spec/013-room-notes.md) | Rooms (areas) can have a name and Markdown notes for the DM only |
| SPEC-014 | [Search, readiness check and session checkpoints](docs/spec/014-search-readiness-and-checkpoints.md) | Campaign tools for the DM and superadmins, on the campaign page and in the header of every campaign page in the admin portal |
| SPEC-015 | [Backup, restore and duplication](docs/spec/015-backup-restore-and-duplication.md) | A campaign can be saved as a ZIP, restored into an existing campaign or as a new one, and copied within the server |
| SPEC-016 | [Scrying Glass integration](docs/spec/016-scrying-glass.md) | A campaign can be linked to a campaign in Scrying Glass, the encounter manager, so rooms find their battle setups, monsters and battles there |
| SPEC-017 | [Fog editor layout and menu](docs/spec/017-fog-editor-layout.md) | The fog editor is the admin page of a map |
| SPEC-018 | [Configuration, deployment and operations](docs/spec/018-configuration-deployment-and-operations.md) | Looking Glass is one Python process serving both portals, with its data in SQLite and image files and no other services |
| SPEC-019 | [Security](docs/spec/019-security.md) | Hidden information never reaches a player's browser, every DM feature checks campaign rights, and sessions, sign-in, uploads and Scrying Glass credentials are protected |
| SPEC-020 | [Testing and releasing](docs/spec/020-testing-and-releasing.md) | Six test suites cover the code from services to full user journeys in two browsers; CI runs on every push to `features/claude`; `tools/merge.sh` releases |

## Groups

- **Running the game:** SPEC-003 areas and fog, SPEC-006 doors and portals, SPEC-007 double reveal, SPEC-008 labyrinth mode, SPEC-009 split party, SPEC-010 free-hand fog areas, SPEC-011 map passages, SPEC-012 player screen, SPEC-017 fog editor layout.
- **Preparing a game:** SPEC-002 campaigns and maps, SPEC-004 walls and wall sources, SPEC-005 wall editor, SPEC-013 room notes, SPEC-016 Scrying Glass.
- **Campaign care:** SPEC-014 search, readiness and checkpoints, SPEC-015 backup, restore and duplication.
- **Platform:** SPEC-001 portals, accounts and roles, SPEC-018 configuration, deployment and operations, SPEC-019 security, SPEC-020 testing and releasing.
