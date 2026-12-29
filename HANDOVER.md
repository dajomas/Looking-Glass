# Looking Glass - Project Handover

This index replaces the previous monolithic handover. Its complete text is
preserved, in original order, in the linked files below. Read the introduction
and authority/workflow sections before preparing repository changes.

Historical candidate and validation statements retain their original wording;
they are not new claims about the current implementation or test results.
No application code or test results are changed by this documentation split.

## Current repository directives

- [Wiki documentation: describe current behaviour, update with each behaviour change (2026-12-04)](docs/handover/110-wiki-documentation-2026-12-04.md) — applies to Claude sessions
- [Versioning: bump with every code update, starting at 2.0.0 (2026-11-29)](docs/handover/108-versioning-directive-2026-11-29.md) — applies to Claude sessions
- [Claude working rules: branch features/claude, file-size rule withdrawn (2026-11-22)](docs/handover/100-claude-working-rules-2026-11-22.md) — applies to Claude sessions and supersedes the entries below for them
- [File-size rule: behavior-preserving splits (2026-11-03)](docs/handover/077-file-size-rule-2026-11-03.md) — not applicable to Claude sessions (see record 100)

## Handover contents

- [Introduction](docs/handover/001-introduction.md)
- [Purpose and authority](docs/handover/002-purpose-and-authority.md)
- [Repository and agreed working branch](docs/handover/003-repository-and-agreed-working-branch.md)
- [Project purpose](docs/handover/004-project-purpose.md)
- [Current live README highlights](docs/handover/005-current-live-readme-highlights.md)
- [Architecture orientation](docs/handover/006-architecture-orientation.md)
- [Resume locally](docs/handover/007-resume-locally.md)
- [Data protection and recovery](docs/handover/008-data-protection-and-recovery.md)
- [Assistant workflow and user preferences](docs/handover/009-assistant-workflow-and-user-preferences.md)
- [Status at preparation](docs/handover/010-status-at-preparation.md)
- [Suggested first message in a replacement assistant session](docs/handover/011-suggested-first-message-in-a-replacement-assistant-session.md)
- [Bug-hunt backlog and one-at-a-time workflow (2026-10-28)](docs/handover/012-bug-hunt-backlog-and-one-at-a-time-workflow-2026-10-28.md)
- [Bug 1 implementation candidate: inward fog feathering (2026-10-28)](docs/handover/013-bug-1-implementation-candidate-inward-fog-feathering-2026-10-28.md)
- [Bug 3 implementation candidate: same-version viewer recovery (2026-10-29)](docs/handover/014-bug-3-implementation-candidate-same-version-viewer-recovery-2026-.md)
- [Bug 4 corrected archive candidate (2026-10-29)](docs/handover/015-bug-4-corrected-archive-candidate-2026-10-29.md)
- [Bug 5 implementation candidate: viewer socket session lifetime (2026-10-29)](docs/handover/016-bug-5-implementation-candidate-viewer-socket-session-lifetime-202.md)
- [Bug 6 implementation candidate: role-change socket revocation (2026-10-29)](docs/handover/017-bug-6-implementation-candidate-role-change-socket-revocation-2026.md)
- [Bug 7 implementation candidate: forced-password-change viewer gate (2026-10-29)](docs/handover/018-bug-7-implementation-candidate-forced-password-change-viewer-gate.md)
- [Bug 8 implementation candidate: atomic account form validation (2026-10-29)](docs/handover/019-bug-8-implementation-candidate-atomic-account-form-validation-202.md)
- [Bug 9 candidate: bounded login-throttle retention (2026-10-29)](docs/handover/020-bug-9-candidate-bounded-login-throttle-retention-2026-10-29.md)
- [Bug 10 implementation candidate: ordered NeDB deletion replay (2026-10-29)](docs/handover/021-bug-10-implementation-candidate-ordered-nedb-deletion-replay-2026.md)
- [Bug 11 implementation candidate: finite numeric imports and target transforms (2026-10-29)](docs/handover/022-bug-11-implementation-candidate-finite-numeric-imports-and-target.md)
- [Bug 11 delivery completed; acceptance pending (2026-10-29)](docs/handover/023-bug-11-delivery-completed-acceptance-pending-2026-10-29.md)
- [GitHub Actions integration setup (2026-10-29)](docs/handover/024-github-actions-integration-setup-2026-10-29.md)
- [CI fix 1: live login URL predicate (2026-10-29)](docs/handover/025-ci-live-login-url-fix-2026-10-29.md)
- [Bug 12: malformed import normalization (2026-10-29)](docs/handover/026-bug-12-malformed-import-normalization-2026-10-29.md)

- [Lossless TODO split (2026-10-30)](docs/handover/027-lossless-todo-split-2026-10-30.md)

## Preservation and verification

The ordered source files, byte counts and SHA-256 hashes are recorded in
[the split manifest](docs/handover/manifest.json). Concatenating its `files`
entries in order reconstructs the exact original UTF-8 file, including its
line endings and final newline state. The index is navigational material
and is not part of that reconstruction.

Original relative links and fragment links are preserved verbatim. Moving
text can change their meaning: review links relative to the old repository
root and external links to `HANDOVER.md#...` after applying the split.
Oversized sections may be continued across files, including code fences or
long lines; consult adjacent parts if a standalone fragment renders poorly.


## Additional archived records (2026-10-30)

- [CI evidence collector (2026-10-30)](docs/handover/028-ci-evidence-collector-2026-10-30.md)
- [Bounded CI evidence reading copies (2026-10-30)](docs/handover/029-bounded-ci-evidence-reading-copies-2026-10-30.md)
- [Ordered fog snapshot initialization (2026-10-30)](docs/handover/030-ordered-fog-snapshot-initialization-2026-10-30.md)
- [Scrying Glass template assertion alignment (2026-10-30)](docs/handover/031-scrying-glass-template-assertion-alignment-2026-10-30.md)
- [Copyable CI evidence handoff (2026-10-30)](docs/handover/032-copyable-ci-evidence-handoff-2026-10-30.md)
- [Four-suite automated workflow (2026-10-30)](docs/handover/033-four-suite-automated-workflow-2026-10-30.md)
- [Replace prior CI collections (2026-10-30)](docs/handover/034-replace-prior-ci-collections-2026-10-30.md)
- [Upload-busy adapter process isolation (2026-10-30)](docs/handover/035-upload-busy-adapter-process-isolation-2026-10-30.md)
- [Reliability batch 1 and fifth Recovery check (2026-10-30)](docs/handover/036-reliability-batch-1-and-fifth-recovery-check-2026-10-30.md)
- [Reduced-motion portal test synchronization (2026-10-30)](docs/handover/037-reduced-motion-portal-test-synchronization-2026-10-30.md)
- [Reliability batch 2 increment 1: container deployment (2026-10-30)](docs/handover/038-reliability-batch-2-increment-1-container-deployment-2026-10-30.md)
- [Reliability batch 2 increment 2: migration interruption (2026-10-30)](docs/handover/039-reliability-batch-2-increment-2-migration-interruption-2026-10-30.md)
- [Reliability batch 2 increment 3: storage-failure safety (2026-10-30)](docs/handover/040-reliability-batch-2-increment-3-storage-failure-safety-2026-10-30.md)
- [Live revocation delivery and reviewed CI (2026-10-30)](docs/handover/041-live-revocation-delivery-and-reviewed-ci-2026-10-30.md)
- [Wall-width browser measurement race correction (2026-10-30)](docs/handover/042-wall-width-browser-measurement-race-correction-2026-10-30.md)
- [Reliability batch 3 increment 1: JavaScript runner harness (2026-10-30)](docs/handover/043-reliability-batch-3-increment-1-javascript-runner-harness-2026-10-30.md)
- [Reliability batch 3 increment 2: delayed viewer responses (2026-10-30)](docs/handover/044-reliability-batch-3-increment-2-delayed-viewer-responses-2026-10-30.md)
- [Portal phase helper and reviewed delayed-response CI (2026-10-30)](docs/handover/045-portal-phase-helper-and-reviewed-delayed-response-ci-2026-10-30.md)
- [Reliability batch 3 increment 3: connected checkpoint restore (2026-10-30)](docs/handover/046-reliability-batch-3-increment-3-connected-checkpoint-restore-2026-10-30.md)
- [Reliability batch 3 increment 4: live campaign ZIP restore (2026-10-30)](docs/handover/047-reliability-batch-3-increment-4-live-campaign-zip-restore-2026-10-30.md)
- [Regression-first image/database cleanup cases (2026-10-30)](docs/handover/048-regression-first-image-database-cleanup-cases-2026-10-30.md)

## Archive extraction and future updates (2026-10-30)

The 21 additional records above preserve the remaining dated sections verbatim,
in their original order. They are historical records, not new implementation or
validation claims. Keep future detailed decisions, delivery notes, validation
results, limitations and unfinished work in focused files under docs/handover/;
add only short descriptive links here. Do not append detailed history to this index.

The original manifest.json remains unchanged and covers only its original split.
[The additional extraction manifest](docs/handover/remaining-sections-manifest.json)
records the source Git blob, full-source and retained-prefix hashes, and ordered
archive hashes. Concatenating the original retained prefix with these archive
files reconstructs the exact pre-extraction HANDOVER.md. The prefix is the bytes
before this index's Additional archived records heading (excluding the extra
separator newline immediately before that heading), with the two link corrections
listed in the extraction manifest reversed. Archive text, including
commands and historical pending statements, has not been rewritten. Review
historical instructions against current guides before using them.

Validation: the supplied source matched the live HANDOVER Git blob; all 21
extracted sections reconstructed the source byte-for-byte with the retained
prefix. README.md was reviewed and needs no change for this documentation-only
extraction. No application tests were run. Existing archive files and the
original manifest are unchanged. Pre-existing index links for records 020 and
021 were corrected to the actual existing filenames; no files were renamed.

## Current work

- [Bug 24: configuration shape validation candidate and evidence limits (2026-11-06)](docs/handover/099-bug-24-config-shapes-2026-11-06.md)
- [Bug 22: multipart CSRF type guard, HTTP regressions and validation limits (2026-11-06)](docs/handover/098-bug-22-multipart-csrf-2026-11-06.md)
- [Bug 28: accepted closure, reviewed validation and limits (2026-11-06)](docs/handover/097-bug-28-accepted-closure-2026-11-06.md)
- [Wall-paint measurement implementation and diagnostic history (2026-11-06)](docs/handover/096-wall-paint-measurement-2026-11-06.md)
- [Bug 28: bounds guard implementation and validation history (2026-11-05)](docs/handover/095-bug-28-bounds-guard-2026-11-05.md)
- [Bug 28: regression-first preparation history (2026-11-05)](docs/handover/094-bug-28-regression-first-2026-11-05.md)
- [Bug 27: accepted closure with acceptance gap and evidence limits (2026-11-05)](docs/handover/093-bug-27-accepted-closure-2026-11-05.md)
- [Bug 27: regression-first notes-only editor refresh (2026-11-05)](docs/handover/092-bug-27-regression-first-2026-11-05.md)
- [Bugs 25/26: accepted closure and evidence limits (2026-11-05)](docs/handover/091-bugs-25-26-accepted-closure-2026-11-05.md)
- [Door-arrow fixture alignment and validation limits (2026-11-05)](docs/handover/090-door-arrow-fixture-alignment-2026-11-05.md)
- [Bugs 25/26: regression-first, editor split and implementation history (2026-11-05)](docs/handover/089-bugs-25-26-regression-first-2026-11-05.md)
- [Bug 29: accepted closure and evidence limits (2026-11-05)](docs/handover/088-bug-29-accepted-closure-2026-11-05.md)
- [Bug 29: regression-first and implementation history (2026-11-05)](docs/handover/087-bug-29-regression-first-2026-11-05.md)
- [Bugs 20/21: accepted closure, evidence and cleanup limits (2026-11-05)](docs/handover/086-bugs-20-21-accepted-closure-2026-11-05.md)
- [Bugs 17/18: accepted closure and evidence limits (2026-11-04)](docs/handover/085-bugs-17-18-accepted-closure-2026-11-04.md)
- [Bug 2: accepted closure and evidence limits (2026-10-30)](docs/handover/066-bug-2-accepted-closure-2026-10-30.md)
- [Bug 2: regression-first integration contracts (2026-10-30)](docs/handover/049-bug-2-integration-contract-tests-2026-10-30.md)
- [Bug 2: migration 18 intermediate; do not deploy (2026-10-30)](docs/handover/050-bug-2-migration-18-2026-10-30.md)
- [Bug 2: archive-before-detach reconciliation; acceptance pending (2026-10-30)](docs/handover/051-bug-2-archive-reconciliation-2026-10-30.md)
- [Bug 2: ordinary-save payload context prerequisite (2026-10-30)](docs/handover/052-bug-2-room-save-context-2026-10-30.md)
- [Bug 2: editor save context and delayed-response protection (2026-10-30)](docs/handover/053-bug-2-editor-save-context-2026-10-30.md)
- [Bug 2: strict ordinary-save validation; acceptance pending (2026-10-30)](docs/handover/054-bug-2-strict-save-validation-2026-10-30.md)
- [Bug 2: explicit archive listing and recovery; acceptance pending (2026-10-30)](docs/handover/055-bug-2-explicit-recovery-2026-10-30.md)
- [Bug 2: dedicated recovery UI; acceptance pending (2026-10-30)](docs/handover/056-bug-2-recovery-ui-2026-10-30.md)
- [Bug 2: archive-aware backup and restore; acceptance pending (2026-10-30)](docs/handover/057-bug-2-archive-backup-restore-2026-10-30.md)
- [Bug 2: archive-aware clean duplication; acceptance pending (2026-10-30)](docs/handover/058-bug-2-archive-clean-duplication-2026-10-30.md)
- [Bug 2: validation response assertions; execution pending (2026-10-30)](docs/handover/060-bug-2-validation-envelope-2026-10-30.md)
- [Usage/API lossless split: final manifest and index (2026-10-30)](docs/handover/065-usage-api-lossless-split-2026-10-30.md)
- [Testing/deployment/architecture lossless split: manifests and indexes (2026-10-31)](docs/handover/067-three-guide-lossless-split-2026-10-30.md)
- [Bug 13: original-image compatibility guard and validation limits (2026-10-31)](docs/handover/068-bug-13-original-image-compatibility-2026-10-31.md)
- [Deployment documentation test split alignment and validation limits (2026-10-31)](docs/handover/069-deployment-doc-test-split-alignment-2026-10-31.md)
- [Bug 13: accepted closure and evidence limits (2026-10-31)](docs/handover/070-bug-13-accepted-closure-2026-10-31.md)
- [Bug 14: accepted closure and evidence limits (2026-10-31)](docs/handover/071-bug-14-accepted-closure-2026-10-31.md)
- [Bug 15: retirement foundation, corrected test review and pending integration (2026-10-31)](docs/handover/072-bug-15-image-retirement-2026-10-31.md)
- [Bug 15: route/CLI integration; validation and acceptance pending (2026-10-31)](docs/handover/073-bug-15-route-cli-integration-2026-10-31.md)
- [Bug 15: accepted closure and validation limits (2026-10-31)](docs/handover/074-bug-15-accepted-closure-2026-10-31.md)
- [Testing harness follow-up: diagnostic packaging and container engines (2026-10-31)](docs/handover/075-testing-harness-follow-up-2026-10-31.md)
- [Second bug hunt: bugs 16–29, proposed order and validation limits (2026-10-31)](docs/handover/076-second-bug-hunt-2026-10-31.md)
- [Bug 19: password-reset session revocation implementation and CI follow-ups (2026-11-03)](docs/handover/078-bug-19-password-reset-session-revocation-2026-11-03.md)
- [Bug 19: accepted closure and evidence limits (2026-11-03)](docs/handover/079-bug-19-accepted-closure-2026-11-03.md)
- [Release notes (unreleased changes)](docs/release-notes.md)
- [Bug 16: finite manual calibration implementation history (2026-11-03)](docs/handover/080-bug-16-manual-calibration-2026-11-03.md)
- [Commit-scoped local test runner (2026-11-03)](docs/handover/081-local-test-runner-2026-11-03.md)
- [Bugs 16 and 23: accepted closures and evidence limits](docs/handover/082-bug-16-closure-and-bug-23-config-2026-11-03.md)
- [Bugs 17/18: regression-first lifecycle checks; production fix pending (2026-11-04)](docs/handover/083-bugs-17-18-regression-first-2026-11-04.md)
- [Bugs 17/18: original-image retirement implementation; CI validation pending (2026-11-04)](docs/handover/084-bugs-17-18-original-retirement-2026-11-04.md)
- [Claude working rules: branch and file-size rule (2026-11-22)](docs/handover/100-claude-working-rules-2026-11-22.md)
- [Automatic CI evidence publication (2026-11-22)](docs/handover/101-automatic-ci-evidence-publication-2026-11-22.md)
- [Bugs 1 and 3–12: accepted closure and acceptance findings 30, 31, I1 (2026-11-22)](docs/handover/102-bugs-1-3-12-accepted-closure-and-acceptance-findings-2026-11-22.md)
- [Bugs 30, 31 and improvement I1: implementation (2026-11-23)](docs/handover/103-bugs-30-31-and-i1-implementation-2026-11-23.md)
- [Improvement I2: wall endpoint drag (2026-11-23)](docs/handover/104-i2-wall-endpoint-drag-2026-11-23.md)
- [I3: Playwright end-to-end suite and results publishing (2026-11-23)](docs/handover/105-e2e-suite-2026-11-23.md)
- [CI: browser and live jobs in the Playwright container image (2026-11-23)](docs/handover/106-ci-playwright-container-2026-11-23.md)
- [I4: Room notes List rooms and Export rooms (2026-11-29)](docs/handover/107-room-list-and-export-2026-11-29.md)
- [Versioning directive (2026-11-29)](docs/handover/108-versioning-directive-2026-11-29.md)
- [Wiki: user and technical documentation (2026-12-04)](docs/handover/110-wiki-documentation-2026-12-04.md)
- [Bug 32: Uvicorn INFO messages labelled uvicorn.error, version 2.0.1 (2026-12-04)](docs/handover/111-bug-32-uvicorn-log-name-2026-12-04.md)
- [I6: battle setups in blue in Show named / unnamed areas, version 2.1.0 (2026-12-07)](docs/handover/112-i6-battle-setups-in-name-overlay-2026-12-07.md)
- [I7: blank screen background, version 2.2.0 (2026-12-15)](docs/handover/113-i7-blank-screen-background-2026-12-15.md)
- [I14: per-campaign Scrying Glass connection (Looking Glass side), version 2.3.0 (2026-12-15)](docs/handover/114-i14-per-campaign-scrying-glass-connection-2026-12-15.md)
- [Bugs 33 and 34: Scrying Glass config traceback, Python version mismatch, version 2.3.1 (2026-12-15)](docs/handover/115-bugs-33-34-config-errors-python-version-2026-12-15.md)
- [Bug 35: failed backup inspection does not say why, version 2.3.4 (2026-12-15)](docs/handover/116-bug-35-backup-failure-reason-2026-12-15.md)
- [I9: create battle setup from room, version 2.4.0 (2026-12-16)](docs/handover/117-i9-create-setup-from-room-2026-12-16.md)
- [Scrying Glass change feed, version 2.5.0 (2026-12-16)](docs/handover/118-scrying-glass-change-feed-2026-12-16.md)
- [I10: monsters in the room panel, version 2.6.0 (2026-12-16)](docs/handover/119-i10-monsters-in-room-panel-2026-12-16.md)
- [I12 and I13: cleared rooms and encounter history, version 2.7.0 (2026-12-16)](docs/handover/120-i12-i13-cleared-rooms-encounter-history-2026-12-16.md)
- [I11: paired checkpoints, version 2.8.0 (2026-12-16)](docs/handover/121-i11-paired-checkpoints-2026-12-16.md)
- [I15: Scrying Glass setup display names, version 2.9.0 (2026-12-17)](docs/handover/122-i15-scrying-glass-setup-display-names-2026-12-17.md)
- [Release 3.0.0 (2026-12-17)](docs/handover/123-release-3-0-0-2026-12-17.md)
- [I16: labyrinth mode, version 3.1.0 (2026-12-18)](docs/handover/124-i16-labyrinth-mode-2026-12-18.md)
- [I17: restore a backup as a new campaign, version 3.3.0 (2026-12-20)](docs/handover/125-i17-restore-as-new-campaign-2026-12-20.md)
- [I18 step 1: split party in fog and labyrinth, version 3.4.0 (2026-12-20)](docs/handover/126-i18-split-party-step-1-2026-12-20.md)
- [I18 step 2: party maps and party screens, version 3.6.0 (2026-12-21)](docs/handover/127-i18-split-party-step-2-2026-12-21.md)
- [I18 step 3: scribes, version 3.7.0 (2026-12-21)](docs/handover/128-i18-scribes-2026-12-21.md)
- [I19: top menu instead of the left-hand panel, version 3.8.0 (2026-12-21)](docs/handover/129-i19-top-menu-2026-12-21.md)
- [I22: free-hand fog areas with an eraser, version 3.9.0 (2026-12-22)](docs/handover/130-i22-free-hand-fog-areas-2026-12-22.md)
- [I22 feedback: strokes stay in their area, marker at the stroke's end, live Ctrl strokes on screens, Uncover entire area, menu follows the party, version 3.10.0 (2026-12-22)](docs/handover/131-i22-feedback-2026-12-22.md)
- [I24 party colours (3.10.1); I22 live Ctrl strokes on player screens and Cover current area, version 3.11.0 (2026-12-22)](docs/handover/132-i22-live-strokes-and-cover-area-2026-12-22.md)
- [I22: player image during live strokes, wall lines after Uncover entire area, version 3.11.1 (2026-12-22)](docs/handover/133-i22-player-image-and-wall-lines-2026-12-22.md)
- [I23: free-hand wall drawing in the wall editor, version 3.12.0 (2026-12-22)](docs/handover/134-i23-free-hand-walls-2026-12-22.md)
- [Fog editor: menu panel in its own column, the map fits beside it, version 3.13.0 (2026-12-22)](docs/handover/135-menu-panel-column-2026-12-22.md)
- [Release script tools/merge.sh; version tags on main, version 3.13.2 (2026-12-24)](docs/handover/136-release-script-2026-12-24.md)
- [SPEC index and feature specs (2026-12-29)](docs/handover/137-spec-index-2026-12-29.md)
