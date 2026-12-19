"""Compare archived perspectives of the same match; never infer delivery."""
import configparser
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = {'name', 'side', 'color', 'isspectator', 'host', 'port'}
IDENTITY = ('name', 'side', 'color', 'isspectator')


def read_ini(path):
    ini = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=(';',))
    ini.read_string(path.read_text(encoding='utf-8-sig'))
    return ini


def audit(paths):
    entries = [(str(p.relative_to(ROOT)), read_ini(p)) for p in paths]
    groups = defaultdict(list)
    for path, ini in entries:
        if ini.has_option('Settings', 'GameID'):
            groups[ini['Settings']['GameID']].append((path, ini))
    results = []
    for game_id, group in groups.items():
        issues = []
        expected = []
        shared = []
        rosters = []
        for path, ini in group:
            others = [s for s in ini.sections() if re.fullmatch(r'Other\d+', s)]
            expected.append(1 + len(others))
            human_count = ini.getint('Settings', 'PlayerCount')
            ai_count = ini.getint('Settings', 'AIPlayers', fallback=0)
            if human_count != expected[-1]:
                issues.append(dict(file=path, issue='PlayerCount differs from human node count',
                                   declared=ini.getint('Settings', 'PlayerCount'), nodes=expected[-1]))
            shared.append({s: {k: v for k, v in ini[s].items()
                               if s != 'Settings' or k not in LOCAL}
                           for s in ini.sections() if s not in others})
            rosters.append(sorted(tuple(ini[s].get(k, '') for k in IDENTITY)
                                  for s in ['Settings'] + others))
        complete = len(group) == expected[0] and len(set(expected)) == 1
        if len(group) > 1:
            for index in range(1, len(group)):
                if shared[index] != shared[0]:
                    issues.append(dict(issue='Shared configuration mismatch', file=group[index][0]))
                if rosters[index] != rosters[0]:
                    issues.append(dict(issue='Human identity roster mismatch', file=group[index][0]))
            for path, ini in group:
                for section in ini.sections():
                    if not re.fullmatch(r'Other\d+', section):
                        continue
                    identity = tuple(ini[section].get(k, '') for k in IDENTITY)
                    matches = [other for _, other in group
                               if tuple(other['Settings'].get(k, '') for k in IDENTITY) == identity]
                    if len(matches) == 1 and (ini.getint(section, 'Port') & 65535) != (matches[0].getint('Settings', 'Port') & 65535):
                        issues.append(dict(issue='Peer port differs from remote local port', file=path, section=section))
        results.append(dict(game_id=game_id, files=[p for p, _ in group],
                            complete_perspectives=complete, issues=issues,
                            scope='INI consistency only; local IP, runtime key and packet delivery unverified'))
    return results


if __name__ == '__main__':
    results = audit(sorted((ROOT / 'tools/spawns').rglob('*.ini')))
    output = ROOT / 'doc/spawn_pair_audit.json'
    output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps([{k: v for k, v in result.items() if k != 'files'}
                      for result in results], ensure_ascii=False, indent=2))
