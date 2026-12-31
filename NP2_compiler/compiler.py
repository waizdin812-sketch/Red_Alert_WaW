"""Build a patched NPSE executable from the release image."""

import os
from pathlib import Path
import re
import shutil
import struct
import sys
from tempfile import TemporaryDirectory

from NP2_compiler.patch.ini_auto_loading_payload import pe_checksum
from NP2_compiler.patch.patch_exe import PATCHES, PatchExe


PATCH_DETAILS = {
    'observer_flags': ('观战侧栏新增国家国旗', '按国家 ID 显示 WAW 新增国家的国旗，使用内置旗帜，无需另装资源。原版国家保持原有显示。'),
    'sidebar_rows': ('高分辨率建造栏越界修复', '每个分类最多同时显示 30 行，更多选项可滚动查看。保留游戏分辨率，防止 2560×1600 等分辨率开局崩溃。'),
    'rocker_owner': ('掀翻伤害归属', '弹头 RockerFromWarhead=yes 记录最近一次 Rocker 或 DirectRocker 来源，最多保留 150 帧。'),
    'team_sensor': ('AI 小队共用心灵探测线', '每次绘制时同一 AI 小队仅显示首条符合探测条件的线，玩家单位保持原样。'),
    'spawn_cloak': ('隐身时保留母舰与子机关系', '母舰暂时隐身时保留子机和导弹的归属，真正删除时仍解除关联。'),
    'missile_waypoint': ('限制导弹路径点攻击', '导弹类子机攻击已落地的战机或飞行兵时锁定当前地格，避免追向路径点。'),
    'ai_airstrike_stop': ('AI 移动时禁用空袭引导', 'AI 使用 Airstrike 弹头时遵守武器 FireWhileMoving=no。'),
    'upgrade_limit': ('建筑插件数量限制', '正数 BuildLimit 同时检查已安装在本方建筑上的插件数量。'),
    'shift_limit': ('Shift 批量建造数量修正', '正数 BuildLimit 下避免在产单位重复计数，保留排队和已出厂单位的限制。'),
    'super_limits': ('超武费用、次数与 AI 难度', '超武段 Cost、ActionLimit、OverallActionLimit 默认为 0，ActionDifficulty 默认 1,1,1（简单、中等、困难）。'),
    'promoted_sound': ('自定义升级语音', '单位或建筑段设置 PromotedSound=EVA_Name，由 gamemd.exe 原生播放指定 EVA 语音，不需要 Ares 或 DLL。'),
    'jump': ('跳过启动菜单', '直接进入启动器指定的单机、联机或战役流程。'),
    'fix_rng': ('固定对局随机种子', '读取 spawn.ini 中的 DeterministicRNG 和种子设置，用于复现对局。'),
    'ini_auto_loading': ('运输单位自动装载乘员', '按单位规则里的 AutoLoad 和 AutoLoadInf / AutoLoadUnit，在载具生产时自动装入指定步兵或车辆。'),
    'animation_damage_record': ('延迟伤害归属', '动画 AnimeFromWarhead=yes，动画碎片或体素碎片 DebrisFromWarhead=yes，rulesmd.ini 武器段 RadFromWeapon=yes。死亡碎片归属产生碎片的单位，来源阵亡后只保留阵营。默认关闭。'),
    'fix_invisible': ('隐形传感器残留修复', '修复移动、显隐或读档后留下的错误传感器覆盖。'),
    'ai_trigger_modify': ('电脑玩家行为修复', '防御塔被摧毁后全图召回能对付入侵者的部队，包括基洛夫。普通建筑被摧毁后求援，优先生产能反制来敌的重装编组。遇险时空闲兵营、重工和机场可补单。盟军留守部分兵力，其余援军先到战区再选敌。可移动射击的载员与车体一起计算火力和射程，空车尝试补员，未满载也能回防。解围后尽量恢复任务。900 帧内损失三座建筑进入最高警报。步兵和战车进入射程后优先停车开火，射程占优时提前后撤，联合进攻和支援途中也会控制距离。保留拦截、限制追击、避开受损路段和守家逻辑。两家 AI 各派 10 至 24 个单位集结后共同进攻同一建筑。盟友基地遇险时优先增援，无法对空的单位连续三次规避失败后恢复原任务，并尝试呼叫本国附近空闲的防空单位。限制反复切换目标，受阻后尝试恢复原任务。无需修改 INI。'),
    'ai_traffic_jam': ('AI 堵车恢复', '电脑控制的步兵和地面单位在长时间卡住且命令反复变化时，会确定性地移动到附近空地，再恢复原命令。自动包含电脑玩家行为基础补丁。'),
    'infantry_mobile_deploy': ('步兵部署切换类型', '通过 InfantryDeployTo 配置部署后的步兵类型。'),
    'sensor_separation': ('分离反隐与反潜', '探测器设置 Sensors=yes 和 SensorsSight，用 SensorsAntiCloak 与 SensorsAntiSub 分别控制反隐与反潜，默认均为 yes。水下目标优先检查反潜。'),
    'ai_ignore_neutral': ('AI 忽略中立目标', 'AI 自主选敌时排除中立和无所属目标。'),
    'ai_superweapon_targeting': ('AI 超武选点修复', '修正隐形、潜水和特殊伪装目标受到的异常权重。'),
    'animation_infantry_owner': ('动画生成步兵归属', '在 art.ini 动画段设置 InfantryFromWarhead=yes，使该动画生成的中立步兵继承弹头来源所属。默认关闭。'),
    'equivalent_prerequisites': ('自定义等效建造条件', '支持 GenericPrerequisites 和 [General] PrerequisiteXXX 自定义建筑组。电脑玩家会按拥有的建筑逐项校验所有前置组，并同时检查 RequiredHouses 与 ForbiddenHouses。'),
    'country_hunter_seeker': ('子阵营猎手与释放建筑', '国家段 Hunter 指定猎手，HSBuildings 覆盖全局释放建筑，跳过未落地、建造中和出售中的建筑。'),
    'quiet_radiation': ('辐射不引发反击', '保留辐射击杀归属，跳过辐射伤害触发的单位和小队反击。归属需另选延迟伤害归属。'),
    'parachute_mutation': ('空降途中免疫突变', '空降或下落中的步兵免疫 InfDeath=9 突变弹头，落地恢复正常。'),
    'particle_faces': ('轨道炮粒子方向', '在 HoldsWhat 指向的粒子段设置 MultiFaceImage=yes，使用 32 方向 SHP。'),
    'infantry_Shield': ('步兵护盾', '提供可由规则配置的步兵护盾，属于实验功能。'),
    'build_limit_bonus': ('建筑增加建造上限', '通过 BuildLimitBonus.单位ID 配置建筑为所属方提供的建造名额。'),
    'stale_ai_candidate_guard': ('失效 AI 候选状态保护', '保护 AI 候选评估中的失效单位状态和越界查表。'),
    'psychic_sensor_line_guard': ('心灵探测线绘制保护', '处理虚线绘制过程中异常的缓冲区读取。'),
    'tesla_transport': ('磁暴载员射击修复', '修复载员开火后载具或乘员销毁时可能发生的崩溃。'),
    'animation_repair': ('旧版动画修复', '用于复现旧动画逻辑，与延迟伤害归属、动画生成步兵归属互斥。'),
    'np2_long_ini': ('AI 长列表读取修复', '扩展 AI 基地防御与力量单位列表的读取缓冲区，避免条目超过 128 字符后被截断。'),
    'powers_up_multiple': ('建筑插件多目标', '允许 PowersUpBuilding=ABC,XXX,YYY，让同一插件可安装到任一列出的目标建筑。'),
    'cameo_change': ('建筑替换单位图标', '建筑段可用 CameoChangeTo.单位ID 和 AltCameoChangeTo.单位ID，分别替换无星和一星图标。'),
    'only_show_cameo': ('仅展示单位图标', '单位段设置 OnlyShowCameo=yes 时保留图标和名称，但阻止点击生产。'),
    'building_unit_change': ('建筑转换单位与生产项', 'UnitChangeTo.源单位=目标单位 在建筑落地时转换人类玩家自己的步兵或地面车辆；ProductionChangeTo.源单位=目标单位 用己方建筑替换对应生产项，并继续按源单位检查建造条件。'),
    'paralyze_deselect': ('寄生定身取消选中与 CanDecloak', '寄生成功时若 Paralyzes=32767 则取消选中，仍可手动重选，并支持 Warhead CanDecloak=no 抑制受击破隐。CanDecloak 默认为 yes。'),
    'emp_passengers': ('EMP 停止载员射击', '弹头设置 PassengersEMP=yes 后，载具被 EMP 时同步停止其中乘员射击，缺省 no 保持原版行为。'),
    'cloak_immunity': ('免疫隐身升级', 'ImmuneToCloak=yes 同时阻止升级超武与工具箱赋予隐身，保留其他升级。'),
    'bounty_rules': ('防御塔与平民赏金', '防御塔沿用 GetsBounty、VeteranGetsBounty、EliteGetsBounty。平民受害者设置 CivilianBounty=yes 后允许结算。'),
    'strafe_retarget': ('战机连发中途换目标', 'IgnoresFirestorm=yes 的抛射体允许战机在连发中更换远处目标，保留本轮余弹。'),
    'temporal_legionnaire_ie': ('时空军团兵进入步兵坦克修复', '修复时空军团兵进入可载员射击的多功能变形单位后开火时，TemporalClass 指针为空引发的 IE。'),
    'temporal_target_guard': ('时空攻击目标失效修复', '防止步兵、车辆、飞机和建筑更新已失效的时空效果导致 IE（0051BB7D）。失效时解除冻结，保留目标。可与步兵坦克修复同时启用。'),
    'veteran_defenses': ('国家防御建筑老练等级', '国家段设置 VeteranDefenses=防御建筑ID列表 后，列表中的防御建筑出厂即为老练等级。'),
    'aa_underground_target': ('防空武器地下目标修复', '防空弹体不能攻击处于地下层的钻地单位，避免误伤其正上方地面单位。与 Ares.dll 同时加载时会和 Ares 的 0x6FC339 时空军团兵修复 Hook 冲突。'),
    'move_sound_when_idle': ('静止单位移动音控制', '单位段设置 MoveSoundWhenIdle=no 后，单位静止时不播放 MoveSound，优先于 IdleRate 的动画播放状态。'),
    'no_power_radar': ('断电后继续使用雷达', 'Radar=yes 的建筑额外设置 NoPowerRadar=yes 后，普通电力不足时仍保持雷达可用。'),
    'bunker_undeploy_eject': ('坦克碉堡收起时弹出乘员', 'Bunker 建筑开始收起时，先调用原生卸载逻辑，让其中的坦克移至可用相邻格。此补丁尚未完成游戏内专项验收。'),
    'container_weapon_bonus': ('载员与坦克碉堡独立加成', '载员容器可覆盖 OpenToppedRangeBonus 与 OpenToppedDamageMultiplier；坦克碉堡可覆盖 BunkerDamageMultiplier、BunkerROFMultiplier 与 BunkerWeaponRangeBonus。乘员 OpenToppedBonus=no 或碉堡乘员 BunkerBonus=no 可关闭对应加成。'),
    'chmcv_landing': ('扩展直升机落点预留修复', 'CHMCV 部署预览完成后恢复原有的落点预留，防止网络等待时本地鼠标检查改变选格。联机各端须同时启用。'),
}

# Install shared-hook patches in the same order as the reference build.
PATCH_ORDER = tuple(dict.fromkeys((*PATCH_DETAILS, *PATCHES)))
VERSION_FIELDS = (
    (0x4A8201, b'NPatch Special Edition 2.0 #359\0\0'),
    (0x4A8231, b'NPSE 2.0 #359\0\0'),
)


def release_image():
    if getattr(sys, 'frozen', False):
        return Path(sys._MEIPASS) / 'base' / 'gamemd.exe'
    return Path(__file__).resolve().parent / 'base' / 'gamemd.exe'


class ExportPatcher(PatchExe):
    def __init__(self, path, names):
        super().__init__(path)
        self.names = names

    def patch_names(self):
        names = list(self.names)
        if 'ai_traffic_jam' in names and 'ai_trigger_modify' not in names:
            names.insert(names.index('ai_traffic_jam'), 'ai_trigger_modify')
        return names


def export_game(source, destination, version, selected):
    if not re.fullmatch(r'[0-9]{1,4}', version):
        raise ValueError('请输入 1–4 位数字版本号。')
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if destination.suffix.lower() != '.exe':
        raise ValueError('导出文件须使用 .exe 扩展名。')
    if destination == source or (destination.exists() and destination.samefile(source)):
        raise ValueError('请选择与原始镜像不同的导出路径。')
    unknown = set(selected) - PATCHES.keys()
    if unknown:
        raise ValueError('未知补丁：' + ', '.join(sorted(unknown)))
    names = [name for name in PATCH_ORDER if name in selected and name in PATCHES]
    with TemporaryDirectory(prefix='.np2-', dir=destination.parent) as directory:
        staged = Path(directory) / 'gamemd.exe'
        shutil.copyfile(source, staged)
        patcher = ExportPatcher(staged, names)
        if not patcher.ensure():
            raise ValueError(patcher.last_error)

        data = bytearray(staged.read_bytes())
        for offset, original in VERSION_FIELDS:
            end = offset + len(original)
            if data[offset:end] != original:
                raise ValueError('无法确认原始 NPSE #359 版本字段。')
            new_value = original.split(b'#')[0] + b'#' + version.encode('ascii')
            data[offset:end] = new_value.ljust(len(original), b'\0')
        checksum_offset = struct.unpack_from('<I', data, 0x3C)[0] + 24 + 64
        struct.pack_into('<I', data, checksum_offset, pe_checksum(data, checksum_offset))
        staged.write_bytes(data)
        for name in names:
            if not PATCHES[name].is_applied(staged, strict=True):
                raise ValueError(f'版本号写入后，{name} 校验失败。')
        os.replace(staged, destination)
    return destination
