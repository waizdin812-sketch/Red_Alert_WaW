"""Shared WAW technology stages, distinct from the engine's TechLevel number.

Page references refer to doc/科技树.pdf. Gate buildings use the stage in the
first table column, not the earlier stage at which they can be constructed.
"""

# Generic prerequisites are alternatives, not a tier assignment to every member.
# In WAW TECH means barracks; BARRACKS/PROC/FACTORY mean war factories.
GROUP_TIERS = dict(power='T1', tech='T1', barracks='T1', proc='T1',
                   factory='T1', radar='T2', unitlock='T100')
GROUP_TIERS.update(cac01='T1', cap01='T1', cab01='T1', calr='T1',
                   caw01='T1', cak01='T1', cam01='T1', caf01='T1',
                   caa01='T2', cad01='T2', cat01='T3', cag01='T3', cas01='T4')
# These units are spawned by Yuri's support mechanics rather than built through
# a normal factory, but are still documented on the Yuri technology tree.
SPECIAL_TECH_TREE_UNITS = {'yrtrk': 'T4', 'yc1': 'T4', 'slav': 'T3'}
for _uid in 'garefn narefn yarefn gapile nahand yabrck gaweap naweap yaweap gayard nayard yayard'.split():
    GROUP_TIERS[_uid] = 'T1'

# (tier, PDF pages, actual rules IDs). Keep IDs here, never translated names.
GATE_EVIDENCE = (
    ('T1', '3,56,111', 'gacnst nacnst yacnst gapowr napowr yapowr gapile nahand yabrck gaweap naweap yaweap gayard nayard yayard'),
    ('T1.5', '4,8,56,84,88,111', 'gadept gadeptjp nadept naup nacnhand yagrnd nanos'),
    ('T2', '4,8,11,15,18,22,25,28,31,35,40,44,49,52,56,111',
     'amradr gaairc frar gerr sfr danr indr ausr brar ukr japr norr canr itar frer naradr gpad jppad rusguard tesla ivan shk v3 lthyd tthyd jihad tbomb hyd nbomb arbflag terror2 tivan sovmor'),
    ('T2.5', 'rulesmd', 'naairc'),
    ('T3', '4,8,56,111', 'gatech natech yatech gaspysat jpowr'),
    # Yuri's Psychic Sensor is the T2 detector for all three Yuri countries.
    # Keep this after the shared T3 satellite entries so the explicit stage wins.
    ('T2', 'rulesmd', 'yapsyt yapsyt2 yapsyt3 yapsyt4 yapsyt5 yapsyt6 yapsytu'),
    ('T3.5', '5,8,25,57,82,89', 'garobo garobojp gaeast nanrct nanrctb'),
    ('T4', '5,54,57,77,82,103,112', 'alliedcalab gaorep naplus uaab yrppt gaauto gatnksch1 gatnksch2 gatnksch3 gatnksch4 gatnksch5'),
    ('T5', '15,19', 'gatnksch1 gatnksch2 gatnksch3 gatnksch4 gatnksch5 gaauto'),
    ('T6', '50', 'gatimef cstnk'),
    ('T3.5', '53,77,102', 'eahosp eashop aaweap'),
    ('T4', '52,103', 'herofree herorevo'),
    ('T3', '69,70', 'aate'),
    ('T3.5', '70,71', 'nakash'),
    ('T1', '27,28', 'dtruckup'),
    ('T2', '27,28', 'daatnkup'),
    ('T3', '28,29', 'naafup rocketlup'),
    ('T5', '5,8,12,15,19,23,25,29,33,38,41,46,50',
     'gahigh gatimef gatemp gaorep latflag'),
    ('T4', '23,36', 'gainc gacamp'),
    ('T5', '54,57,61,66,71,74,85,89,92,94,100,103,106,112,114,117',
     'eanweap eagweap naindp naindplt natemp nadefend narepair naauto naautoall nactc yabios yafort yrcc htnkd k234 ktiger lowewt pz38t'),
    ('T3.5', '89', 'naautok naautom naautov'),
    ('T3.5', 'various', 'napsis'),
    # NAPSIS is the Yuri Psychic Sensor (心灵感应器), a T2 building.
    # This explicit later entry overrides the historical generic T3.5 mapping.
    ('T2', 'rulesmd', 'napsis'),
    # Soviet paratrooper base and its selectable upgrade variants.
    ('T3.5', 'various', 'napara napara1 napara2 napara3 napara4 napara5 napara6 napara7 napara8 napara9'),
    ('T2', 'various', 'ccomand engineer jihad terror2 tivan sovmor arbflag'),
    ('T1', 'various', 'gareina2 gareinl2 dtruckup mshtk cbtr90 cchntnk aarobon robo2n'),
    ('T2', 'various', 'gareinh2 daatnkup ats ukf zepukr jumpjet maacar2 cmcav clthyd ctthyd'),
    ('T3', 'various', 'gareink2 naafup rocketlup kuby serobon svship czep cztz ztz2 ckwhale'),
    ('T3', 'rulesmd', 'jumpjet'),
    ('T4', 'various', 'gareinf2 namisl ldml zepcarrier cdongfeng dongfeng2 cdred aaweap cdk dredara gatekefr autofv naoild natek autohtk'),
    ('T4', 'various', 'naplus'),
    ('T4', 'various', 'gacamp gainc'),
    ('T3', 'various', 'sboat prisba'),
    ('T4', 'various', 'svship'),
    ('T4', 'various', 'ukrflag'),
    ('T3', 'various', 'nakash'),
    ('T2', 'various', 'tnkhtk ssshp2'),
    # British progression variants are explicitly staged on PDF p. 19.
    ('T1', '17,19', 'ukltnkf ukpickn'),
    ('T2', '18,19', 'ukhtnkf'),
    ('T3', '18,19', 'ukmtnkf'),
    # National emergency-readiness variants are not the base production gate.
    ('T2', '22', 'gapd'),
    ('T3', '22', 'gawd'),
    ('T4', '23,54', 'gaad gaoild'),
    # PDF explicitly annotates this carrier escort as moved to T3 (page 4).
    ('T3', '4', 'nimitz'),
    # Authoritative corrections from rulesmd prerequisite progression.
    ('T1.5', '8', 'gadeptjp'),
    # Soviet airfield and its MiG attack aircraft are the T2.5 gate.
    ('T2.5', '82', 'naab mk mka mkb'),
    ('T3.5', '53', 'eahosp'),
    ('T4', '52,103', 'herofree herorevo'),
    ('T5', '15,19', 'gatnksch1 gatnksch2 gatnksch3 gatnksch4 gatnksch5 gaauto'),
    ('T6', '50', 'gatimef cstnk'),
    # National T5 production buildings and WAW corrections.
    ('T5', 'rulesmd', 'naindp eagweap'),
    # Country sheets place these emergency/resource centers in the T5 gate row.
    ('T5', '21,23,35,38', 'gainc gacamp'),
    # The Ukrainian national flag is a T2 country gate (the generic ukrflag
    # entry above is used by unrelated variants and must not win here).
    ('T2', '81,83', 'ukrflag'),
    # Latin Confederation missile silos are the T5 national superweapon gate.
    ('T5', '93,96', 'nakash nakash2 nakash3'),
)


def build_tech_level_map(rules):
    return dict(GROUP_TIERS, **{uid: tier for tier, _, ids in GATE_EVIDENCE
                               for uid in ids.split()})


def compute_tech_level(unit_id, info, rules, tiers):
    """Resolve explicit gates or inherited prerequisites identically in both UIs."""
    if not info:
        return ''
    special = SPECIAL_TECH_TREE_UNITS.get(str(unit_id).lower())
    if special:
        return special

    def resolve(uid, current, visiting):
        if uid in tiers:
            return tiers[uid]
        if uid in visiting or not current:
            return ''
        visiting = visiting | {uid}
        levels = [resolve(p.strip().lower(), rules.get(p.strip().lower(), {}), visiting)
                  for p in current.get('prerequisite', '').split(',') if p.strip()]
        known = [level for level in levels if level]
        if known:
            return max(known, key=lambda level: float(level[1:]))
        # A normal available unit without a technology prerequisite is baseline.
        return 'T1' if not current.get('prerequisite', '').strip() else ''

    return resolve(str(unit_id).lower(), info, set())
