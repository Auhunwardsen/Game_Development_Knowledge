# Studio interface V4
Scope: hub web UI only. No game production, data schema, asset or engine changes.

## Retrain candidates (recorded before implementation)
- skill: NEW under game-dev/interfaces-and-accessibility/ui-ux-accessibility/navigation
  domain: ui_accessibility
  project_profile: generic
  failed: existing nine-room workspace had no quick-jump, persistent room context, or recoverable focus mode.
  cause: all navigation lived in the sidebar.
  rule: use a single existing room router; add keyboard quick switch and reversible sidebar visibility without removing legacy controls.
  check: compare room/ID inventories, keyboard dialog navigation, focus recovery and desktop/mobile viewport overflow; broken version loses a V3 room or strands focus.
  source: observed only.

## Changes
- Original graphite-and-mint theme with consistent borders, panel spacing, control states and clearer visual emphasis.
- Sticky toolbar with current room, sidebar toggle, and compact/comfortable spacing. Sidebar is hidden initially on mobile and remains recoverable through the toolbar.
- Quick workspace search (Ctrl/Cmd+K; arrow keys and Enter, Escape to close) includes feature keywords and uses the original room router.
- All 224 pre-existing identified elements and their inline handlers are covered by a committed V3 compatibility snapshot; all nine rooms remain.
- CSS and JS are local; no extra packages, web fonts or remote runtime scripts.
- Browser regression runner includes viewport/keyboard tests. Actual browser execution is not available on this environment (Chromium executable absent); mobile visual behavior and keyboard interaction require a real browser run.
- V4 standalone opens Asset Exchange by default. The V3 standalone and synthetic skeletal examples remain available in the archive.
