# Room and Record Responsive UI

## Scope

Adapt the multiplayer room and the record system, including dynamically
created record details and the battle timeline. Preserve networking, room
permissions, selections, chat text, record data and navigation. Do not change
the lobby or replace the single-player implementation.

## Design Basis

Follow `布局重排.md`: the host allocates space and each module adapts its
contents. Reuse the single-player page's separation of metrics and local
layout. Screen-height metrics come from ThemeMetrics; available module size
controls reflow. Do not compound scaled values or hide overflow as a fix.
Keep readable fonts; use reflow or tabs when space cannot fit all modules.

## Progress

- [x] Read layout specification and project scaling instructions.
- [x] Identify room and record page scaling and embedding entry points.
- [x] Inventory nested constraints and reproduce geometry failures.
- [x] Implement room layout ownership and adaptive internal controls.
- [x] Implement record overview, detail and timeline adaptation.
- [x] Verify lazy creation, state changes and theme replacement.
- [x] Run geometry, scaling and state-preservation regression tests.
- [x] Run launcher and inspect rendered pages and logs.

## Findings So Far

- Room relayout forces horizontal columns and equal-height nested splitters
  on every call, independently of actual content requirements.
- Room participant, observer and slider rows retain explicit fixed heights;
  their combined requirements need checking against the configuration pane.
- Record relayout and resizeEvent duplicate splitter allocation. Overview
  content width is manually fixed to its viewport, while internal controls
  may retain larger hints or stylesheet constraints.
- Record metrics currently update a small list of controls. Dynamic labels,
  cards, tables and charts require a separate coverage inventory.

## Implementation Sequence

1. Construct production pages in isolated Qt harnesses without network side
   effects. Measure each module's geometry, hints, policies and constraints.
2. Room: retain desktop map/chat and configuration/preview organization;
   derive space from actual panes, fit table columns, scale slider/value
   controls consistently, bound action widths and provide compact reflow.
3. Records: remove duplicate allocation ownership, adapt overview fields and
   details, measure table columns and preserve access to all data in compact
   presentation. Refresh metrics after dynamic content replacement.
4. Choose breakpoints from measured minimum readable content requirements,
   not screen resolution. Reuse widgets across modes; avoid delayed reflow.
5. Verify 1024x768, 1366x768, 1920x1080 and 2560x1440 available areas with
   100/125/150/175/200 percent scaling, restore/maximize cycles, long mixed
   language content, empty/full records and all room slots.

## Completion Evidence

Tests must assert actual containment, absence of unintended overlap and
horizontal scrolling, stable baseline recovery and preserved input state.
Large data views may scroll intentionally; ordinary page layout must not
require scrolling to reach hidden controls. Inspect native screenshots and
launcher logs for exceptions, clipping and resize oscillation. Record any
hardware-only verification limitations explicitly instead of claiming them.

## Implementation Log

Initial implementation:

- Room slider values now share the same ThemeMetrics-derived width and
  height; their parent can reflow vertically when its measured horizontal
  minimum no longer fits. Values and slider instances survive transitions.
- Record resizeEvent now delegates to relayout_for_size instead of copying
  the same allocation logic. The backup hint wraps within its allocation.
- `tests/test_room_slider_metrics.py` and `tests/test_room_ready_metrics.py`:
  4 tests passed in waw2. These are component tests, not whole-page proof.

Constraints subsequently addressed:

- Room grid height now includes all eight slots, the header and spacing;
  configuration no longer lives inside an ordinary scroll area.
- Record overview is layout-owned. Filter and statistic sections switch to
  tabs when their combined measured height exceeds their actual allocation.
- Dynamic score rows, rich text percentages, icons and timeline toolbar now
  use baseline metrics. Replaced score placeholders hide immediately.

## Final Structure

`ResponsiveSections` retains original pane widgets in a splitter on large
surfaces and moves them into a tab widget only when their measured minimum
sizes cannot fit together. It preserves selected tabs and input instances.
The breakpoint is the sum of pane minima and handle spacing, not a screen
resolution constant. Split proportions respect those minima before assigning
remaining space. No font shrinking loop or debounce delay was introduced.

- Room: map/chat and configuration/preview retain desktop split organization;
  map/chat, players/options and configuration/preview can be visited separately
  on constrained surfaces. The grid uses scaled column minima, scaled row
  heights and bounded combo arrows. Action widths are content-bounded rather
  than filling surplus space. Slider values use equal QSS and widget bounds
  so first-show repolishing cannot reset their widths.
- Records: overview/detail retain a desktop split; overview filters/statistics
  can page independently. Score tables retain all nine fields and switch to
  labelled three-column records when the full table's text widths cannot fit.
  Large record/combat datasets and the zoomable timeline intentionally scroll.
- Most content containers expand; combo widths follow their cells; buttons,
  row heights and icons use bounded baseline-derived dimensions. Internal
  Qt tab-bar arrow buttons are excluded from business-control scaling.
- Page hosts continue to supply ThemeMetrics on screen changes. The existing
  launcher minimum-window policy is unchanged; compact pages were additionally
  exercised below the launcher's normal desktop allocation.

## Verification

Native Windows Qt, waw2 environment:

```
python -m pytest tests/test_room_record_pages.py tests/test_room_slider_metrics.py tests/test_room_ready_metrics.py tests/test_battle_timeline.py tests/test_task_a_scaling_inventory.py tests/test_multiplayer_responsive_layout.py -q
```

60 tests passed, including 40 page/resolution/DPR combinations at 100, 125,
150, 175 and 200 percent; every compact tab; actual child containment; dynamic
eight-player score data; state retention; repeated metrics/theme application;
and baseline recovery. The matrix uses simulated page allocations and screen
metrics with native font rendering, not physical monitor switching.

`tools/check_room_record_ui.py` constructs the real launcher, loads installed
MIX resources and local battle records, embeds the room and record pages,
captures normal/maximized screenshots, then closes the launcher. Repeated
runs completed with four captures and no reported exceptions. Log review found
no CRITICAL, traceback or AttributeError entries from the checked run.
The smoke check does not connect to a multiplayer server or launch a match.
Hardware dragging between monitors remains a manual verification item.
