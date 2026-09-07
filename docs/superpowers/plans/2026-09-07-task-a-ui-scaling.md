# Task A UI Scaling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task with review checkpoints.

**Goal:** 建立统一、幂等、可扩展的 Qt 页面视觉缩放体系，并将所有嵌入页面逐步迁移到该体系。

**Architecture:** `VisualScale` 只负责屏幕环境，`ThemeMetrics` 只负责视觉 token，页面只使用 layout、size policy 和 metrics。`WAWlauncher.py` 在迁移期间保留兼容入口，最终只负责宿主生命周期，不再递归改写任意页面的 QSS。

**Tech Stack:** Python 3, PyQt5, pytest, Qt offscreen tests.

**Spec:** `docs/superpowers/specs/2026-09-07-task-a-ui-scaling.md`

## Global Constraints

- 保留已验证页面的视觉基准。
- 不改变多人网络、房间、单人游戏和数据页面的业务行为。
- Qt High DPI 只在一个边界处理；业务代码不得重复乘 `devicePixelRatio`。
- 每个迁移阶段必须有自动化测试或可重复的手工验收步骤。
- 每个阶段保持可回滚，不进行一次性大规模删除。

### Task 1: Inventory and Visual Baselines

**Files:**
- Create: `docs/superpowers/task-a-page-inventory.md`
- Test: `tests/test_task_a_scaling_inventory.py`

**Interfaces:**
- Produces the page registry, baseline screenshots/metrics, and a list of fixed-size/window assumptions consumed by later tasks.

- [ ] **Step 1: Enumerate page roots and lifecycle paths**

  Record every page factory, parent, top-level widget type, embedding method, and page switch callback in the inventory.

- [ ] **Step 2: Record fixed-size constraints**

  Search `resize`, `move`, `setFixed`, `setMinimum`, `setMaximum`, absolute geometry, and direct screen/DPI reads; classify each occurrence as window shell, page layout, icon, or legacy constraint.

- [ ] **Step 3: Add baseline metric tests**

  Add tests that assert the existing verified helper outputs and page registry names so later migrations cannot silently drop a page.

- [ ] **Step 4: Run the inventory tests**

  Run: `pytest tests/test_launcher_dpi_scaling.py tests/test_task_a_scaling_inventory.py -v`

  Expected: existing tests pass; inventory test reports all seven target pages.

### Task 2: Extract the Scaling Kernel

**Files:**
- Create: `launcher_lib/ui/ui_scaling.py`
- Modify: `WAWlauncher.py`
- Test: `tests/test_ui_scaling.py`

**Interfaces:**
- Produces `VisualScale.from_screen(screen)`, `ThemeMetrics.from_scale(scale)`, `scaled_size(value)`, and `scaled_font(base_pt)`.

- [ ] **Step 1: Write failing pure-function tests**

  Cover 100%, 125%, 150%, and 200% DPI; repeated scaling; invalid screen metrics; and the existing 1600/150% baseline.

- [ ] **Step 2: Implement `VisualScale` and `ThemeMetrics`**

  Keep all calculations pure and return immutable dataclasses. Do not access widgets from the kernel.

- [ ] **Step 3: Adapt existing WAWlauncher helpers**

  Make `_screen_height_visual_context`, `_scaled_visual_size`, and font helpers delegate to the new kernel while preserving their current signatures.

- [ ] **Step 4: Run old and new tests**

  Run: `pytest tests/test_launcher_dpi_scaling.py tests/test_game_help_scaling.py tests/test_ui_scaling.py -v`

  Expected: all pass with unchanged verified baselines.

### Task 3: Separate Embedded Pages from Window Shells

**Files:**
- Create: `launcher_lib/ui/page_shell.py`
- Modify: `launcher_lib/ui/multiplayer_window.py`
- Modify: `launcher_lib/core/game_mixin.py`
- Test: `tests/test_embedded_page_contract.py`

**Interfaces:**
- Produces `EmbeddedPage(QWidget)` and optional `PageDialog(QDialog)` wrappers. Multiplayer lobby/room content becomes reusable QWidget pages.

- [ ] **Step 1: Add contract tests**

  Assert embedded pages have no window-level resize/move behavior, accept parent changes, and use expanding size policies.

- [ ] **Step 2: Extract lobby and room content widgets**

  Move content construction into QWidget classes; retain signals and callbacks unchanged.

- [ ] **Step 3: Make dialog wrapper optional**

  Let standalone display wrap the page, while the launcher embeds the page directly.

- [ ] **Step 4: Remove embedded-path window sizing**

  Guard or delete the `82%`, `1080`, and `800` sizing from the embedded path; keep only dialog-shell sizing.

- [ ] **Step 5: Verify page switching**

  Run contract tests and manually verify lobby -> room -> lobby without reparenting size regressions.

### Task 4: Introduce Token-Based Controls and Layouts

**Files:**
- Create: `launcher_lib/ui/metrics_widgets.py`
- Modify: `launcher_lib/ui/multiplayer_window.py`
- Modify: `launcher_lib/ui/singleplayer_window.py`
- Test: `tests/test_metrics_widgets.py`

**Interfaces:**
- Produces token-aware button, input, list, combo, and chat layout helpers consuming `ThemeMetrics`.

- [ ] **Step 1: Test control metrics**

  Assert button height, font, icon size, margins, spacing, and list item height derive from one metrics object.

- [ ] **Step 2: Implement helpers**

  Use `QSizePolicy`, layouts, and explicit `sizeHint()` only where necessary; avoid runtime QSS regex rewriting.

- [ ] **Step 3: Migrate multiplayer lobby**

  Replace hard-coded lobby button/input/list/chat dimensions with metrics and layouts.

- [ ] **Step 4: Migrate multiplayer room**

  Apply the same control contract to room controls, player rows, sliders, and bottom action buttons.

- [ ] **Step 5: Verify at 1920x1080 and high-DPI settings**

  Check no clipping, horizontal overflow, oversized controls, or lost text.

### Task 5: Migrate Remaining Pages

**Files:**
- Modify: `launcher_lib/ui/singleplayer_window.py`
- Modify: `launcher_lib/ui/battle_timeline.py`
- Modify: `launcher_lib/ui/waw_database.py`
- Modify: `launcher_lib/ui/waw_global_data_window.py`
- Modify: related reward/record page modules discovered in Task 1
- Test: `tests/test_page_scaling_contract.py`

**Interfaces:**
- Every target page exposes a root QWidget and consumes `ThemeMetrics` without direct screen/DPI access.

- [ ] **Step 1: Add page contract parametrization**

  Verify each registered page root, expanding policy, and absence of embedded window sizing.

- [ ] **Step 2: Migrate one page group at a time**

  Migrate singleplayer, records, rewards, database, and global data separately; run tests after each group.

- [ ] **Step 3: Preserve existing baselines**

  Compare screenshots and representative widget metrics against the inventory from Task 1.

### Task 6: Replace Generic Recursive Scaling with Explicit Page Hooks

**Files:**
- Modify: `WAWlauncher.py`
- Modify: migrated page modules
- Test: `tests/test_page_scaling_contract.py`

**Interfaces:**
- Produces `page.apply_visual_metrics(metrics)` hooks; the host calls hooks on screen change, resize, theme change, page attach, and state change.

- [ ] **Step 1: Add explicit page hook protocol**

  Define a small protocol or duck-typed method and test that calls are idempotent.

- [ ] **Step 2: Route lifecycle events through one dispatcher**

  Use one host method for resize, DPI change, theme refresh, reparenting, and connection-state changes.

- [ ] **Step 3: Remove migrated roots from `_screen_height_page_roots()`**

  Delete only entries whose pages implement the new hook and pass contract tests.

- [ ] **Step 4: Delete QSS regex scaling after final migration**

  Remove `_runtime_stylesheet_base` and recursive dimension/font rewriting only after all target pages no longer depend on them.

### Task 7: Regression Matrix and Documentation

**Files:**
- Create: `docs/superpowers/task-a-scaling-guide.md`
- Modify: `tests/test_launcher_dpi_scaling.py`
- Create: `tests/test_scaling_regression_matrix.py`

**Interfaces:**
- Produces the documented rules for adding a page and the automated regression matrix.

- [ ] **Step 1: Add scale-factor matrix tests**

  Cover 1080p, 1440p, 4K, 100%-200% scaling, page switching, reparenting, theme changes, and connection-state changes.

- [ ] **Step 2: Document new-page requirements**

  Explain page root ownership, metrics usage, layout policy, forbidden APIs, and visual verification.

- [ ] **Step 3: Run the complete suite**

  Run: `pytest -q`

  Expected: all tests pass; any unavailable GUI environment is explicitly recorded.

## Rollback Strategy

At every task, retain the previous adapter behind a compatibility entry point. A failed page migration can be reverted by removing that page's explicit hook registration while leaving the kernel and other migrated pages intact.

## Completion Criteria

- No target embedded page controls its own top-level window geometry.
- No migrated page reads global `SCALE_FACTOR` or screen DPI directly.
- One visual-scale dispatcher handles resize, DPI, theme, attach, and state changes.
- Repeated dispatcher calls are idempotent.
- 1920x1080 high-DPI regression matrix shows complete pages with stable visual control sizes.
