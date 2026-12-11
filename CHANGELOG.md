# Changelog

## 0.2.0 — Cockpit-inspired desktop workspace

### Static browser preview
- Added `preview/index.html`, a standalone HTML/CSS/JavaScript visual prototype that opens directly in a browser without a build step.
- Added responsive layout, sample task dashboard, search, status filter and add-task dialog interactions.
- Clearly labels sample data and non-functional download controls; real downloads remain in the PySide6 application.
- Added `docs/STATIC_PREVIEW.md` with usage, scope and acceptance checklist.

### UI / UX
- Replaced the basic toolbar-first window with a dark, cockpit-inspired download workspace.
- Added a persistent left information rail, page header and live engine status.
- Added live KPI cards for total, active, completed and failed tasks.
- Redesigned the task table with in-row progress bars and clearer information hierarchy.
- Added a unified graphite / orange QSS theme in `ui/theme.py`.
- Redesigned the curl import dialog with a clearer command input and save-location section.
- Added task search across filename, URL, destination directory and error text.
- Added combined status filtering for queued, downloading, retrying, paused, completed, failed and cancelled tasks.
- Search and filters affect only visible rows; queue state, task persistence and KPI totals remain based on the complete task collection.
- Selection and batch operations now resolve tasks by stable task ID rather than visible table row index.

### Documentation and tests
- Added `docs/UI_DESIGN.md` covering design tokens, layout, interactions and UI boundaries.
- Added `ui/task_filter.py` with focused unit tests for search and status filtering.
- Updated README and architecture documentation.

### Compatibility
- Preserved the existing download worker, SQLite persistence, queue controls and curl parser.
- This is a native PySide6 desktop UI, not a separate browser-based web page.

## 0.1.0 — Initial desktop release

- PySide6 desktop interface and task table
- Multi-command curl import
- Concurrent HTTP downloads
- Per-task progress, speed and ETA
- Pause, resume, cancel and retry controls
- HTTP Range resume using .part temporary files
- SQLite task persistence and restart recovery
- Basic response length and HTML error-page checks
- Parser and persistence tests
