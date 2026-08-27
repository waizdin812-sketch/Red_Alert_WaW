# Multiplayer Room Stability Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make the multiplayer room lifecycle, generated game configuration, and room protocol consistent with the single-player setup while preserving multiplayer-specific host/client behavior.

**Architecture:** The host remains authoritative for room state and sends compact settings/game-start commands. Every process generates its own local `spawnmap.ini` from its installed map package; the host never transfers whole map files. TCP writes are serialized per connection and all client-provided room configuration is normalized at the host boundary.

**Tech Stack:** Python, PyQt5, sockets, pytest.

## Global Constraints

- Do not launch the game or launcher during verification.
- Preserve independent working directories for same-machine multi-instance testing.
- Keep multiplayer-only admission, readiness, and host/client rules distinct from single-player behavior.

### Task 1: Local map generation contract

**Files:** Modify `launcher_lib/ui/multiplayer_window.py`; add `tests/test_multiplayer_spawn_config.py`.

- [x] Add a test covering local map directives and `spawnmap.ini` scenario selection.
- [x] Implement one multiplayer helper that applies `RepairSell=0` and PVE sections from the local MIX and returns the generated path.
- [x] Include `map_section`, `auto_repair`, and `pve_mode` in synchronized settings; clients generate locally before `game_ready`.

### Task 2: Multiplayer participant generation

**Files:** Modify `launcher_lib/ui/multiplayer_window.py`; extend `tests/test_multiplayer_spawn_config.py`.

- [x] Test AI count, shared GameID, map-capacity spawn positions, and alliance sections.
- [x] Generate human and active AI participants together, preserving each human's per-perspective `OtherN` data.
- [x] Resolve positions against map capacity and reject invalid duplicate assignments deterministically.
- [x] Write AIPlayers, handicaps, countries, colors, and alliance sections consistently for every participant.

### Task 3: Start-state recovery

**Files:** Modify `launcher_lib/ui/multiplayer_window.py`; extend `tests/test_mp_network_room_admission.py`.

- [x] Test the preparation/launch/cancel state transitions.
- [x] Add a client preparation-failed message and host handling.
- [x] Wrap host launch and restore state on timeout, preparation failure, or process launch exception.

### Task 4: TCP protocol hardening

**Files:** Modify `launcher_lib/core/mp_network.py`, `launcher_lib/ui/multiplayer_window.py`; add protocol tests.

- [x] Serialize writes per socket.
- [x] Validate configuration keys and enum/range values at the host boundary.
- [x] Replace second-resolution client IDs with UUID-based IDs.

### Task 5: UI state and obsolete ping removal

**Files:** Modify `launcher_lib/ui/multiplayer_window.py`; update focused UI tests if available.

- [x] Remove the delay column, ping timer, subprocess calls, and ping-only logging.
- [x] Make settings signal wiring idempotent across room recreation.
- [x] Broadcast readiness resets after host setting changes.

### Task 6: Chat and voice lifecycle

**Files:** Modify `launcher_lib/ui/multiplayer_window.py`, `launcher_lib/core/voice_chat.py`; add focused tests.

- [x] Escape chat text and enforce protocol-safe limits for lobby and room chat.
- [x] Surface voice thread initialization errors and wait for worker shutdown during cleanup.
