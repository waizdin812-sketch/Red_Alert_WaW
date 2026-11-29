"""Pure slot-layout rules for local skirmish matches."""


MAX_HOUSES = 8


def _singleplayer_ai_capacity(map_capacity, is_spectator):
    """Return how many AI houses fit after accounting for the local player."""
    try:
        capacity = int(map_capacity)
    except (TypeError, ValueError):
        capacity = MAX_HOUSES
    capacity = max(0, min(capacity, MAX_HOUSES))
    return capacity if is_spectator else max(0, capacity - 1)


def _ai_house_numbers(ai_count, is_spectator):
    """Return one-based Multi house numbers occupied by AI combatants.

    A single-player observer is a separate player node and does not reserve a
    Multi house. A regular local player occupies Multi1, while observer-mode
    AI can use all eight house slots.
    """
    try:
        count = int(ai_count)
    except (TypeError, ValueError):
        count = 0
    count = max(0, min(count, MAX_HOUSES))
    start = 1 if is_spectator else 2
    return list(range(start, start + count))
