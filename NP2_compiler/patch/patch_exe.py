"""gamemd.exe 补丁总调度器。

每项补丁独立放在同目录模块中；本类只负责根据配置检测、应用和复核。
"""

import logging
import time
from .patch_io import patch_lock, transient_error

from . import animation_repair, fix_rng, jumpover_list, ini_auto_loading, fix_invisible
from . import animation_damage_record
from . import ai_trigger_modify
from . import ai_traffic_jam
from . import infantry_mobile_deploy
from . import infantry_shield
from . import sensor_separation
from . import ai_ignore_neutral
from . import animation_infantry_owner
from . import ai_superweapon_targeting
from . import equivalent_prerequisites
from . import country_hunter_seeker
from . import tesla_transport
from . import build_limit_bonus
from . import stale_ai_candidate_guard
from . import psychic_sensor_line_guard
from . import np2_long_ini
from . import powers_up_multiple
from . import cameo_change
from . import only_show_cameo
from . import building_unit_change
from . import temporal_legionnaire_ie
from . import temporal_target_guard
from . import veteran_defenses
from . import no_power_radar
from . import aa_underground_target
from . import move_sound_when_idle
from . import bunker_undeploy_eject
from . import chmcv_landing, sidebar_rows, observer_flags
from . import container_weapon_bonus
from . import paralyze_deselect
from . import promoted_sound
from . import emp_passengers
from .combat_rules import bounty_rules, cloak_immunity, strafe_retarget
from .damage_guards import quiet_radiation, parachute_mutation
from .field_rules import particle_faces
from .combat_extensions import FEATURES


PATCHES = {
    **FEATURES,
    quiet_radiation.NAME: quiet_radiation,
    parachute_mutation.NAME: parachute_mutation,
    particle_faces.NAME: particle_faces,
    build_limit_bonus.NAME: build_limit_bonus,
    stale_ai_candidate_guard.NAME: stale_ai_candidate_guard,
    psychic_sensor_line_guard.NAME: psychic_sensor_line_guard,
    np2_long_ini.NAME: np2_long_ini,
    powers_up_multiple.NAME: powers_up_multiple,
    cameo_change.NAME: cameo_change,
    only_show_cameo.NAME: only_show_cameo,
    building_unit_change.NAME: building_unit_change,
    temporal_legionnaire_ie.NAME: temporal_legionnaire_ie,
    temporal_target_guard.NAME: temporal_target_guard,
    veteran_defenses.NAME: veteran_defenses,
    no_power_radar.NAME: no_power_radar,
    aa_underground_target.NAME: aa_underground_target,
    move_sound_when_idle.NAME: move_sound_when_idle,
    bunker_undeploy_eject.NAME: bunker_undeploy_eject,
    observer_flags.NAME: observer_flags,
    sidebar_rows.NAME: sidebar_rows,
    chmcv_landing.NAME: chmcv_landing,
    container_weapon_bonus.NAME: container_weapon_bonus,
    paralyze_deselect.NAME: paralyze_deselect,
    promoted_sound.NAME: promoted_sound,
    emp_passengers.NAME: emp_passengers,
    bounty_rules.NAME: bounty_rules,
    cloak_immunity.NAME: cloak_immunity,
    strafe_retarget.NAME: strafe_retarget,
    tesla_transport.NAME: tesla_transport,
    equivalent_prerequisites.NAME: equivalent_prerequisites,
    country_hunter_seeker.NAME: country_hunter_seeker,
    animation_infantry_owner.NAME: animation_infantry_owner,
    ai_superweapon_targeting.NAME: ai_superweapon_targeting,
    ai_ignore_neutral.NAME: ai_ignore_neutral,
    sensor_separation.NAME: sensor_separation,
    infantry_shield.NAME: infantry_shield,
    infantry_mobile_deploy.NAME: infantry_mobile_deploy,
    ai_trigger_modify.NAME: ai_trigger_modify,
    ai_traffic_jam.NAME: ai_traffic_jam,
    animation_damage_record.NAME: animation_damage_record,
    fix_invisible.NAME: fix_invisible,
    jumpover_list.NAME: jumpover_list,
    fix_rng.NAME: fix_rng,
    ini_auto_loading.NAME: ini_auto_loading,
    animation_repair.NAME: animation_repair,
}
DEFAULT_PATCH_LIST = ['jump', 'fix_rng', 'ini_auto_loading']


class PatchExe:
    """根据 ``patch_list`` 管理 gamemd.exe 的可选补丁。"""

    def __init__(self, exe_path, user_config=None, parent_widget=None):
        self.exe_path = exe_path
        self.user_config = user_config
        self.parent_widget = parent_widget
        self.last_error = ''

    def patch_names(self):
        if self.user_config is None:
            return list(DEFAULT_PATCH_LIST)
        configured = self.user_config.get("patch_list", None)
        if configured is None:
            return list(DEFAULT_PATCH_LIST)
        if not isinstance(configured, (list, tuple)):
            logging.warning("[PatchExe] invalid patch_list=%r; using defaults", configured)
            return list(DEFAULT_PATCH_LIST)
        names = (stale_ai_candidate_guard.NAME if str(name) == stale_ai_candidate_guard.LEGACY_NAME else str(name)
                 for name in configured)
        result = list(dict.fromkeys(names))
        if ai_traffic_jam.NAME in result and ai_trigger_modify.NAME not in result:
            result.insert(result.index(ai_traffic_jam.NAME), ai_trigger_modify.NAME)
        return result

    def _check(self, name):
        # Read errors are not evidence that a patch is absent.
        for attempt in range(3):
            try:
                return PATCHES[name].is_applied(self.exe_path, strict=True)
            except OSError as exc:
                if attempt == 2 or not transient_error(exc):
                    raise
                logging.warning('[PatchExe] read retry patch=%s attempt=%s error=%s', name, attempt + 1, exc)
                time.sleep(.2 * (attempt + 1))

    def ensure(self):
        self.last_error = ''
        try:
            with patch_lock(self.exe_path):
                return self._ensure_locked()
        except Exception as exc:
            self.last_error = '补丁文件处理失败：%s' % exc
            logging.exception('[PatchExe] path=%s', self.exe_path)
            return False

    def _ensure_locked(self):
        names = self.patch_names()
        unknown = [name for name in names if name not in PATCHES]
        for owner_patch in (animation_damage_record, animation_infantry_owner):
            if animation_repair.NAME in names and owner_patch.NAME in names:
                self.last_error = f'{owner_patch.NAME} 与 animation_repair 不能同时启用'
                return False
        if unknown:
            self.last_error = '未知补丁配置：' + ', '.join(unknown)
            return False
        modified = False
        if build_limit_bonus.NAME not in names and self._check(build_limit_bonus.NAME):
            result = build_limit_bonus.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'BuildLimit bonus removal failed')
                return False
            modified = True
        if stale_ai_candidate_guard.NAME not in names and self._check(stale_ai_candidate_guard.NAME):
            result = stale_ai_candidate_guard.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'AI sell IE patch removal failed')
                return False
            modified = True
        if (psychic_sensor_line_guard.NAME not in names
                and psychic_sensor_line_guard.is_applied(self.exe_path, strict=True, include_legacy=True)):
            result = psychic_sensor_line_guard.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'Psychic sensor line guard removal failed')
                return False
            modified = True
        if np2_long_ini.NAME not in names and self._check(np2_long_ini.NAME):
            result = np2_long_ini.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'AI long-list patch removal failed')
                return False
            modified = True
        if powers_up_multiple.NAME not in names and self._check(powers_up_multiple.NAME):
            result = powers_up_multiple.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'PowersUpBuilding multiple-target patch removal failed')
                return False
            modified = True
        for feature, label in (
                *((f, f.NAME) for f in FEATURES.values()),
                (quiet_radiation, 'Radiation retaliation'),
                (parachute_mutation, 'Parachute mutation'),
                (particle_faces, 'Particle facings'),
                (cameo_change, 'Cameo change'),
                (only_show_cameo, 'OnlyShowCameo'),
                (building_unit_change, 'Building unit change'),
                (temporal_legionnaire_ie, 'Temporal Legionnaire IE'),
                (temporal_target_guard, 'Temporal target guard'),
                (veteran_defenses, 'Veteran defenses'),
                (no_power_radar, 'NoPowerRadar'),
                (move_sound_when_idle, 'MoveSoundWhenIdle'),
                (bunker_undeploy_eject, 'Bunker undeploy ejection'),
                (observer_flags, "Observer flags"),
                (sidebar_rows, "Sidebar row limit"),
                (chmcv_landing, "CHMCV landing reservation"),
                (container_weapon_bonus, 'Container weapon bonuses'),
                (promoted_sound, 'PromotedSound'),
                (emp_passengers, 'PassengersEMP'),
                (paralyze_deselect, 'CanDecloak'),
                (bounty_rules, 'Bounty'),
                (cloak_immunity, 'ImmuneToCloak'),
                (strafe_retarget, 'Strafe retarget'),
                (aa_underground_target, 'AA underground target')):
            if feature.NAME not in names and self._check(feature.NAME):
                result = feature.remove(self.exe_path)
                if not result.get('success'):
                    self.last_error = result.get('message', label + ' removal failed')
                    return False
                modified = True
        if tesla_transport.NAME not in names and self._check(tesla_transport.NAME):
            result = tesla_transport.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'Tesla transport patch removal failed')
                return False
            modified = True
        if equivalent_prerequisites.NAME not in names and self._check(equivalent_prerequisites.NAME):
            result = equivalent_prerequisites.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'Equivalent prerequisite removal failed')
                return False
            modified = True
        for feature in (animation_repair, animation_infantry_owner, animation_damage_record):
            if feature.NAME not in names and feature.is_applied(self.exe_path, strict=True, include_legacy=True):
                result = feature.remove(self.exe_path)
                if not result.get('success'):
                    self.last_error = result.get('message', f'{feature.NAME} removal failed')
                    return False
                modified = True
        if country_hunter_seeker.NAME not in names and self._check(country_hunter_seeker.NAME):
            result = country_hunter_seeker.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'Country HunterSeeker removal failed')
                return False
            modified = True
        if ai_superweapon_targeting.NAME not in names and self._check(ai_superweapon_targeting.NAME):
            result = ai_superweapon_targeting.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'AI superweapon targeting removal failed')
                return False
            modified = True
        if ai_ignore_neutral.NAME not in names and self._check(ai_ignore_neutral.NAME):
            result = ai_ignore_neutral.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'AI neutral filter removal failed')
                return False
            modified = True
        if sensor_separation.NAME not in names and sensor_separation.is_applied(self.exe_path, strict=True):
            result = sensor_separation.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'Sonar patch removal failed')
                return False
            modified = True
        if infantry_shield.NAME not in names and self._check(infantry_shield.NAME):
            result = infantry_shield.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'Infantry shield patch removal failed')
                return False
            modified = True
        if infantry_mobile_deploy.NAME not in names and self._check(infantry_mobile_deploy.NAME):
            result = infantry_mobile_deploy.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'Infantry weapon-mode patch removal failed')
                return False
            modified = True
        if ai_traffic_jam.NAME not in names and self._check(ai_traffic_jam.NAME):
            result = ai_traffic_jam.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'AI traffic recovery removal failed')
                return False
            modified = True
        if ai_trigger_modify.NAME not in names and self._check(ai_trigger_modify.NAME):
            result = ai_trigger_modify.remove(self.exe_path)
            if not result.get('success'):
                self.last_error = result.get('message', 'AI patch removal failed')
                return False
            modified = True
        for name in names:
            if self._check(name):
                continue
            feature = PATCHES[name]
            for attempt in range(3):
                result = feature.apply(self.exe_path)
                if result.get('success'):
                    modified = True
                    break
                if not result.get('retryable') or attempt == 2:
                    self.last_error = '%s：%s' % (name, result.get('message', '补丁安装失败'))
                    logging.error('[PatchExe] path=%s reason=%s', self.exe_path, self.last_error)
                    return False
                logging.warning('[PatchExe] write retry patch=%s attempt=%s result=%s', name, attempt + 1, result)
                time.sleep(.2 * (attempt + 1))
                if self._check(name):
                    modified = True
                    break
        # No write means no second read window for already verified patches.
        if modified:
            for name in names:
                if not self._check(name):
                    self.last_error = '%s：补丁写入后复核失败，游戏文件不兼容或已被其他程序修改' % name
                    return False
        if self.user_config is not None:
            self.user_config.set('patch_list', names)
            self.user_config.save_if_dirty()
        logging.info('[PatchExe] patches complete: %s', ', '.join(names) or 'none')
        return True
