"""Helpers for choosing a suitable default multiplayer game mode."""


def find_default_battle_mode_id(battle_modes):
    """Return the combat hard mode ID, falling back to the first available mode."""
    def rank(item):
        mode_id, info = item
        display = str(info.get('display_name', '')).casefold()
        metadata = ' '.join((str(info.get('gui_key', '')),
                             str(info.get('ini_file', '')))).casefold()
        display_match = ('作战' in display and '困难' in display)
        metadata_match = ('battle' in metadata and 'hard' in metadata)
        mode_key = (0, int(mode_id)) if str(mode_id).isdigit() else (1, str(mode_id))
        return (0 if display_match else 1 if metadata_match else 2, mode_key)

    if not battle_modes:
        return None
    return min(battle_modes.items(), key=rank)[0]
