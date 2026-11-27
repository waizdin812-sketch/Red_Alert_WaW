"""INI weapon facts and damage arithmetic verified against the current EXE.

The full firing/targeting state machine is still being reconstructed. Preserve
raw sections here so unsupported behavior isn't erased at the asset boundary.
"""
import math
import struct
from .sequence import ACTION_DELAYS
from .ballistics import calculate_speed, LEPTONS_PER_CELL, _multiply_chop

BASE_ARMORS = ('none', 'flak', 'plate', 'light', 'medium', 'heavy',
               'wood', 'steel', 'concrete', 'special_1', 'special_2')
SIMULATION_FPS = 60


def number(value, default=0):
    try:
        result = float(value)
        return result if math.isfinite(result) else default
    except (TypeError, ValueError):
        return default


def percentage(value, default=1):
    if value is None:
        return default
    return number(str(value).rstrip('%'), default*100) / (100 if str(value).endswith('%') else 1)


def _float32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def total_damage(damage, multiplier, distance=0, spread=0, at_max=1, maximum=10000):
    """Port of 0x489180 including the custom-armor jump at 0xC29BB0.

    distance uses engine leptons (256 per cell). This is the raw damage
    helper, before victim-specific ReceiveDamage modifiers and immunities.
    """
    if not damage:
        return 0
    if damage < 0:
        return damage if distance < 8 else 0
    original = _float32(damage)
    edge = _float32(original * _float32(at_max))
    radius = int(_float32(spread)*256)
    if edge != original and radius:
        damage = int((original-edge)*(radius-distance)/radius+edge)
    return min(maximum, int(_multiply_chop(max(0, damage), multiplier)))


def firing_speed(weapon, distance_leptons):
    """0x773070, called by FireAt at 0x6FE53A for each target distance.

    Descriptor gravity is already adjusted for Floater. Steering projectiles
    keep the configured speed; nonsteering ones recalculate for this shot.
    """
    return calculate_speed(weapon['engine_speed'], distance_leptons,
        weapon['gravity'], weapon.get('projectile_rot', 0),
        has_projectile=weapon.get('has_projectile', True))


def degenerate_damage(damage, amount=0, limit=5):
    """0xC2FAF0: per-flight-frame Degenerates damage update.

    A positive DegenerateAmount selects the custom limit. Nonpositive amounts
    retain the original one-point decrement toward 5, regardless of limit.
    The caller only runs this on the continuing-flight path.
    """
    if amount <= 0:
        return damage-1 if damage > 5 else damage
    if damage <= limit:
        return damage
    reduced = (damage-amount+0x80000000) % 0x100000000-0x80000000
    return max(limit, reduced)


def armor_modifiers(warhead, armors):
    values = [percentage(value) for value in warhead.get('verses', '').split(',') if value]
    values = (values+[1.0]*11)[:11]
    extended = [percentage(value) for value in warhead.get('everses', '').split(',') if value]
    values += (extended+[1.0]*len(armors))[:len(armors)-11]
    return dict(zip(armors, values))


def compile_weapons(store, uid):
    unit = store.unit(uid)
    art = store.art.get(unit.get('image', uid), {})
    sequence = store.art.get(art.get('sequence', ''), {})
    armors = list(BASE_ARMORS)+list(store.rules.get('armortypes', {}).values())
    result = []
    slots = ['primary', 'secondary', 'eliteprimary', 'elitesecondary']
    if (unit.get('isgattling') in ('yes', 'true', '1')
            or number(unit.get('turretcount')) > 0):
        count = max(0, int(number(unit.get('weaponcount'))))
        slots += [prefix+'weapon'+str(index) for prefix in ('', 'elite')
                  for index in range(1, count+1)]
    for slot in slots:
        name = unit.get(slot)
        if not name:
            continue
        raw = store.rules.get(name, {})
        projectile = store.rules.get(raw.get('projectile', ''), {})
        warhead = store.rules.get(raw.get('warhead', ''), {})
        secondary = 'secondary' in slot
        action = 'secondaryfire' if secondary and 'secondaryfire' in sequence else 'fireup'
        frame_key = 'secondaryfire' if action == 'secondaryfire' else 'fireup'
        count = sequence.get(action, '0,1,0').split(',')
        damage = int(number(raw.get('damage')))
        gravity = int(number(store.rules.get('audiovisual', {}).get('gravity'), 3))
        floater = projectile.get('floater', '') in ('yes', 'true', '1')
        projectile_rot = int(number(projectile.get('rot')))
        engine_speed = calculate_speed(int(number(raw.get('speed'))),
            int(number(raw.get('range'))*LEPTONS_PER_CELL), gravity,
            projectile_rot, floater, raw.get('projectile', '') not in ('', 'none'))
        flh_key = 'secondaryfireflh' if secondary else 'primaryfireflh'
        if 'weapon' in slot:
            flh_key = slot.removeprefix('elite')+'flh'
        flh = art.get(('elite' if slot.startswith('elite') else '')+flh_key,
                      art.get(flh_key, '0,0,0'))
        result.append(dict(id=name, slot=slot, damage=damage,
            range=number(raw.get('range')), minimum_range=number(raw.get('minimumrange')),
            rof_frames=int(number(raw.get('rof'))), burst=max(1, int(number(raw.get('burst'), 1))),
            burst_delays=([int(number(unit.get('burstdelay'+str(i)), -1)) for i in range(4)]
                          if uid in store.rules.get('vehicletypes', {}).values() else []),
            use_rof_as_burst_delays=unit.get('userofasburstdelays', '').lower() in ('yes', 'true', '1'),
            action=action, fire_frame=int(number(art.get(frame_key))),
            frame_delay=ACTION_DELAYS[action],
            duration=max(1, int(number(count[1] if len(count)>1 else 1, 1)))*ACTION_DELAYS[action]/SIMULATION_FPS,
            modifiers=armor_modifiers(warhead, armors),
            cell_spread=number(warhead.get('cellspread')),
            percent_at_max=number(warhead.get('percentatmax'), 1),
            maximum=int(number(store.rules.get('combatdamage', {}).get('maxdamage'), 10000)),
            projectile=projectile.get('image', ''),
            has_projectile=raw.get('projectile', '') not in ('', 'none'),
            inviso=projectile.get('inviso', '') in ('yes', 'true', '1'),
            arm_frames=int(number(projectile.get('arm'))),
            acceleration=int(number(projectile.get('acceleration'), 3)),
            course_lock_duration=int(number(projectile.get('courselockduration'))),
            missile_rot_variation=number(store.rules.get('general', {}).get('missilerotvar'), .25),
            missile_safety_altitude=int(number(store.rules.get('general', {}).get('missilesafetyaltitude'), 500)),
            very_high=projectile.get('veryhigh', '') in ('yes', 'true', '1'),
            level=projectile.get('level', '') in ('yes', 'true', '1'),
            aa=projectile.get('aa', '') in ('yes', 'true', '1'),
            ag=projectile.get('ag', 'yes') in ('yes', 'true', '1'),
            subject_to_cliffs=projectile.get('subjecttocliffs', '') in ('yes', 'true', '1'),
            subject_to_walls=projectile.get('subjecttowalls', '') in ('yes', 'true', '1'),
            engine_speed=engine_speed, gravity=gravity*(.5 if floater else 1),
            speed=engine_speed*SIMULATION_FPS/LEPTONS_PER_CELL,
            arcing=projectile.get('arcing', '').lower() in ('yes', 'true'),
            vertical=projectile.get('vertical', '') in ('yes', 'true', '1'),
            dropping=projectile.get('dropping', '') in ('yes', 'true', '1'),
            inaccurate=projectile.get('inaccurate', '') in ('yes', 'true', '1'),
            airburst=projectile.get('airburst', '') in ('yes', 'true', '1'),
            proximity=projectile.get('proximity', '') in ('yes', 'true', '1'),
            ranged=projectile.get('ranged', '') in ('yes', 'true', '1'),
            lobber=raw.get('lobber', '') in ('yes', 'true', '1'),
            radial_fire_segments=int(number(unit.get('radialfiresegments'))),
            degenerates=projectile.get('degenerates', '') in ('yes', 'true', '1'),
            elasticity=number(projectile.get('elasticity'), .75),
            degenerate_amount=int(number(projectile.get('degenerateamount'))),
            degenerate_limit=int(number(projectile.get('degeneratelimit'), 5)),
            projectile_rot=projectile_rot,
            omni_fire=raw.get('omnifire', '') in ('yes', 'true', '1'),
            visceroid=any(unit.get(key, '') in ('yes', 'true', '1')
                          for key in ('smallvisceroid', 'largevisceroid')),
            beam=any(raw.get(key) in ('yes', 'true') for key in ('islaser', 'iselectricbolt', 'istesla')),
            muzzle=[value for value in raw.get('anim', '').split(',') if value],
            report=[value for value in raw.get('report', '').split(',') if value],
            explosion=[value for value in warhead.get('animlist', '').split(',') if value],
            raw=dict(weapon=dict(raw), projectile=dict(projectile), warhead=dict(warhead)),
            flh=flh,
            muzzle_flh=[int(number(value)) for value in (flh.split(',')+['0']*3)[:3]],
            muzzle_locomotor=unit.get('locomotor', ''),
            use_alternate_flh=unit.get('usealternateflh', '') in ('yes', 'true', '1'),
            turret_offset=int(number(art.get('turretoffset')))))
    return result


def rearm_frames(weapon, shots_fired, rng):
    """Normal rearm branch at 0x6FD04E, with index incremented by FireAt.

    Special continuous weapons and owner/veterancy ROF modifiers remain outside
    this helper. The RNG range is verified; Python's RNG is not the engine RNG.
    """
    if shots_fired >= weapon.get('burst', 1) or weapon.get('use_rof_as_burst_delays', False):
        return max(0, weapon.get('rof_frames', 0))
    delays = weapon.get('burst_delays', [])
    delay = delays[shots_fired-1] if 1 <= shots_fired <= len(delays) else -1
    return rng.randint(3, 5) if delay == -1 else max(0, delay)


def compile_gattling(unit):
    if unit.get('isgattling') not in ('yes', 'true', '1'):
        return None
    count = max(1, int(number(unit.get('weaponstages'), 1)))
    return dict(stages=[int(number(unit.get('stage'+str(i)))) for i in range(1, count+1)],
                elite_stages=[int(number(unit.get('elitestage'+str(i)),
                                        number(unit.get('stage'+str(i))))) for i in range(1, count+1)],
                rate_up=int(number(unit.get('rateup'), 1)),
                rate_down=int(number(unit.get('ratedown'), 1)),
                cyclic=unit.get('iscyclicgattling') in ('yes', 'true', '1'))


def gattling_update(value, stage, config, attacking, frames=1):
    """0x70DE70/0x70E000 with current EXE's cyclic patch at 0xC31A00."""
    stages = config['stages']
    if attacking:
        stage_value = value
        if value < stages[-1]:
            value += frames*config['rate_up']
        elif config['cyclic']:
            value, stage = 0, 0
            stage_value = 0
        if 0 <= stage < len(stages)-1 and stage_value >= stages[stage]:
            stage += 1
    else:
        amount = frames*config['rate_down']
        value = max(0, value-amount) if amount else 0
        if stage > 0 and value < stages[stage-1]:
            stage -= 1
    return value, stage


def turret_weapon_index(current):
    """SelectWeapon's multiple-turret non-gattling branch, 0x6F3360."""
    return 0 if current == -1 else current


def gunner_weapon_state(mode, turret_mapping, current_weapon=0, current_turret=0,
                        charge_turret=False):
    """0x70DC70: ordinary IFV state update used by Receive/RemoveGunner.

    The caller supplies the type's turret mapping. Charge turrets preserve
    both fields; this does not implement passenger or timed-bomb ownership.
    """
    if charge_turret:
        return current_weapon, current_turret
    index = mode if 0 <= mode < 18 else 0
    return index, turret_mapping[index]


def choose_weapon(weapons, armor, elite=False, gattling_stage=None, weapon_index=None):
    if weapon_index is not None and gattling_stage is None:
        slot = 'weapon'+str(turret_weapon_index(weapon_index)+1)
        normal = next((w for w in weapons if w['slot'] == slot), None)
        selected = (next((w for w in weapons if w['slot'] == 'elite'+slot), None)
                    if elite else None) or normal
        return (selected if selected and selected['damage'] > 0
                and selected['modifiers'].get(armor, 0) > 0 else None)
    candidates = [weapon for weapon in weapons if weapon['slot'].startswith('elite') == elite]
    if not candidates and elite:
        candidates = [weapon for weapon in weapons if not weapon['slot'].startswith('elite')]
    if gattling_stage is not None:
        slots = {('elite' if elite else '')+'weapon'+str(gattling_stage*2+i) for i in (1, 2)}
        candidates = [weapon for weapon in candidates if weapon['slot'] in slots]
    else:
        candidates = [weapon for weapon in candidates if 'weapon' not in weapon['slot']]
    return next((weapon for weapon in candidates
                 if weapon['damage'] > 0 and weapon['modifiers'].get(armor, 0) > 0), None)
