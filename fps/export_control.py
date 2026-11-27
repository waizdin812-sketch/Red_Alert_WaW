"""Resolve mind-control warheads against each map's INI overrides."""
import json
from pathlib import Path

from fps.map_sources import discover_maps
from fps.terrain import read_overlay
from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.formats.ini import parse_ini
from zizouqi.weapons import BASE_ARMORS, armor_modifiers, percentage, total_damage


def export(root, sources=None):
    archive = MixReader((root / "expandmd99.mix").read_bytes())
    rules = archive.findini("rulesmd.ini")
    live_fields = ("range", "minimumrange", "rof", "burst", "speed", "damage")
    defaults = {name: {key: values[key] for key in live_fields if key in values}
                for name, values in rules.items() if "warhead" in values and "projectile" in values}
    (root / "fps/godot/data/weapon-defaults.txt").write_text(json.dumps(defaults, separators=(",", ":")))
    art = archive.findini("artmd.ini")
    impact_names = json.loads((root / "fps/godot/data/impact-sprites.txt").read_text())
    catalog = {}
    profiles = []
    armor_tables = []
    demolition_delays = {}
    local_flags = {}
    lighting = {}
    skirmish_slots = {}
    low_bridges = {}
    high_bridges = {}
    for source in (sources if sources is not None else discover_maps(root)).values():
        raw = source.read_bytes()
        overrides = parse_ini(raw)
        light = overrides.get("lighting", {})
        lighting[source.name] = [float(light.get("ambient", 1)) * float(light.get(channel, 1))
                                 for channel in ("red", "green", "blue")]
        lighting[source.name].extend(float(light.get(key, default)) for key, default in
                                     (("ambient", 1), ("ground", 0), ("level", 0)))
        basic = overrides.get("basic", {})
        if basic.get("multiplayeronly") in ("1", "yes", "true"):
            owners = {entry.partition(",")[0].strip() for kind in ("infantry", "units", "aircraft", "structures")
                      for entry in overrides.get(kind, {}).values()}
            if owners <= {"neutral"}:
                skirmish_slots[source.name] = int(basic.get("maxplayer") or 8)
        overlays = read_overlay(raw, b"overlaypack")
        frames = read_overlay(raw, b"overlaydatapack")
        # FinalAlert places these undamaged spans and endpoints in three lanes.
        # Each overlay byte is a list ordinal, independent of the numbered INI key.
        names = rules["overlaytypes"] | overrides.get("overlaytypes", {})
        intact = {f"{prefix}{n:02}" for prefix in ("lobrdg", "lobrdb")
                  for n in (1, 2, 3, 4, 10, 11, 12, 13, 19, 21, 23, 25)}
        high_spans = {}
        deck = []
        for ordinal, name in enumerate(names.values()):
            elevated = name in ("bridge1", "bridge2", "bridgeb1", "bridgeb2")
            if (not elevated and name not in intact) or ordinal >= 255 or not frames:
                continue
            code = bytes([ordinal])
            cell = overlays.find(code)
            while cell >= 0:
                if elevated:
                    high_spans.setdefault(name, []).append([cell, frames[cell]])
                elif frames[cell] <= 2:
                    deck.append(cell)
                cell = overlays.find(code, cell + 1)
        low_bridges[source.name] = sorted(deck)
        high_bridges[source.name] = high_spans
        flags = {}
        for key, entry in overrides.get("variablenames", {}).items():
            _, _, initial = entry.rpartition(",")
            flags[key] = initial.strip().lower() in ("1", "yes", "true")
        local_flags[source.name] = flags
        combat = rules.get("combatdamage", {}) | overrides.get("combatdamage", {})
        demolition_delays[source.name] = float(combat.get("c4delay",0.03)) * 60
        ids = dict(rules["warheads"], **overrides.get("warheads", {}))
        armors = list(BASE_ARMORS) + list((rules.get("armortypes", {}) | overrides.get("armortypes", {})).values())
        colors = rules.get("colors", {}) | overrides.get("colors", {})
        house_colors = {}
        for house in (rules["countries"] | overrides.get("countries", {})).values():
            country = rules.get(house, {}) | overrides.get(house, {})
            hsv = colors.get(country.get("color", ""))
            if hsv:
                house_colors[house] = hsv
        profile = {"temporal": {}, "house_colors": house_colors, "deployed_damage": {}}
        profile["orb_fragments"] = {}
        profile["impact_animations"] = {}
        for parent in ("chiefballp", "anayigunp"):
            orb = rules[parent] | overrides.get(parent, {})
            fragment_id = orb.get("shrapnelweapon", "")
            fragment = rules.get(fragment_id, {}) | overrides.get(fragment_id, {})
            warhead_id = fragment.get("warhead", "")
            fragment_head = rules.get(warhead_id, {}) | overrides.get(warhead_id, {})
            projectile_id = fragment.get("projectile", "")
            projectile = rules.get(projectile_id, {}) | overrides.get(projectile_id, {})
            profile["orb_fragments"][parent] = dict(count=int(orb.get("shrapnelcount", 0)),
                range=float(fragment.get("range", 0)), speed=float(fragment.get("speed", 100)),
                warhead=warhead_id, arcing=projectile.get("arcing") == "yes", image=projectile.get("image", ""),
                air=projectile.get("aa", "no") == "yes",
                ground=projectile.get("ag", "yes") == "yes",
                hits={armor: total_damage(int(fragment.get("damage", 0)), scale,
                                          maximum=int(combat.get("maxdamage", 10000)))
                      for armor, scale in armor_modifiers(fragment_head, armors).items()})
        system_id = "lyudmilabulletsys"
        system = rules.get(system_id, {}) | overrides.get(system_id, {})
        particle_id = system.get("holdswhat", "")
        particle = rules.get(particle_id, {}) | overrides.get(particle_id, {})
        particle_head = particle.get("warhead", "")
        head = rules.get(particle_head, {}) | overrides.get(particle_head, {})
        profile["impact_particles"] = {system_id: dict(
            damage=int(particle.get("damage", 0)), warhead=particle_head,
            blast=dict(radius=float(head.get("cellspread", 0)), edge=percentage(head.get("percentatmax")),
                       modifiers=armor_modifiers(head, armors), maximum=int(combat.get("maxdamage", 10000))))}
        animation = art.get("rmanexp2", {})
        pulse = rules.get(animation.get("warhead"), {}) | overrides.get(animation.get("warhead"), {})
        profile["repair_pulse"] = dict(animation="rmanexp2", radius=float(pulse.get("cellspread", 0)),
                                       damage=int(animation.get("damage", 0)), immunity=pulse.get("immunitytype", ""),
                                       modifiers=armor_modifiers(pulse, armors), edge=percentage(pulse.get("percentatmax")))
        detonation = combat.get("ivanwarhead", "ivanwh")
        head = rules.get(detonation, {}) | overrides.get(detonation, {})
        damage = int(combat.get("ivandamage", 0))
        maximum = int(combat.get("maxdamage", 10000))
        modifiers = armor_modifiers(head, armors)
        profile["ivan_charge"] = dict(delay=int(combat.get("ivantimeddelay", 0)), damage=damage,
            flicker=int(combat.get("ivaniconflickerrate", 8)),
            blast=dict(radius=float(head.get("cellspread", 0)), edge=percentage(head.get("percentatmax")),
                       modifiers=modifiers, maximum=maximum),
            hits={armor: total_damage(damage, scale, maximum=maximum) for armor, scale in modifiers.items()},
            planting={}, disarm=[])
        profile["erase_below"] = {}
        profile["damage_filters"] = {}
        profile["max_damage"] = maximum
        profile["armor_modifiers"] = {}
        for code in ids.values():
            section = rules.get(code, {}) | overrides.get(code, {})
            profile["armor_modifiers"][code] = armor_modifiers(section, armors)
            allies = section.get("affectsallies", "yes") not in ("no", "false", "0")
            immunity = section.get("immunitytype", "")
            if not allies or immunity:
                profile["damage_filters"][code] = dict(allies=allies, immunity=immunity)
            if section.get("erasing") in ("yes", "true", "1") and "erasingbelowhealth" in section:
                profile["erase_below"][code] = percentage(section["erasingbelowhealth"])
            if section.get("bombdisarm") == "yes":
                profile["ivan_charge"]["disarm"].append(code)
            if section.get("ivanbomb") == "yes":
                profile["ivan_charge"]["planting"][code] = section.get("immunitytype", "")
            anim = section.get("animlist", "")
            if anim in impact_names:
                profile["impact_animations"][code] = anim
            deployed = percentage(section.get("damage.deployed", section.get("deployeddamage")))
            if deployed != 1:
                profile["deployed_damage"][code] = deployed
            if section.get("temporal") in ("yes","true","1"):
                profile["temporal"][code] = [armor for armor, value in armor_modifiers(section, armors).items() if value > 0]
            if section.get("mindcontrol") in ("yes","true","1"):
                profile[code] = dict(permanent=section.get("ispermacontrolled") in ("yes","true","1"),
                                     armors=[armor for armor, value in armor_modifiers(section, armors).items() if value > 0])
        general = rules.get("general", {}) | overrides.get("general", {})
        profile["warp_in"] = general.get("warpin", "warpin")
        profile["building_types"] = list((rules["buildingtypes"] | overrides.get("buildingtypes", {})).values())
        profile["self_heal_minutes"] = float(general.get("repairrate", 0))
        profile["veteran_modifiers"] = {ability: float(general.get(key, 1))
                                        for ability, key in (("stronger", "veteranarmor"),
                                                             ("firepower", "veterancombat"),
                                                             ("faster", "veteranspeed"),
                                                             ("rof", "veteranrof"))}
        profile["release_oldest"] = general.get("multimindcontrol.releasevictim", "no")
        if profile not in profiles:
            profiles.append(profile)
        catalog[source.name] = profiles.index(profile)
    for profile in profiles:
        table = profile.pop("armor_modifiers")
        if table not in armor_tables:
            armor_tables.append(table)
        profile["armor_table"] = armor_tables.index(table)
    (root / "fps/godot/data/control.txt").write_text(json.dumps(dict(maps=catalog, lighting=lighting, skirmish_slots=skirmish_slots, profiles=profiles, armor_tables=armor_tables, demolition_delays=demolition_delays, local_flags=local_flags, low_bridges=low_bridges, high_bridges=high_bridges), separators=(",",":")))


if __name__ == "__main__":
    export(Path(__file__).resolve().parents[1])
