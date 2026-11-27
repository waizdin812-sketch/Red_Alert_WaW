"""Compile WaW scenario data for the native Godot client (python -m fps.export_content)."""
import gzip
import json
from pathlib import Path
import struct
import re

from zizouqi.weapons import BASE_ARMORS, armor_modifiers, number, total_damage
from fps.content import Scenario
from fps.export_control import export as export_control
from fps.map_sources import discover_maps
from launcher_lib.core.config import PathConfig
from launcher_lib.utils.basereader import MixReader


def export_countries(root, out):
    rules = MixReader((root/"expandmd99.mix").read_bytes()).findini("rulesmd.ini")
    countries = PathConfig().country_mapping
    rows = [f"{info['eng'].lower()}\t{name}" for name, info in countries.items()]
    heroes = [code for code in rules['infantrytypes'].values()
             if rules.get(code, {}).get('armor') == 'heroinf'
             and rules[code].get('requiredhouses') and not code.endswith('ai')]
    (out/'heroes.txt').write_text('\n'.join(heroes), encoding='utf8')
    (out/'countries.txt').write_text('\n'.join(rows), encoding='utf8')


def export_map_menu(out, sources):
    from launcher_lib.utils.formats.ini import parse_ini

    menu = {}
    for source in sources.values():
        basic = parse_ini(source.read_bytes()).get("basic", {})
        menu[source.name] = basic.get("multiplayeronly") in ("1", "yes", "true")
    (out/"map-modes.txt").write_text(json.dumps(menu, separators=(",", ":")))


def scenario_teams(scene):
    teams = {}
    categories = {code: category for section, category in (
        ("infantrytypes", "infantry"), ("vehicletypes", "units"),
        ("aircrafttypes", "aircraft"), ("buildingtypes", "structures"))
        for code in scene.rules.get(section, {}).values()}
    for team_id in scene.map.get("teamtypes", {}).values():
        team = scene.rules.get(team_id, {})
        members = []
        for index, entry in scene.rules.get(team.get("taskforce"), {}).items():
            if not index.isdigit():
                continue
            count, code = (value.strip() for value in entry.split(",", 1))
            if code in categories:
                members.append(dict(count=int(count), unit_type=code, category=categories[code]))
        teams[team_id] = dict(settings=team, members=members,
                              script=scene.rules.get(team.get("script"), {}))
    return teams


def export(root, selected_maps=None):
    out = root/'fps/godot/data'
    export_countries(root, out)
    lang = MixReader((root/'langmd.mix').read_bytes()).findcsf('ra2md.csf')
    catalog = []
    sources = discover_maps(root)
    export_map_menu(out, sources)
    export_control(root, sources)
    for path in sorted(sources.values(), key=lambda item: (item.size >= 0, item.name)):
        catalog.append(path.name)
        if selected_maps is not None and path.name not in selected_maps:
            continue
        scene = Scenario(root, path)
        infantry = {}
        targets = {}
        hits = {}
        blasts = {}
        promoted_hits = {}
        firepower = number(scene.rules.get("general", {}).get("veterancombat"), 1)
        armors = list(BASE_ARMORS) + list(scene.rules.get('armortypes', {}).values())
        maximum = int(number(scene.rules.get('combatdamage', {}).get('maxdamage'), 10000))
        armaments = {}
        placed = {u.unit_type for u in scene.units}
        elite_types = {u.unit_type for u in scene.units if u.initial_veterancy >= 200}
        teams = scenario_teams(scene)
        for team in teams.values():
            if team["settings"].get("veteranlevel") == "3":
                elite_types.update(member["unit_type"] for member in team["members"])
        placed.update(member["unit_type"] for team in teams.values() for member in team["members"])
        for code in dict.fromkeys((*scene.infantry, *sorted(placed))):
            unit = scene.rules.get(code)
            if not unit:
                continue
            slots = {}
            slot_names = ['primary', 'secondary']
            if code in placed and unit.get('gunner') == 'yes':
                slot_names.extend(key for key in unit
                                  if key.startswith('weapon') and key[6:].isdigit())
            if code in elite_types or code in scene.infantry or unit.get('gunner') == 'yes':
                slot_names.extend(["elite" + name for name in slot_names])
            for slot in slot_names:
                weapon, properties = scene.weapon(code, slot)
                if not properties:
                    continue
                slots[slot] = dict(id=weapon, properties=properties)
                if weapon not in hits:
                    projectile = scene.rules.get(properties.get("projectile"), {})
                    targets[weapon] = dict(air=projectile.get("aa", "no") in ("yes","true","1"),
                                           ground=projectile.get("ag", "yes") in ("yes","true","1"))
                    warhead = scene.rules.get(properties.get('warhead', ''), {})
                    mods = armor_modifiers(warhead, armors)
                    spread = number(warhead.get('cellspread'))
                    if spread > 0:
                        blasts[weapon] = dict(radius=spread, edge=number(warhead.get('percentatmax'),1),
                                              modifiers=mods, maximum=maximum)
                    hits[weapon] = {armor: total_damage(int(number(properties.get('damage'))),
                                                        scale, maximum=maximum)
                                    for armor, scale in mods.items()}
                    base_damage = int(number(properties.get('damage')))
                    boosted = int(base_damage * firepower)
                    if base_damage > 0 and boosted != base_damage:
                        promoted_hits[weapon] = {armor: total_damage(boosted, scale, maximum=maximum)
                                                 for armor, scale in mods.items()}
            if code in placed:
                armaments[code] = slots
            if code not in scene.infantry:
                continue
            infantry[code] = dict(name=lang.get(unit.get('uiname'), {}).get('text') or code,
                                  unit=unit, slots=slots)
        player_house = scene.map.get("basic", {}).get("player", "")
        friendly_houses = {house.strip() for house in
                           scene.map.get(player_house, {}).get("allies", "").split(",")}
        friendly_houses.add(player_house)
        friendly_houses.discard("")
        title = scene.map.get("basic", {}).get("name", "").strip()
        title = "" if title in ("<none>", "none") else title
        mission = re.fullmatch(r"(all|sov|trn)([0-9]{2})[tsudl](md)?", Path(path.name).stem.lower())
        if not title and mission:
            label = "loadmsg:" + "".join(part or "" for part in mission.groups())
            title = lang.get(label, {}).get("text", "").strip()
        metadata = dict(title=title,projectile_targets=targets, flight_level=number(scene.rules.get("general", {}).get("flightlevel"),1500),
                        infantry=infantry, armaments=armaments, blasts=blasts, direct_hits=hits, promoted_hits=promoted_hits, placements=[vars(u) for u in scene.units],
                        player_house=player_house, friendly_houses=sorted(friendly_houses),
                        waypoints=scene.waypoints, map=scene.map.get('map', {}),
                        teams=teams, triggers=scene.map.get("triggers", {}),
                        events=scene.map.get("events", {}), actions=scene.map.get("actions", {}),
                        types={code:scene.rules.get(code,{}) for code in sorted(placed)})
        general = scene.rules.get("general", {})
        metadata["veterancy"] = dict(ratio=number(general.get("veteranratio"), 3),
                                     cap=int(number(general.get("veterancap"), 2)))
        encoded = json.dumps(metadata, ensure_ascii=False, separators=(',', ':')).encode()
        with gzip.GzipFile(str(out/(path.name+'.bin')), 'wb', mtime=0) as stream:
            stream.write(struct.pack('<I',len(encoded)))
            stream.write(encoded)
            for (x,y), tile in scene.terrain.items():
                stream.write(struct.pack('<HHiBBB',x,y,*tile))
    (out/'maps.txt').write_text('\n'.join(catalog), encoding='utf8')


if __name__ == '__main__':
    export(Path(__file__).resolve().parents[1])
