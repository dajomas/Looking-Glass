# End-to-end suite (Playwright, Chromium and Firefox)

Journeys through the real UI against a real `python/main.py serve` process with a
throwaway config and data directory on free loopback ports. Each test runs in both
Chromium and Firefox. Run it with:

```bash
tools/run_e2e.sh              # run, store, commit and push results ([skip ci])
tools/run_e2e.sh --no-push    # run and store only
tools/run_e2e.sh -k wall      # extra arguments go to pytest
E2E_HEADED=1 tools/run_e2e.sh --no-push
```

See [testing](../wiki/technical/testing.md#end-to-end-suite) for requirements,
results and environment variables.

| File | Contents |
| --- | --- |
| `conftest.py` | Restartable server subprocesses (exact PNG, plus one per image format), Chromium sandbox flag, failure artifacts |
| `support.py` | UI helpers (DM, player, pixel checks) and the `Table` scenario |
| `test_journeys.py` | Journeys: login, first-login password change, fog, wall drag, account, revocation |
| `test_campaign_features.py` | Passage travel, server restart, backup/restore, room notes, admin role, image formats (WebP, JPEG, PNG) |
| `test_table_play.py` | Locked and plain doors, map switching with Restore/Reset, checkpoints, two players, DM-controlled zoom |
| `test_freehand.py` | Free-hand fog areas: mark an area, the Eraser menu opening on entry, erase and paint strokes, Undo, Ctrl live strokes on the player screen, Uncover entire area and Cover current area |
| `test_prep_tools.py` | Wall tools and UVTT round trip, a free-hand wall splitting a room, Markdown notes import, campaign copy, sync panel, login lockout, readiness check, search, secret passage override |
