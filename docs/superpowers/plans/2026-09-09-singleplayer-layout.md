# Singleplayer Responsive Layout Implementation Plan

**Goal:** Show the complete singleplayer configuration in the launcher's default half-screen-area window, with configurable 25% map-list width and 50% settings/preview height allocation.

**Architecture:** Keep Qt logical coordinates and the existing launcher geometry policy. Allocate the three regions before measuring their controls. Give the settings region compact, region-relative metrics, including QSS, icons, fonts, layout margins and participant rows, instead of deriving its height from oversized size hints.

**Tech Stack:** Python, PyQt5, pytest with the offscreen Qt platform.

**Requirements:** The user's request in this session. Preserve game configuration behavior, all participant slots, settings access, save loading, map preview and start actions. Map-list content may scroll as a list; the page and participant table must not require scrolling.

## Tasks

- [x] Inspect launcher geometry, singleplayer layout, shared style constraints and resize dispatch.
- [ ] Add and run a regression reproducing page overflow and preview starvation using the actual Qt page.
- [ ] Add `SINGLEPLAYER_MAP_WIDTH_RATIO` and `SINGLEPLAYER_SETTINGS_HEIGHT_RATIO` to `launcher_lib/core/config.py`.
- [ ] Update `launcher_lib/ui/singleplayer_window.py` and a focused layout helper to keep horizontal columns, reserve the preview share, and derive native control metrics from available settings space. Replace the fixed table-height negotiation and 300px trailing margins.
- [ ] Verify default, enlarged, restored, alternate ratios and observer layouts, including geometry containment and control interactions.
- [ ] Render and inspect screenshots at representative logical sizes/DPI values; run relevant existing regression tests.

## Verification

Run `QT_QPA_PLATFORM=offscreen python -m pytest tests/test_singleplayer_responsive_layout.py -q` before and after implementation. The original code must fail on nonzero page scroll ranges. The final tests must inspect allocated region ratios, complete participant rows and visible controls, and resize without content-driven growth. Run singleplayer spawn/observer tests and the existing geometry/scaling tests where environment dependencies permit.

## Investigation

The launcher already computes half the available logical screen area. The page enables two scrollbars, switches columns to vertical below 900px, uses height to set horizontal splitter sizes, sets the settings group to Fixed, and gives preview only remaining space. Shared combo QSS enforces 39px minimum contents height and 12pt font, checkbox indicators are 36px, and table sync takes the maximum of fixed baseline and size hints. These constraints override attempted shrinkage. Sliders and observer rows also retain 300px right margins.
