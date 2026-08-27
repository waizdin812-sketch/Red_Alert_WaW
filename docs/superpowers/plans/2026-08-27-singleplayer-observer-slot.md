# Single-player Observer Slot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the local player a non-participating observer who releases the first map slot for an AI while remaining visibly identified below the participant table.

**Architecture:** Keep the existing fixed participant table, but switch its first row between a locked human row and a normal AI row. Treat the observer identity as presentation-only data outside the combatant list, and derive `MultiN` numbering exclusively from combatants so observer mode gives AI players `Multi1..MultiN`.

**Tech Stack:** Python 3, PyQt5, `unittest`, INI generation.

**Spec:** User requirements in the current conversation.

## Global Constraints

- Do not start the launcher, game executable, n2n, or any GUI.
- Observer mode must not consume a country, color, team, spawn position, or map participant slot.
- The observer row appears below the country table and above the game-speed sliders; it is empty when not observing and shows the player name when observing.
- Returning from observer mode restores the first row as the locked local-player row.
- Preserve unrelated working-tree changes.

---

### Task 1: Combatant Layout Rules

**Files:**
- Modify: `launcher_lib/ui/singleplayer_window.py`
- Test: `tests/test_singleplayer_observer_slots.py`

**Interfaces:**
- Produces: pure helpers that determine AI capacity and `MultiN` numbering from observer state.

- [ ] Write tests proving a two-player map permits two AIs in observer mode and one AI in player mode.
- [ ] Run the focused test and confirm it fails because the helper does not exist.
- [ ] Implement the smallest pure helper needed by the tests.
- [ ] Run the focused test and confirm it passes.

### Task 2: First-row Mode Switching and Observer Display

**Files:**
- Modify: `launcher_lib/ui/singleplayer_window.py`

**Interfaces:**
- Consumes: observer checkbox state and current map capacity.
- Produces: `_apply_observer_mode()` which switches the first participant row between human controls and AI controls without changing table geometry.

- [ ] Add an observer display row between the participant area and sliders.
- [ ] Connect the observer checkbox to one state transition method.
- [ ] In observer mode, show the local name in the observer row and replace the locked first cell with the standard AI difficulty selector.
- [ ] In player mode, clear the observer row and restore the locked local name and human selections.
- [ ] Recompute enabled rows, positions, and colors after every transition.

### Task 3: Collection, Generation, and Restore

**Files:**
- Modify: `launcher_lib/ui/singleplayer_window.py`
- Test: `tests/test_singleplayer_observer_slots.py`

**Interfaces:**
- Produces: combatant configuration where AI entries start at `Multi1` for observers and `Multi2` for active players.

- [ ] Add tests for house numbering and participant counts in both modes.
- [ ] Change configuration collection so the converted first row is collected as an AI.
- [ ] Change `spawn.ini` generation so `PlayerCount`, house sections, colors, alliances, and spawn locations use combatant numbering consistently.
- [ ] Restore observer state before applying cached AI rows so capacity and first-row mode are correct.
- [ ] Preserve `Name` and `IsSpectator=True` in settings so the game still enters as the named observer.

### Task 4: Verification

**Files:**
- Verify only; no runtime launch.

- [ ] Run focused single-player observer and spawn-location tests.
- [ ] Compile the modified Python modules.
- [ ] Run `git diff --check` on the touched paths.
- [ ] Review the final diff for accidental changes and document environment-only validation gaps.
