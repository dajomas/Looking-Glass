# Bug-fix TODO

The original backlog is preserved verbatim in the ordered files below.
Read workflow/scope before continuing a bug. This documentation-only split
changes no bug status, implementation, validation claim or acceptance requirement.
Historical phrases such as "this containing commit" keep their original context.
Uncommitted bug-2 candidates are not installed branch changes.

## Contents

- [Workflow and scope](docs/todo/001-workflow-and-scope.md)
- [1. Feathered fog exposes hidden artwork](docs/todo/002-bug-01-feathered-fog-exposes-hidden-artwork.md) — closed 2026-11-22; see [accepted closure](docs/handover/102-bugs-1-3-12-accepted-closure-and-acceptance-findings-2026-11-22.md)
- [2. Geometry reconciliation discards custom room notes](docs/todo/003-bug-02-geometry-reconciliation-discards-custom-room-notes.md) — closed 2026-10-30; see [accepted closure](docs/handover/066-bug-2-accepted-closure-2026-10-30.md)
- [3. Viewer stays blank after a transient state error](docs/todo/004-bug-03-viewer-stays-blank-after-a-transient-state-error.md) — closed 2026-11-22; see [accepted closure](docs/handover/102-bugs-1-3-12-accepted-closure-and-acceptance-findings-2026-11-22.md)
- [4. Cache cleanup races with image responses](docs/todo/005-bug-04-cache-cleanup-races-with-image-responses.md) — closed 2026-11-22; see [accepted closure](docs/handover/102-bugs-1-3-12-accepted-closure-and-acceptance-findings-2026-11-22.md)
- [5. Viewer sockets outlive session expiry/logout](docs/todo/006-bug-05-viewer-sockets-outlive-session-expiry-logout.md) — closed 2026-11-22; see [accepted closure](docs/handover/102-bugs-1-3-12-accepted-closure-and-acceptance-findings-2026-11-22.md)
- [6. Role changes leave viewer sockets connected](docs/todo/007-bug-06-role-changes-leave-viewer-sockets-connected.md) — closed 2026-11-22; see [accepted closure](docs/handover/102-bugs-1-3-12-accepted-closure-and-acceptance-findings-2026-11-22.md)
- [7. Forced password change is bypassed by WebSockets](docs/todo/008-bug-07-forced-password-change-is-bypassed-by-websockets.md) — closed 2026-11-22; see [accepted closure](docs/handover/102-bugs-1-3-12-accepted-closure-and-acceptance-findings-2026-11-22.md)
- [8. Failed account forms partially save display names](docs/todo/009-bug-08-failed-account-forms-partially-save-display-names.md) — closed 2026-11-22; see [accepted closure](docs/handover/102-bugs-1-3-12-accepted-closure-and-acceptance-findings-2026-11-22.md)
- [9. Login throttle retains unlimited keys](docs/todo/010-bug-09-login-throttle-retains-unlimited-keys.md) — closed 2026-11-22; see [accepted closure](docs/handover/102-bugs-1-3-12-accepted-closure-and-acceptance-findings-2026-11-22.md)
- [10. NeDB imports resurrect deleted walls/scenes](docs/todo/011-bug-10-nedb-imports-resurrect-deleted-walls-scenes.md) — closed 2026-11-22; see [accepted closure](docs/handover/102-bugs-1-3-12-accepted-closure-and-acceptance-findings-2026-11-22.md)
- [11. Wall imports accept non-finite coordinates](docs/todo/012-bug-11-wall-imports-accept-non-finite-coordinates.md) — closed 2026-11-22; see [accepted closure](docs/handover/102-bugs-1-3-12-accepted-closure-and-acceptance-findings-2026-11-22.md)
- [12. Malformed imports escape as unexpected exceptions](docs/todo/013-bug-12-malformed-imports-escape-as-unexpected-exceptions.md) — closed 2026-11-22; see [accepted closure](docs/handover/102-bugs-1-3-12-accepted-closure-and-acceptance-findings-2026-11-22.md)
- [13. Replacement leaves incompatible alternate artwork](docs/todo/014-bug-13-replacement-leaves-incompatible-alternate-artwork.md) — closed 2026-10-31; see [accepted closure](docs/handover/070-bug-13-accepted-closure-2026-10-31.md)
- [14. Failed map uploads leave orphan artwork](docs/todo/015-bug-14-failed-map-uploads-leave-orphan-artwork.md) — closed 2026-10-31; see [accepted closure](docs/handover/071-bug-14-accepted-closure-2026-10-31.md)
- [15. Deletion/restore leaks alternate-image files](docs/todo/016-bug-15-deletion-restore-leaks-alternate-image-files.md) — closed 2026-10-31; see [accepted closure](docs/handover/074-bug-15-accepted-closure-2026-10-31.md)
- [Validation caveats](docs/todo/017-validation-caveats.md)

## Second bug hunt: bugs 16–29

Audited source: `766780262bf44922bbd7c9fa2b3081e7e28e214f` on
`features/perplexity`, 2026-10-31. All findings 16–29 are accepted and closed.
No findings remain open from this second audit.
The original workflow's counts and suggested order are historical; do not use
them to reopen accepted bugs 2/13/14/15. Existing individual status records and
accepted handovers remain authoritative. This audit changes no earlier status.

The focused [audit record](docs/todo/018-bugs-16-29-audit-2026-10-31.md)
contains evidence, reproduction procedures, proposed solutions and regression
requirements. It describes the audited commit and is not edited as fixes land;
the status below is authoritative. Its linked numbered sections extend the
existing bug numbering:

- [16. Manual calibration bypasses finite-number validation](docs/todo/018-bugs-16-29-audit-2026-10-31.md#16-manual-calibration-bypasses-finite-number-validation) — closed 2026-11-03; see [accepted closure](docs/handover/082-bug-16-closure-and-bug-23-config-2026-11-03.md#bug-16-accepted-and-closed)
- [17. Original-image replacement deletes files still in use](docs/todo/018-bugs-16-29-audit-2026-10-31.md#17-original-image-replacement-deletes-files-still-in-use) — closed 2026-11-04; see [accepted closure and evidence limits](docs/handover/085-bugs-17-18-accepted-closure-2026-11-04.md)
- [18. Old-image unlink failure interrupts post-commit notification](docs/todo/018-bugs-16-29-audit-2026-10-31.md#18-old-image-unlink-failure-interrupts-post-commit-notification) — closed 2026-11-04; see [accepted closure and evidence limits](docs/handover/085-bugs-17-18-accepted-closure-2026-11-04.md)
- [19. Superadmin self-reset leaves other sessions valid](docs/todo/018-bugs-16-29-audit-2026-10-31.md#19-superadmin-self-reset-leaves-other-sessions-valid) — closed 2026-11-03; see [accepted closure](docs/handover/079-bug-19-accepted-closure-2026-11-03.md)
- [20. Login next accepts a cross-origin backslash redirect](docs/todo/018-bugs-16-29-audit-2026-10-31.md#20-login-next-accepts-a-cross-origin-backslash-redirect) — closed 2026-11-05; see [accepted closure and evidence limits](docs/handover/086-bugs-20-21-accepted-closure-2026-11-05.md)
- [21. Login lacks cross-site submission protection](docs/todo/018-bugs-16-29-audit-2026-10-31.md#21-login-lacks-cross-site-submission-protection) — closed 2026-11-05; see [accepted closure and evidence limits](docs/handover/086-bugs-20-21-accepted-closure-2026-11-05.md)
- [22. Multipart CSRF token can cause an unhandled type error](docs/todo/018-bugs-16-29-audit-2026-10-31.md#22-multipart-csrf-token-can-cause-an-unhandled-type-error) — closed 2026-11-06 by user acceptance; see [accepted closure and evidence limits](docs/handover/098-bug-22-multipart-csrf-2026-11-06.md#accepted-closure-2026-11-06)
- [23. Explicit missing configuration silently falls back to defaults](docs/todo/018-bugs-16-29-audit-2026-10-31.md#23-explicit-missing-configuration-silently-falls-back-to-defaults) — closed 2026-11-04; see [accepted closure](docs/handover/082-bug-16-closure-and-bug-23-config-2026-11-03.md#bug-23-accepted-closure-2026-11-04)
- [24. Malformed configuration structures bypass loader validation](docs/todo/018-bugs-16-29-audit-2026-10-31.md#24-malformed-configuration-structures-bypass-loader-validation) — closed 2026-11-06 by user acceptance; see [accepted closure and evidence limits](docs/handover/099-bug-24-config-shapes-2026-11-06.md#accepted-closure-2026-11-06)
- [25. Delayed admin polling can roll editor state backwards](docs/todo/018-bugs-16-29-audit-2026-10-31.md#25-delayed-admin-polling-can-roll-editor-state-backwards) — closed 2026-11-05; see [accepted closure and evidence limits](docs/handover/091-bugs-25-26-accepted-closure-2026-11-05.md)
- [26. Mask early return does not invalidate an in-flight different mask](docs/todo/018-bugs-16-29-audit-2026-10-31.md#26-mask-early-return-does-not-invalidate-an-in-flight-different-mask) — closed 2026-11-05; see [accepted closure and evidence limits](docs/handover/091-bugs-25-26-accepted-closure-2026-11-05.md)
- [27. Notes-only changes do not refresh other editors](docs/todo/018-bugs-16-29-audit-2026-10-31.md#27-notes-only-changes-do-not-refresh-other-editors) — closed 2026-11-05 by user acceptance with a dedicated two-editor acceptance gap; see [closure and evidence limits](docs/handover/093-bug-27-accepted-closure-2026-11-05.md)
- [28. Out-of-map fog points are clamped into real rooms](docs/todo/018-bugs-16-29-audit-2026-10-31.md#28-out-of-map-fog-points-are-clamped-into-real-rooms) — closed 2026-11-06; see [accepted closure and validation limits](docs/handover/097-bug-28-accepted-closure-2026-11-06.md)
- [29. Async image upload holds a SQLite write lock across await](docs/todo/018-bugs-16-29-audit-2026-10-31.md#29-async-image-upload-holds-a-sqlite-write-lock-across-await) — closed 2026-11-05; see [accepted closure and evidence limits](docs/handover/088-bug-29-accepted-closure-2026-11-05.md)

Suggested implementation order from the audit: **16 → 17 → 18 → 19 → 20 → 21 →
23 → 29 → 25 → 26 → 27 → 28 → 22 → 24** (all findings 16–29 are closed).
Remaining order: **none**.
Severity and dependency rationale are in the audit record.
Add regressions first and keep each fix separately reviewable.
Items 17/18 can share a coordinated image-retirement design; 25 precedes 26.
No application, HTTP, browser, live-server or full-suite tests were executed
for this audit. Three extracted checks are described with their exact limits.

## Acceptance findings: bugs 30–31 and improvement I1

Found during manual acceptance on 2026-11-22. All three accepted and closed on 2026-11-23.
Details, evidence and regressions: [acceptance findings](docs/todo/019-acceptance-findings-2026-11-22.md).

- [30. Doorway sliver of hidden-side artwork on the player image](docs/todo/019-acceptance-findings-2026-11-22.md#30-doorway-sliver-of-hidden-side-artwork-on-the-player-image) — closed 2026-11-23; see [accepted closure](docs/handover/103-bugs-30-31-and-i1-implementation-2026-11-23.md)
- [31. Invalid fog colour crashes startup with a raw traceback](docs/todo/019-acceptance-findings-2026-11-22.md#31-invalid-fog-colour-crashes-startup-with-a-raw-traceback) — closed 2026-11-23; see [accepted closure](docs/handover/103-bugs-30-31-and-i1-implementation-2026-11-23.md)
- [32. Uvicorn INFO messages are labelled "uvicorn.error"](docs/handover/111-bug-32-uvicorn-log-name-2026-12-04.md) — closed 2026-12-15; fixed in 2.0.1, accepted by the user
- [33. Scrying Glass configuration errors end in a traceback](docs/handover/115-bugs-33-34-config-errors-python-version-2026-12-15.md#bug-33-traceback-for-scrying-glass-configuration-errors) — closed; fixed in 2.3.1, accepted 2026-12-15
- [34. Launchers accept Python 3.12 while main.py requires 3.14](docs/handover/115-bugs-33-34-config-errors-python-version-2026-12-15.md#bug-34-launcher-accepts-python-312-mainpy-requires-314) — closed; fixed in 2.3.1, accepted 2026-12-15
- [35. Backups fail between early-version and fresh databases (and the error did not say why)](docs/handover/116-bug-35-backup-failure-reason-2026-12-15.md) — closed; fixed in 2.3.6, accepted 2026-12-15
- [I1. After a forced password change, continue to the map](docs/todo/019-acceptance-findings-2026-11-22.md#i1-after-a-forced-password-change-continue-to-the-map) — closed 2026-11-23; see [accepted closure](docs/handover/103-bugs-30-31-and-i1-implementation-2026-11-23.md)

## Improvements

- [I1. After a forced password change, continue to the map](docs/todo/019-acceptance-findings-2026-11-22.md#i1-after-a-forced-password-change-continue-to-the-map) — closed 2026-11-23; see [accepted closure](docs/handover/103-bugs-30-31-and-i1-implementation-2026-11-23.md)
- [I2. Wall editor: move endpoints by left-button drag](docs/todo/020-wall-editor-endpoint-drag-2026-11-22.md) — closed 2026-11-23; see [accepted closure](docs/handover/104-i2-wall-endpoint-drag-2026-11-23.md)
- [I3. Playwright end-to-end suite (Chromium and Firefox) with committed results](docs/handover/105-e2e-suite-2026-11-23.md) — closed 2026-11-23; 58/58 passed (5ab0340); see [accepted closure](docs/handover/105-e2e-suite-2026-11-23.md)
- [I4. Room notes: List rooms and Export rooms](docs/handover/107-room-list-and-export-2026-11-29.md) — closed 2026-11-29; see [accepted closure](docs/handover/107-room-list-and-export-2026-11-29.md)
- [I6. Show named / unnamed areas: battle setups in blue](docs/handover/112-i6-battle-setups-in-name-overlay-2026-12-07.md) — closed 2026-12-15; implemented in 2.1.0, accepted by the user
- [I7. Campaign background image for the blank player screen](docs/todo/021-campaign-blank-screen-background-2026-12-12.md) — closed 2026-12-15; implemented in 2.2.0 (2.2.1 fixes), accepted by the user; see [handover 113](docs/handover/113-i7-blank-screen-background-2026-12-15.md)
- [I8. Scrying Glass: link campaigns by ID](docs/todo/022-scrying-glass-integration-2026-12-15.md#i8-link-campaigns-by-id) — closed; built with I14 (2.3.0, 2.3.3), accepted 2026-12-15; API: [summary](docs/todo/024-scrying-glass-integration-api-2026-12-15.md)
- [I9. Scrying Glass: create setup from room](docs/todo/022-scrying-glass-integration-2026-12-15.md#i9-create-setup-from-room) — built in 2.4.0 ([handover 117](docs/handover/117-i9-create-setup-from-room-2026-12-16.md)); setups changed in Scrying Glass show up by themselves since 2.5.0 ([handover 118](docs/handover/118-scrying-glass-change-feed-2026-12-16.md)) — closed; accepted 2026-12-16
- [I10. Scrying Glass: monsters in the room panel](docs/todo/022-scrying-glass-integration-2026-12-15.md#i10-monsters-in-the-room-panel) — built in 2.6.0 ([handover 119](docs/handover/119-i10-monsters-in-room-panel-2026-12-16.md)), layout fixed in 2.6.1 and 2.6.2 — closed; accepted 2026-12-16
- [I11. Scrying Glass: paired checkpoints](docs/todo/022-scrying-glass-integration-2026-12-15.md#i11-paired-checkpoints) — built in 2.8.0 ([handover 121](docs/handover/121-i11-paired-checkpoints-2026-12-16.md)), preview note 2.8.1, messages 2.8.2 — closed; accepted 2026-12-17
- [I12. Scrying Glass: cleared rooms](docs/todo/022-scrying-glass-integration-2026-12-15.md#i12-cleared-rooms) — built in 2.7.0 ([handover 120](docs/handover/120-i12-i13-cleared-rooms-encounter-history-2026-12-16.md)) — closed; accepted 2026-12-16
- [I13. Scrying Glass: encounter history per room](docs/todo/022-scrying-glass-integration-2026-12-15.md#i13-encounter-history-per-room) — built in 2.7.0 ([handover 120](docs/handover/120-i12-i13-cleared-rooms-encounter-history-2026-12-16.md)) — closed; accepted 2026-12-16
- [I14. Scrying Glass: per-campaign connection by token](docs/todo/022-scrying-glass-integration-2026-12-15.md#i14-per-campaign-connection-by-token) — closed; built in 2.3.0, aligned with the Scrying Glass API v1 in 2.3.3 ([handover 114](docs/handover/114-i14-per-campaign-scrying-glass-connection-2026-12-15.md)), accepted 2026-12-15
- [I15. Scrying Glass: setup display names (SG-TODO-046)](docs/handover/122-i15-scrying-glass-setup-display-names-2026-12-17.md) — closed; built in 2.9.0, accepted 2026-12-17
- [I16. Labyrinth mode: only the last X uncovered areas stay uncovered](docs/todo/025-labyrinth-mode-2026-12-18.md) — built in 3.1.0 ([handover 124](docs/handover/124-i16-labyrinth-mode-2026-12-18.md)), off choice for dimmed areas in 3.2.0, player fit with dimmed areas in 3.2.1 — closed; accepted 2026-12-20
- [I17. Restore a backup as a new campaign from the Campaigns page](docs/handover/125-i17-restore-as-new-campaign-2026-12-20.md) — closed; built in 3.3.0, accepted 2026-12-20
- [I18. Split party: up to 3 parties with their own fog, windows, screens and maps](docs/todo/026-split-party-2026-12-20.md) — closed 2026-12-29; design agreed 2026-12-20; step 1 (parties in fog and labyrinth) built in 3.4.0–3.5.0 and accepted; step 2 (party maps and screens) built in 3.6.0–3.6.5 and accepted ([handover 127](docs/handover/127-i18-split-party-step-2-2026-12-21.md)) ([handover 126](docs/handover/126-i18-split-party-step-1-2026-12-20.md)); step 3 (scribes) built in 3.7.0–3.7.3 and accepted ([handover 128](docs/handover/128-i18-scribes-2026-12-21.md)); step 4 (route trail) shelved as I21
- [I19. Top menu that opens options in the left-hand panel (panel hidden when nothing is open); mock-up first](docs/todo/027-top-menu-redesign-2026-12-20.md) — closed: built in 3.8.0 and accepted ([handover 129](docs/handover/129-i19-top-menu-2026-12-21.md))
- [I21. Route trail for the split party (I18 step 4)](docs/todo/028-split-party-route-trail-2026-12-21.md) — shelved
- [I22. Free-hand fog areas cleared with an eraser (menu item right of Fog); mock-up first](docs/todo/029-free-hand-fog-areas-2026-12-22.md) — closed; built in 3.9.0 ([handover 130](docs/handover/130-i22-free-hand-fog-areas-2026-12-22.md)), feedback handled in 3.10.0 ([handover 131](docs/handover/131-i22-feedback-2026-12-22.md)) 3.11.0 ([handover 132](docs/handover/132-i22-live-strokes-and-cover-area-2026-12-22.md)) and 3.11.1 ([handover 133](docs/handover/133-i22-player-image-and-wall-lines-2026-12-22.md)); accepted 2026-12-22
- [I23. Free-hand wall drawing besides point-to-point walls](docs/todo/030-free-hand-wall-drawing-2026-12-22.md) — closed; built in 3.12.0, status line fix in 3.12.1 ([handover 134](docs/handover/134-i23-free-hand-walls-2026-12-22.md)), accepted 2026-12-22
- [I24. Party 1 marker colour too close to the double-reveal marker](docs/todo/031-party-marker-colours-2026-12-22.md) — closed; built in 3.10.1 (coral, lavender, lime), accepted 2026-12-22
- [I25. Support for MySQL/MariaDB and PostgreSQL (GitHub issue #1)](docs/todo/032-multi-database-support-2026-12-23.md) — shelved 2026-12-23; issue closed as not planned for now

## Preservation

[The manifest](docs/todo/manifest.json) records source commit/blob, byte counts,
SHA-256 hashes and file order. Concatenate its `files` entries in order to
reconstruct the exact original UTF-8 file, including its final newline.
This index is not part of that reconstruction. Paths in preserved prose retain
their repository-root context. Update external old TODO.md fragment links to
the corresponding section files.

Edit the individual section files for future updates. The manifest identifies
the split-time snapshot; later edits will no longer match its original hashes.
Git history retains that snapshot. See [handover](HANDOVER.md) for project context.
