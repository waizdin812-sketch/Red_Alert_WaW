"""Country-specific build progression without captured enemy technology."""

import re


TYPE_KEYS = ('buildingtypes', 'infantrytypes', 'vehicletypes', 'aircrafttypes')
NON_PRODUCTION_UNITS = frozenset({'pzkts', 'pzktsat'})


def tokens(value):
    return [part.lower() for part in re.split(r'[,\s]+', str(value or '').strip()) if part]


def country_tree(rules, country):
    country = country.lower()
    types = {uid: kind for kind in TYPE_KEYS
             for uid in tokens(','.join(rules.get(kind, {}).values()))}
    sides = {side for side, houses in rules.get('sides', {}).items()
             if country in tokens(houses)}
    identities = {country} | sides

    def allowed(info):
        owners = set(tokens(info.get('owner')))
        required = set(tokens(info.get('requiredhouses')))
        forbidden = set(tokens(info.get('forbiddenhouses')))
        return (bool(owners & identities) and
                (not required or country in required) and country not in forbidden)

    def requires_stolen_tech(info):
        return any(tokens(info.get(field)) == ['yes']
                   for field in ('requiresstolenalliedtech',
                                 'requiresstolensoviettech',
                                 'requiresstolenthirdtech'))

    def is_infiltration_unit(info):
        # These units are granted by infiltration mechanics, not produced
        # through the owning country's normal technology progression.
        return tokens(info.get('infiltrate')) == ['yes']

    def buildable(info):
        try:
            return int(info.get('techlevel', '-1')) >= 0
        except ValueError:
            return False

    groups = {name: tokens(rules.get('general', {}).get('prerequisite' + name))
              for name in ('power', 'factory', 'barracks', 'proc', 'radar', 'tech')}
    groups.update({key: tokens(value) for key, value in
                   rules.get('prerequisitegroups', {}).items()})
    reachable = {uid for uid in types if allowed(rules.get(uid, {})) and
                 rules[uid].get('constructionyard') in ('yes', 'true', '1')}

    def satisfied(token, visiting=None):
        if token in reachable:
            return True
        visiting = set() if visiting is None else visiting
        if token in visiting:
            return False
        return any(satisfied(option, visiting | {token}) for option in groups.get(token, []))

    def requirements_met(info):
        normal = tokens(info.get('prerequisite'))
        override = tokens(info.get('prerequisiteoverride'))
        return (all(satisfied(p) for p in normal) or
                any(satisfied(p) for p in override))

    candidates = {uid for uid in types if uid not in NON_PRODUCTION_UNITS and
                  allowed(rules.get(uid, {})) and
                  buildable(rules[uid]) and
                  not requires_stolen_tech(rules[uid]) and
                  not is_infiltration_unit(rules[uid])}
    # German hero tanks are explicit WAW progression entries. Their unitlock
    # prerequisite describes the unlock mechanism, not a reason to hide them
    # from the Germany technology tree.
    candidates.update(
        uid for uid in types
        if uid in {f'gatnksch{i}' for i in range(1, 6)}
        and allowed(rules.get(uid, {}))
        and buildable(rules[uid])
    )
    # Fixed-point iteration handles generic prerequisites and cyclic dependencies.
    while True:
        reachable.update(uid for uid in candidates
                         if uid.startswith('gatnksch') and allowed(rules.get(uid, {})))
        additions = {uid for uid in candidates - reachable if requirements_met(rules[uid])}
        for uid in reachable:
            info = rules.get(uid, {})
            for field in ('deploysinto', 'undeploysinto', 'powersupunit'):
                for target in tokens(info.get(field)):
                    if target in types and allowed(rules.get(target, {})):
                        additions.add(target)
        additions -= reachable
        if not additions:
            break
        reachable.update(additions)
    return [(uid, types[uid], rules[uid]) for uid in sorted(candidates & reachable)]
