"""Pure multiplayer spawn.ini construction helpers."""

from pathlib import Path
import random as _random
import re
import configparser
import logging
import socket
import hashlib

# n2n supplies the virtual LAN. Every game listens on this UDP port;
# OtherN.Port must match the remote game's Settings.Port.
MULTIPLAYER_GAME_PORT = 1234


# Spawner writes both LAN saves and LAN autosaves to SAVEGAME.NET.
# Numbered backups also work. SaveGameName is a 60-byte native buffer.
def multiplayer_save_name(name):
    return isinstance(name, str) and re.fullmatch(
        r'[a-zA-Z0-9_-][a-zA-Z0-9_ .-]{0,54}\.net', name, re.I | re.ASCII) is not None


def check_multiplayer_save(root, name):
    if not multiplayer_save_name(name):
        raise ValueError('联机存档名无效，请使用 Saved Games 下的英文或数字 .NET 文件名')
    directory = Path(root) / 'Saved Games'
    path = directory / name
    if not path.is_file() or path.resolve().parent != directory.resolve():
        raise ValueError(f'缺少联机存档 Saved Games/{name}，请确认各端都有同一局同一进度的存档')
    with path.open('rb') as stream:
        header = stream.read(512)
    if len(header) < 512 or header[:8] != bytes.fromhex('D0CF11E0A1B11AE1'):
        raise ValueError(f'联机存档 {name} 文件头异常，请检查存档是否完整')


def check_received_save(root, content):
    if 'loadsavegame' not in content.lower():
        return None
    ini = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=(';',))
    ini.read_string(content)
    if not ini.getboolean('Settings', 'LoadSaveGame', fallback=False):
        return None
    if ini.get('Settings', 'SavedGameDir', fallback='Saved Games') != 'Saved Games':
        raise ValueError('联机存档目录无效')
    name = ini.get('Settings', 'SaveGameName', fallback='')
    check_multiplayer_save(root, name)
    return name


def validate_multiplayer_port(port=MULTIPLAYER_GAME_PORT, bind_ip='0.0.0.0'):
    """Check that the direct n2n UDP port can be bound before launch."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.bind((bind_ip, int(port)))
        return True
    except (OSError, ValueError) as exc:
        logging.error('[MP][UDP_PORT] unavailable bind=%s:%s error=%s', bind_ip, port, exc)
        return False
    finally:
        sock.close()


def validate_peer_routes(endpoints, expected_local_ip, timeout=1.0):
    """Report the local interface Windows selects for each n2n peer."""
    expected = str(expected_local_ip or '').strip()
    results = []
    for section, peer_ip, peer_port in endpoints or []:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(timeout)
            try:
                sock.connect((str(peer_ip), int(peer_port)))
                local_ip, local_port = sock.getsockname()
            finally:
                sock.close()
            item = dict(section=section, peer_ip=str(peer_ip), peer_port=int(peer_port),
                        local_ip=local_ip, local_port=local_port,
                        ok=bool(expected and local_ip == expected))
        except (OSError, TypeError, ValueError) as exc:
            item = dict(section=section, peer_ip=str(peer_ip), peer_port=str(peer_port),
                        local_ip='', local_port=0, ok=False, error=str(exc))
        results.append(item)
    logging.info('[MP][UDP_ROUTE] expected_local=%s routes=%s', expected, results)
    return results


def log_spawn_endpoints(content):
    """Record all peers without allowing diagnostic parsing to block launch."""
    try:
        ini = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=(';',))
        ini.read_string(content)
        endpoints = [(section, ini.get(section, 'Ip', fallback=''),
                      ini.get(section, 'Port', fallback=''))
                     for section in ini.sections() if re.fullmatch(r'Other\d+', section)]
        normalized = []
        for section in ini.sections():
            values = sorted((key.lower().strip(), value.strip())
                            for key, value in ini.items(section))
            normalized.append((section.lower(), values))
        fingerprint = hashlib.sha256(repr(normalized).encode('utf-8')).hexdigest()
        settings = ini['Settings'] if ini.has_section('Settings') else {}
        logging.info('[MP][SPAWN_ENDPOINTS] game_id=%s seed=%s players=%s ai=%s host=%s '
                     'local_port=%s tunnel=%s:%s fingerprint=%s endpoints=%s',
                     settings.get('gameid', ''), settings.get('seed', ''),
                     settings.get('playercount', ''), settings.get('aiplayers', ''),
                     settings.get('host', ''), settings.get('port', ''),
                     ini.get('Tunnel', 'Ip', fallback=''),
                     ini.get('Tunnel', 'Port', fallback=''), fingerprint, endpoints)
        return endpoints
    except (configparser.Error, ValueError, TypeError):
        logging.exception('[MP][SPAWN_ENDPOINTS] cannot parse spawn configuration')
        return None


def process_monitor_state(alive, was_seen, elapsed_seconds, grace_seconds=15):
    """Return the next process-monitor state without depending on Qt/psutil."""
    if alive:
        return 'running'
    if was_seen:
        return 'ended'
    if elapsed_seconds >= grace_seconds:
        return 'failed'
    return 'waiting'


def _decode_ini(data):
    for encoding in ('utf-8-sig', 'utf-8', 'gbk', 'latin-1'):
        try:
            return data.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    return data.decode('latin-1'), 'latin-1'


def apply_map_directives(map_bytes, auto_repair=False, pve_mode=False, mode_ini_bytes=None):
    """Apply map edits and embed the selected multiplayer mode rules."""
    if not auto_repair and mode_ini_bytes is None and not pve_mode:
        return map_bytes
    text, encoding = _decode_ini(map_bytes)
    if auto_repair:
        match = re.search(r'(?im)^\s*\[IQ\]\s*$', text)
        if match:
            start = match.end()
            next_section = re.search(r'(?im)^\s*\[[^\]]+\]\s*$', text[start:])
            end = start + (next_section.start() if next_section else len(text[start:]))
            section = text[start:end]
            if re.search(r'(?im)^\s*RepairSell\s*=', section):
                section = re.sub(r'(?im)^\s*RepairSell\s*=.*$', 'RepairSell=0', section)
            else:
                section = '\nRepairSell=0\n' + section
            text = text[:start] + section + text[end:]
        else:
            text = text.rstrip() + '\n\n[IQ]\nRepairSell=0\n'
    if mode_ini_bytes is not None:
        mode_text, _ = _decode_ini(mode_ini_bytes)
        if mode_text.strip():
            text = text.rstrip() + '\n\n' + mode_text.strip() + '\n'
    return text.encode(encoding)


def _positions(configs, capacity, rng):
    try:
        capacity = int(capacity)
    except (TypeError, ValueError):
        capacity = len(configs)
    if len(configs) > capacity:
        raise ValueError(f'地图最多支持 {capacity} 名参与者')
    explicit = {}
    for index, config in enumerate(configs):
        value = config.get('position', '随机')
        if value == '随机':
            continue
        try:
            pos = int(value)
        except (TypeError, ValueError):
            raise ValueError(f'出生点无效: {value}')
        if not 1 <= pos <= capacity:
            raise ValueError(f'出生点 {pos} 超出地图容量')
        if pos in explicit.values():
            raise ValueError(f'出生点 {pos} 重复')
        explicit[index] = pos
    available = [value for value in range(1, capacity + 1) if value not in explicit.values()]
    rng.shuffle(available)
    return [explicit.get(i) or available.pop() for i in range(len(configs))]


def build_spawn_ini_contents(players, ai_players, country_ids, color_ids, settings,
                             rng=None, game_id=None, seed=None):
    rng = rng or _random.Random()
    players = list(players)
    ai_players = list(ai_players)
    if not players:
        raise ValueError('房间内没有玩家')
    participants = [dict(item.get('config', {}), _id=pid, _name=item.get('name', pid),
                         _ip=item.get('ip', '')) for pid, item in
                    ((item.get('player_id'), item) for item in players)]
    missing_ips = [p.get('_id') for p in participants[:len(players)]
                   if not str(p.get('_ip', '')).strip()]
    if missing_ips:
        raise ValueError(f'房间玩家缺少 n2n 虚拟 IP: {missing_ips}')
    participants += [dict(item, _id=None, _name='AI', _ip='') for item in ai_players]
    observers = [i for i, config in enumerate(participants) if config.get('is_spectator', False)]
    combatants = [i for i in range(len(participants)) if i not in observers]
    positions = _positions([participants[i] for i in combatants], settings.get('map_maxplayers', len(combatants)), rng)
    position_by_participant = dict(zip(combatants, positions))
    if seed is None:
        seed = rng.randint(0, 2 ** 31 - 1)
    if game_id is None:
        game_id = rng.randint(10000, 99999)
    colors = {}
    used = set()
    for i, config in enumerate(participants):
        value = config.get('color', '随机')
        if value in color_ids:
            colors[i] = color_ids[value]
            used.add(colors[i])
    available = [value for value in color_ids.values() if value not in used]
    for i in range(len(participants)):
        if i not in colors:
            if not available:
                available = list(color_ids.values())
            colors[i] = available.pop(0)
    country_values = list(country_ids.values()) or [0]
    countries = [country_ids.get(config.get('country', '随机'), rng.choice(country_values))
                 for config in participants]
    teams = [config.get('team', '无') for config in participants]
    # Resolve unspecified teams consistently within the human and AI groups.
    # If someone in a group chooses a team, unspecified members of that group
    # follow the first explicit choice. When nobody in a group chooses a team,
    # retain the room default: humans team A and AI team B. For mixed explicit
    # choices, preserve every explicit choice and use a deterministic first
    # choice only for unspecified members.
    human_indices = [i for i in range(len(players)) if i not in observers]
    ai_indices = list(range(len(players), len(participants)))
    unspecified = ('', '无', '随机')
    team_order = ('A', 'B', 'C', 'D')
    explicit_human = [teams[i] for i in human_indices if teams[i] not in unspecified]
    explicit_ai = [teams[i] for i in ai_indices if teams[i] not in unspecified]

    if explicit_human:
        default_human = explicit_human[0]
    elif explicit_ai:
        default_human = next(
            (team for team in team_order if team not in explicit_ai), team_order[0])
    else:
        default_human = 'A' if ai_indices else None
    if default_human is not None:
        for i in human_indices:
            if teams[i] in unspecified:
                teams[i] = default_human

    if explicit_ai:
        default_ai = explicit_ai[0]
    elif ai_indices:
        human_anchor = next(
            (teams[i] for i in human_indices if teams[i] not in unspecified), 'A')
        default_ai = next(
            (team for team in team_order if team != human_anchor), team_order[0])
    else:
        default_ai = None
    if default_ai is not None:
        for i in ai_indices:
            if teams[i] in unspecified:
                teams[i] = default_ai
    result = {}
    host_ip = settings.get('host_ip', '127.0.0.1')
    # Engine house creation sorts all humans (including observers) by color,
    # then appends AI in room order. Reuse this mapping for every shared section.
    order = sorted(range(len(players)), key=lambda i: colors[i]) + ai_indices
    for local_index, local in enumerate(players):
        local_pid = local.get('player_id')
        local_is_observer = local_index in observers
        # The spawner's shared MultiN house array is ordered by game color,
        # then AI houses.  Local Settings/OtherN remain perspective based,
        # but every process must emit the same shared house numbering.
        local_spectator = 'True' if local_is_observer else 'False'
        lines = [
            '[Settings]', f'Name={local.get("name", local_pid)}',
            f'Scenario={settings.get("scenario", "spawnmap.ini")}',
            f'UIGameMode={settings.get("mode_display", "标准")}',
            f'UIMapName={settings.get("map_name", "")}',
            f'MapID={settings.get("map_section", "")}',
            f'PlayerCount={len(players)}', f'Side={countries[local_index]}',
            f'IsSpectator={local_spectator}', f'Color={colors[local_index]}',
            'CustomLoadScreen=Resources/l600s11.pcx', f'AIPlayers={len(ai_players)}',
            f'Seed={seed}', 'DeterministicRNG=No', f'DeterministicRNGSeed={seed}',
            'FrameSendRate=2', 'Protocol=0', f'GameID={game_id}',
            'Host=True' if local_pid == settings.get('host_player_id', players[0].get('player_id')) else 'Host=False',
            f'Port={MULTIPLAYER_GAME_PORT}',
            f'ShortGame={settings.get("short_game", "False")}',
            f'MCVRedeploy={settings.get("mcv_redeploy", "False")}',
            f'MultiEngineer={settings.get("multi_engineer", "False")}',
            'AlliesAllowed=True', 'BridgeDestroy=True',
            f'BuildOffAlly={settings.get("build_off_ally", "False")}',
            'Ra2Mode=False', 'DisableGameSpeed=False',
            f'Crates={settings.get("crates", "False")}', 'AutoSaveInterval=0',
            f'Credits={settings.get("credits", 10000)}',
            f'UnitCount={settings.get("unit_count", 0)}',
            f'GameSpeed={settings.get("game_speed", 2)}', 'Bases=Yes', 'FogOfWar=No',
            'SidebarHack=Yes', 'ReconnectTimeout=2800',
            f'Superweapons={settings.get("superweapons", "False")}',
            'AINamesByDifficulty=Yes', 'Observer.ShowAIOnSidebar=Yes',
            'SpecialHouseIsAlly=No', 'DefeatedBecomesObserver=Yes',
            f'GameMode={settings.get("game_mode", 3)}',
        ]
        if settings.get('save_game_name'):
            name = settings['save_game_name']
            if not multiplayer_save_name(name):
                raise ValueError('联机存档名无效')
            lines.extend(['LoadSaveGame=Yes', 'SavedGameDir=Saved Games', f'SaveGameName={name}'])
        if settings.get('mode_ini_file'):
            lines.append(f'MPModeIni={settings["mode_ini_file"]}')
        # A nonzero Tunnel.Port enables the CnCNet relay protocol. The room
        # host is not a relay: send directly to each player's n2n address.
        lines += ['', '[Tunnel]', 'Ip=0.0.0.0', 'Port=0', '', '[HouseCountries]']
        for house, participant in enumerate(order, 1):
            # Human countries come from [Settings]/[OtherN]; these fallback
            # entries are only meaningful for AI houses.
            if participant < len(players):
                continue
            lines.append(f'Multi{house}={countries[participant]}')
        lines += ['', '[HouseColors]']
        for house, participant in enumerate(order, 1):
            # Human colors come from [Settings]/[OtherN].
            if participant >= len(players):
                lines.append(f'Multi{house}={colors[participant]}')
        lines += ['', '[HouseHandicaps]']
        difficulty = {
            '上将：冷酷凶残': 0,
            '困难：冷酷凶残': 0,
            '中等：久经沙场': 1,
            '士官：初出茅庐': 2,
            # Compatibility with persisted room data using the old labels.
            '冷酷：困难上将': 0,
            '中校：久经沙场': 1,
        }
        for house, participant in enumerate(order, 1):
            # Handicaps describe AI difficulty. A remote human house must not
            # receive a handicap entry either.
            if participant >= len(players):
                value = difficulty.get(participants[participant].get('slot'), 0)
                lines.append(f'Multi{house}={value}')
        groups = {}
        for house, participant in enumerate(order, 1):
            if participant in observers:
                continue
            team = teams[participant]
            if team not in ('', '无', '随机'):
                groups.setdefault(team, []).append(house)
        for members in groups.values():
            if len(members) < 2:
                continue
            for member in members:
                words = ('One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven')
                lines.append(f'[Multi{member}_Alliances]')
                for word, ally in zip(words, (value for value in members if value != member)):
                    lines.append(f'HouseAlly{word}={ally - 1}')
                lines.append('')
        if observers:
            lines.append('[IsSpectator]')
            for house, participant in enumerate(order, 1):
                if participant in observers:
                    lines.append(f'Multi{house}=True')
            lines.append('')
        lines.append('[SpawnLocations]')
        # SpawnLocations belongs to the shared HouseConfig array. Keep its
        # numbering stable in every process; unlike [Settings]/[OtherN], it
        # must not be reordered around the local human.
        for house, participant in enumerate(order, 1):
            if participant in observers:
                continue
            lines.append(f'Multi{house}={position_by_participant[participant] - 1}')
        lines.append('')
        other = 1
        for participant in [i for i in range(len(players)) if i != local_index]:
            lines += [f'[Other{other}]', f'Name={participants[participant]["_name"]}',
                      f'Side={countries[participant]}',
                      f'IsSpectator={"True" if participant in observers else "False"}',
                      f'Color={colors[participant]}',
                      f'Ip={participants[participant]["_ip"]}',
                      f'Port={MULTIPLAYER_GAME_PORT}', '']
            other += 1
        result[local_pid] = '\n'.join(lines)
    return result
