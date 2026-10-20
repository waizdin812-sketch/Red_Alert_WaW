"""Pure sequence helpers copied from launcher_lib.ui.tech_tree_media."""

# Fourth byte of each record at 0x7EAF7C in the current WAW executable.
# PlayAnim (0x51DA27..0x51DA44) copies it to StageClass Timer/Rate.
ACTION_NAMES = (
    'ready', 'guard', 'prone', 'walk', 'fireup', 'down', 'crawl', 'up',
    'fireprone', 'idle1', 'idle2', 'die1', 'die2', 'die3', 'die4', 'die5',
    'tread', 'swim', 'wetidle1', 'wetidle2', 'wetdie1', 'wetdie2', 'wetattack',
    'hover', 'fly', 'tumble', 'firefly', 'deploy', 'deployed', 'deployedfire',
    'deployedidle', 'undeploy', 'cheer', 'paradrop', 'airdeathstart',
    'airdeathfalling', 'airdeathfinish', 'panic', 'shovel', 'carry',
    'secondaryfire', 'secondaryprone')
ACTION_DELAYS = dict(zip(ACTION_NAMES, (
    0, 0, 6, 3, 1, 1, 1, 1, 1, 3, 3, 1, 1, 1, 1, 1, 3, 1, 3, 3, 1,
    1, 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 3, 1, 3, 1, 3, 4, 6, 3, 1, 1)))


def action_frame(action, elapsed, simulation_fps):
    delay = ACTION_DELAYS.get(action, 1)
    return int(max(0., elapsed)*simulation_fps/delay+1e-9) if delay else 0


def sequence_frames(value, direction, frame_count):
    fields = value.split(',')
    try:
        start, count, stride = (int(part.strip()) for part in fields[:3])
    except (ValueError, TypeError):
        return []
    if min(start, count, stride) < 0 or count == 0:
        return []
    start += direction * stride
    if start + count > frame_count:
        return []
    return list(range(start, start + count))
