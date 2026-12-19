---
name: mix-page-backgrounds
description: Replace Qt launcher page backgrounds with SHP/PAL assets from nested MIX archives, including transparent content surfaces and embedded navigation bars.
metadata:
  short-description: Apply MIX page backgrounds
---

# MIX Page Backgrounds

Use this skill when a Qt launcher page should display an RA2/YR background from
a MIX archive rather than a bundled bitmap. It is specific to this repository's
MIX resource pipeline and embedded-page UI structure.

## Resource Setup

- Record every newly selected UI resource in `launcher_lib/core/config.py`, with
  comments identifying its purpose and the containing archive path.
- SHP backgrounds and their PAL files are normally found under
  `ra2md.mix -> ntrlmd.mix`. Use the existing helpers in
  `launcher_lib/utils/mix_resources.py`; do not add extracted images to the
  repository.
- Add a focused getter for each page background that calls
  `get_ntrlmd_shp_background_path(shp_name, pal_name)`. Reuse the decoded PNG
  cache maintained by that module.

## Standalone Page Rendering

Implement a page-level `paint_shared_background(painter, top_offset=0,
canvas_size=None)` method. It must:

1. Lazily resolve the MIX background through its resource getter.
2. Draw the pixmap to `(0, -top_offset, canvas_width, canvas_height)`.
3. Provide a solid fallback only when the MIX image cannot be decoded.

Have `paintEvent` call the same method. When embedded, read
`_embedded_background_top_offset` and use the parent container size so the
content begins at the correct vertical offset below the navigation bar.

## Embedded Pages And Top Bars

Pages opened through `WAWlauncher.py::_create_embed_page` need the shared
background method above. That method is the capability check used to create
`_SharedBackgroundTopBar` for the `返回指挥中心` bar.

- Do not set a solid background on the embed container or embed page when the
  page supports shared backgrounds. Disable automatic background filling.
- The top bar must be transparent and draw from the page's
  `paint_shared_background` at its own Y coordinate.
- Keep the background image aligned continuously between the top bar and page
  content. Do not create a separate top-bar image or use an unrelated crop.

## Transparent Surfaces

Background painting alone does not make descendants transparent. Check each
large surface that can obscure it:

- `QScrollArea`, its `viewport()`, and content widget.
- `QTableWidget`, its viewport, and item/alternate-row rules.
- `QSplitter`, grouping widgets, and placeholder labels.
- Widgets with local stylesheets and semantic object-name selectors.

Set explicit transparent backgrounds in the page's QSS where later global
theme rules could override them. For scroll/table viewports also call
`setAutoFillBackground(False)` and, where needed,
`setAttribute(Qt.WA_TranslucentBackground)`.

An inline stylesheet that only sets text color can still inherit a themed
background. Include `background: transparent` in those styles. Dynamic labels
such as attribute, weapon, and comparison labels need the same treatment.

## Verification

- Search for later `setStyleSheet` calls that could restore opaque colors after
  page construction or data refresh.
- Compile each edited module with `python -B -m py_compile`.
- For a page that can be safely constructed with minimal input, run an offscreen
  Qt instance and exercise the shared background method with a nonzero offset.
- Run `git diff --check` and the focused tests affected by the edit.
