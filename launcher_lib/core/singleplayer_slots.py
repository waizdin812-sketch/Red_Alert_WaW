"""Pure slot-layout rules for local skirmish matches."""


MAX_HOUSES = 8


def _singleplayer_ai_capacity(map_capacity, is_spectator):
    """Return how many AI houses fit after accounting for the local player."""
    try:
        capacity = int(map_capacity)
    except (TypeError, ValueError):
        capacity = MAX_HOUSES
    capacity = max(0, min(capacity, MAX_HOUSES))
    # Multi1 remains reserved in the spawn configuration in both modes.
    return max(0, capacity - 1)


def _ai_house_numbers(ai_count, is_spectator):
    """Return one-based Multi house numbers occupied by AI combatants.

    Multi1 is reserved for the local player slot, including observer mode.
    """
    try:
        count = int(ai_count)
    except (TypeError, ValueError):
        count = 0
    count = max(0, min(count, MAX_HOUSES - 1))
    return list(range(2, 2 + count))
