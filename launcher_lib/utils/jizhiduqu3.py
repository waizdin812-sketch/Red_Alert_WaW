import os
import time
import ctypes
import struct
from launcher_lib.utils.track_kill_value_hook3 import (
    KillValueMonitor, get_process_id, read_mem, read_float,
get_rank_name, VETERANCY_OFFSET, PROCESS_ALL_ACCESS, DeathHook,
)
from launcher_lib.utils.direct_kill_hook import DirectKillHook

'''
可能有用的地址：
玩家实时得分：[[0xA8022C]]+54e8
AI实时得分：[[0xA8022C]+4]+54e8

菜单码：
主选单：0 226
单人游戏：0 256
多人游戏：0 187
自己打开联机页面：4 188
进入别人打开的联机页面:3 189 (第一个数字可能是AI的个数？)

'''

class GameMemoryReader:
    # import psutil
    def __init__(self, process_name="gamemd.exe"):
        self.process_name = process_name
        self._timeline_unit_registry = {}
        self._timeline_pending_kills = []
        self._timeline_pending_deaths = []
        self._direct_kill_totals = {}
        self.address_list = {
            "object": 0x68022C, # object基址（包含了很多东西，比如玩家，AI）
            "player": 0x683D4C,  # 玩家基地址
        }
        self._kill_zombie_process(self.process_name)
        self._attach_process()
        self.random_set = False

    def reset_timeline_tracking(self):
        self._timeline_unit_registry.clear()
        self._timeline_pending_kills.clear()
        self._timeline_pending_deaths.clear()
        self._direct_kill_totals.clear()

    def _find_victim_by_last_attacker(
            self, attacker_address, units=None, kill_value=0,
            last_attacker_index=None):
        """Resolve a victim by the live TechnoClass attacker backlink.

        The veterancy hook sometimes exposes a zero/stale victim pointer. The
        game still writes the killer address to the victim's ``+0x1A0`` field,
        so scanning the units from the same snapshot provides a more useful
        address-to-address match than guessing from time alone.
        """
        if not attacker_address or self.pm is None:
            return {}
        if last_attacker_index is None:
            last_attacker_index = {}
            for unit in units or []:
                address = unit.get('address')
                if not address or address == attacker_address:
                    continue
                try:
                    last_attacker = self.pm.read_int(address + 0x1A0)
                except Exception:
                    continue
                if last_attacker:
                    last_attacker_index.setdefault(last_attacker, []).append(unit)
        matches = list(last_attacker_index.get(attacker_address, ()))
        if not matches:
            return {}

        # Prefer a dead/near-dead match, then the unit whose cost best fits
        # the veterancy value recorded by the kill hook.
        matches.sort(key=lambda unit: (
            0 if unit.get('current_health', 1) <= 0 else 1,
            abs(float(unit.get('cost', 0) or 0) - float(kill_value or 0)),
        ))
        return matches[0]

    def _read_unit_identity(self, address):
        """Read a unit's stable type name while its TechnoClass is still valid."""
        if not address or self.pm is None:
            return {}
        try:
            type_ptr = self.pm.read_int(address + 0x6C4)
            if not type_ptr or type_ptr <= 0x10000:
                return {}
            raw_name = self.pm.read_bytes(type_ptr + 0x24, 32)
            if not raw_name:
                return {}
            name = raw_name.split(b'\x00', 1)[0].decode('ascii', errors='ignore').strip()
            if not name:
                return {}
            cost = 0
            try:
                cost = self.pm.read_int(type_ptr + 0x610)
            except Exception:
                pass
            return {'address': address, 'name': name, 'cost': cost}
        except Exception:
            return {}

    # 不可用的进程状态集合：zombie（僵尸）和 stopped（挂起/崩溃）均视为不可用
    # _DEAD_STATUSES = {psutil.STATUS_ZOMBIE, psutil.STATUS_STOPPED}

    @staticmethod
    def _kill_zombie_process(process_name):
        """检测并强制终止同名不可用进程（zombie / stopped），避免 pymem 连上一个已死的进程
        
        只根据 status 判断，不依赖 exe 路径，
        避免因 AccessDenied 导致 exe_path 为空而误 kill 正常运行的进程。
        kill 后会等待进程真正消失（最多 3 秒），防止 _attach_process 立刻又连上尚未退出的进程。
        """
        import psutil
        killed_procs = []
        dead_statuses = {psutil.STATUS_ZOMBIE, psutil.STATUS_STOPPED}
        try:
            for proc in psutil.process_iter(['pid', 'name', 'status']):
                try:
                    if proc.info['name'] != process_name:
                        continue
                    if proc.info['status'] in dead_statuses:
                        proc.kill()
                        killed_procs.append(proc)
                        print(f"[GameMemoryReader] 已终止不可用进程({proc.info['status']}) {process_name} PID={proc.info['pid']}")
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception as e:
            print(f"[GameMemoryReader] _kill_zombie_process 出错: {e}")

        # 等待所有被 kill 的进程真正消失，最多等 3 秒
        # 避免 _attach_process 紧接着又连上尚未退出的进程
        for proc in killed_procs:
            try:
                proc.wait(timeout=3)
            except psutil.NoSuchProcess:
                pass  # 已消失，正常
            except psutil.TimeoutExpired:
                # 3秒后仍未退出，先确认是否是幽灵进程（psutil能枚举到但实际已消亡）
                pid = proc.pid
                if not psutil.pid_exists(pid):
                    # 幽灵进程，实际已消亡，直接跳过
                    continue
                # 进程真实存在但顽固，用 ctypes 强制终止
                try:
                    handle = ctypes.windll.kernel32.OpenProcess(0x0001, False, pid)  # PROCESS_TERMINATE
                    if handle:
                        ctypes.windll.kernel32.TerminateProcess(handle, 1)
                        ctypes.windll.kernel32.CloseHandle(handle)
                        print(f"[GameMemoryReader] 强制终止顽固进程 PID={pid}")
                        # time.sleep(0.5)  # 给系统一点时间回收
                    else:
                        print(f"[GameMemoryReader] 无法获取终止句柄，跳过 PID={pid}（可能是受保护进程）")
                except Exception as e:
                    print(f"[GameMemoryReader] 强制终止失败 PID={pid}: {e}")

        # 最终确认：检查是否还有同名不可用进程残留
        # 幽灵进程（pid_exists为False）视为已清除，不阻断后续连接
        dead_statuses = {psutil.STATUS_ZOMBIE, psutil.STATUS_STOPPED}
        still_alive = []
        for proc in killed_procs:
            try:
                if not psutil.pid_exists(proc.pid):
                    continue  # 幽灵进程，视为已清除
                if proc.status() in dead_statuses:
                    still_alive.append(proc.pid)
            except psutil.NoSuchProcess:
                pass  # 已消失，正常
        if still_alive:
            print(f"[GameMemoryReader] 警告：以下不可用进程未能终止（已绕过）: PIDs={still_alive}")

        return [p.pid for p in killed_procs]

    def _attach_process(self):
        """连接游戏进程，先用 psutil 筛出状态正常的 PID，再用 PID 直接连接。
        
        不依赖进程名让 pymem 自己查找，避免 pymem 连上同名的 stopped/zombie 进程。
        即使存在无法被 kill 的受保护僵尸进程，也能精准连上真正运行中的游戏进程。
        """
        import psutil
        # self._kill_zombie_process(self.process_name)
        dead_statuses = {psutil.STATUS_ZOMBIE, psutil.STATUS_STOPPED}
        target_pid = None
        for proc in psutil.process_iter(['pid', 'name', 'status']):
            try:
                if proc.info['name'] != self.process_name:
                    continue
                if proc.info['status'] in dead_statuses:
                    print(f"[GameMemoryReader] 跳过不可用进程({proc.info['status']}) PID={proc.info['pid']}")
                    continue
                # 找到第一个状态正常的目标进程
                target_pid = proc.info['pid']
                break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        if target_pid is None:
            self.pm = None
            return
        try:
            from pymem import Pymem
            self.pm = Pymem.__new__(Pymem)
            self.pm.open_process_from_id(target_pid)
            print(f"[GameMemoryReader] 已连接到游戏进程 PID={self.pm.process_id}")
        except Exception as e:
            print(f"[GameMemoryReader] 连接失败 PID={target_pid}: {e}")
            self.pm = None

    def _check_pid(self):
        """检查当前连接的进程是否仍然存活且是正确的游戏进程

        比 psutil.pid_exists 更严格：
        - 验证进程名是否仍为 self.process_name（防止 PID 复用）
        - 验证进程状态不是僵尸（防止僵尸进程误判为存活）

        重要：仅当进程确实已消失（NoSuchProcess）或 PID 复用（进程名改变）
        时才销毁 self.pm。临时性信号（STATUS_STOPPED、exe() 瞬时失败、psutil 异常）
        只返回 False，保留 self.pm 供下次重试，避免因 psutil 瞬态错误误判游戏退出。
        """
        if self.pm is None:
            return False
        try:
            import psutil
            pid = self.pm.process_id
            proc = psutil.Process(pid)
            # 1. 进程名必须匹配（防止 PID 复用给了其他进程）— 这是真正的致命错误
            if proc.name() != self.process_name:
                print(f"[GameMemoryReader] PID={pid} 进程名已变为 {proc.name()}，判定为 PID 复用，断开连接")
                self.pm = None
                return False
            # 2. 检查进程状态：zombie → 确实不可用，stopped → 可能是暂态暂不断开
            if proc.status() == psutil.STATUS_ZOMBIE:
                print(f"[GameMemoryReader] PID={pid} 状态为僵尸进程，断开连接")
                self.pm = None
                return False
            if proc.status() == psutil.STATUS_STOPPED:
                # STOPPED 在 Win 上可能是瞬时状态（加载画面、反调试等），
                # 不销毁 self.pm，交由调用方通过连续失败计数来确认
                return False
            # 3. 可执行文件路径检测：失败时不断开连接，仅返回 False
            try:
                exe_path = proc.exe()
                if not exe_path:
                    return False
                if not os.path.exists(exe_path):
                    return False
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                pass  # AccessDenied 保守认为存活
            return True
        except psutil.NoSuchProcess:
            # 进程确实已消失 → 这是唯一要销毁 self.pm 的异常路径
            self.pm = None
            return False
        except Exception:
            # psutil 瞬时异常（权限变动等）→ 不销毁 self.pm，交由调用方重试
            return False
        # 进程身份验证通过，追加轻量 pymem 句柄健康检查
        try:
            _ = self.pm.base_address
            return True
        except Exception:
            return False
    
    # _check_pymem 的周期深度检查间隔（秒），防止 PID 复用在轻量检查中漏检
    _LAST_DEEP_CHECK = 0

    def _check_pymem(self):
        """轻量 pymem 句柄健康检查，绝不销毁 self.pm。

        每 ~5 秒委派给 _check_pid() 做一次深度身份验证（防止 PID 复用），
        其余时间只读 base_address 做快速健康检查。

        与 _check_pid 的分工：
        - _check_pid:  进程存活 + 身份验证（权威裁决，高开销psutil，仅供状态机）
        - _check_pymem: pymem 句柄健康检查（轻量快速，供所有高频内存读取方法）
        """
        if self.pm is None:
            return False
        # 周期深度检查：每 ~5 秒委派到 _check_pid 做一次权威验证
        now = time.time()
        if now - self._LAST_DEEP_CHECK > 5.0:
            self._LAST_DEEP_CHECK = now
            return self._check_pid()
        # 轻量 pymem 句柄检查（从不销毁 self.pm）
        try:
            _ = self.pm.base_address
            return True
        except Exception:
            return False

    @staticmethod
    def parse_weapons_from_rules(rulesmd_value, artmd_value=None):
        """从 rulesmd_value 中解析所有武器节，返回武器信息字典

        参数:
            rulesmd_value: 已解析的 rulesmd 字典（键为节名，值为键值对字典）
            artmd_value:   已解析的 artmd 字典（可选，用于判断动画伤害）

        返回:
            dict: {weapon_name_lower: {'damage', 'rof', 'range', 'warhead', 'burst', 'speed',
                                       'has_radiation', 'radiation_type', 'has_anim_damage', 'anim_damage_list'}}
            键名统一转为小写，方便大小写不敏感查找

        辐射判断规则:
            - 武器节有 RadLevel > 0 → has_radiation=True
            - 弹头节有 Radiation=yes → radiation_type='custom'（自定义辐射弹头）
            - 有 RadLevel 但弹头无 Radiation=yes → radiation_type='vanilla'（原版辐射）

        动画伤害判断规则:
            - 武器节有 AnimList=xxx（非空）→ 去 artmd 查对应动画
            - 动画节有 Damage > 0 且有 Warhead → has_anim_damage=True
        """
        if not rulesmd_value:
            return {}

        # 预先构建弹头辐射查找表：{warhead_name_lower: True/False}
        warhead_radiation_cache = {}
        for section_name, section_data in rulesmd_value.items():
            if not isinstance(section_data, dict):
                continue
            rad_val = str(section_data.get('Radiation', 'no')).strip().lower()
            if rad_val == 'yes':
                warhead_radiation_cache[section_name.lower()] = True

        # 预先构建 artmd 动画伤害查找表：{anim_name_lower: {'damage': int, 'warhead': str}}
        anim_damage_cache = {}
        if artmd_value:
            for section_name, section_data in artmd_value.items():
                if not isinstance(section_data, dict):
                    continue
                anim_warhead = str(section_data.get('Warhead', '')).strip()
                if not anim_warhead:
                    continue
                try:
                    anim_dmg = int(str(section_data.get('Damage', '0')).split(';')[0].strip())
                except (ValueError, TypeError):
                    anim_dmg = 0
                if anim_dmg > 0:
                    anim_damage_cache[section_name.lower()] = {
                        'damage': anim_dmg,
                        'warhead': anim_warhead,
                    }

        weapons = {}
        for section_name, section_data in rulesmd_value.items():
            if not isinstance(section_data, dict):
                continue
            # 武器节的特征：有 Damage 字段（或 ROF / Range / Warhead 之一）
            if 'Damage' not in section_data and 'ROF' not in section_data and 'Warhead' not in section_data:
                continue
            try:
                damage_raw = section_data.get('Damage', '0')
                # Damage 可能是 "45;90" 这种格式（精英/普通），取第一个值
                damage = int(str(damage_raw).split(';')[0].strip())
            except (ValueError, TypeError):
                damage = 0
            try:
                rof = int(str(section_data.get('ROF', '0')).split(';')[0].strip())
            except (ValueError, TypeError):
                rof = 0
            try:
                range_ = float(str(section_data.get('Range', '0')).split(';')[0].strip())
            except (ValueError, TypeError):
                range_ = 0.0
            try:
                burst = int(str(section_data.get('Burst', '1')).split(';')[0].strip())
            except (ValueError, TypeError):
                burst = 1
            try:
                speed = int(str(section_data.get('Speed', '0')).split(';')[0].strip())
            except (ValueError, TypeError):
                speed = 0
            warhead = str(section_data.get('Warhead', '')).strip()

            # ── 辐射伤害判断 ──
            try:
                rad_level = int(str(section_data.get('RadLevel', '0')).split(';')[0].strip())
            except (ValueError, TypeError):
                rad_level = 0
            has_radiation = rad_level > 0
            # 判断辐射类型：弹头有 Radiation=yes → custom，否则 → vanilla
            if has_radiation:
                wh_lower = warhead.lower()
                if warhead_radiation_cache.get(wh_lower, False):
                    radiation_type = 'custom'  # 弹头自定义辐射
                else:
                    radiation_type = 'vanilla'  # 原版辐射
            else:
                radiation_type = None

            # ── 动画伤害判断 ──
            anim_list_raw = str(section_data.get('AnimList', '')).strip()
            has_anim_damage = False
            anim_damage_list = []  # 有伤害的动画列表
            if anim_list_raw and artmd_value:
                # AnimList 可能是逗号或分号分隔的多个动画名
                anim_names = [a.strip() for a in anim_list_raw.replace(';', ',').split(',') if a.strip()]
                for anim_name in anim_names:
                    anim_info = anim_damage_cache.get(anim_name.lower())
                    if anim_info:
                        has_anim_damage = True
                        anim_damage_list.append({
                            'anim': anim_name,
                            'damage': anim_info['damage'],
                            'warhead': anim_info['warhead'],
                        })

            weapons[section_name.lower()] = {
                'name': section_name,
                'damage': damage,
                'rof': rof,
                'range': range_,
                'burst': burst,
                'speed': speed,
                'warhead': warhead,
                'has_radiation': has_radiation,
                'radiation_type': radiation_type,   # 'vanilla' / 'custom' / None
                'has_anim_damage': has_anim_damage,
                'anim_damage_list': anim_damage_list,  # [{anim, damage, warhead}, ...]
            }
        return weapons

    @staticmethod
    def get_unit_weapons_from_rules(unit_name, rulesmd_value, weapons_cache=None):
        """从 rulesmd_value 中获取指定单位的武器信息

        参数:
            unit_name:      单位 ID（如 'E1', 'MTNK', 'DESO'），大小写不敏感
            rulesmd_value:  已解析的 rulesmd 字典
            weapons_cache:  由 parse_weapons_from_rules 生成的武器缓存（可选，传入可提升性能）

        返回:
            dict: {
                'primary':        武器信息 dict 或 None,
                'secondary':      武器信息 dict 或 None,
                'elite_primary':  武器信息 dict 或 None,
                'elite_secondary':武器信息 dict 或 None,
            }
        """
        if not rulesmd_value:
            return {'primary': None, 'secondary': None, 'elite_primary': None, 'elite_secondary': None}

        # 大小写不敏感查找单位节
        unit_info = None
        for k, v in rulesmd_value.items():
            if k.lower() == unit_name.lower() and isinstance(v, dict):
                unit_info = v
                break
        if unit_info is None:
            return {'primary': None, 'secondary': None, 'elite_primary': None, 'elite_secondary': None}

        # 如果没有传入缓存，临时解析
        if weapons_cache is None:
            weapons_cache = GameMemoryReader.parse_weapons_from_rules(rulesmd_value)

        def _lookup(weapon_name_raw):
            if not weapon_name_raw:
                return None
            wname = str(weapon_name_raw).strip().lower()
            return weapons_cache.get(wname)

        return {
            'primary':         _lookup(unit_info.get('Primary')),
            'secondary':       _lookup(unit_info.get('Secondary')),
            'elite_primary':   _lookup(unit_info.get('ElitePrimary')),
            'elite_secondary': _lookup(unit_info.get('EliteSecondary')),
        }

    def _read_weapon_info(self, type_class_ptr, slot_offset):
        """读取 TechnoTypeClass 中指定槽位的武器信息

        参数:
            type_class_ptr: TechnoTypeClass* 地址
            slot_offset: 武器槽位偏移
                Primary        = 0x898
                Secondary      = 0x8B4
                ElitePrimary   = 0xA94
                EliteSecondary = 0xAB0

        返回: dict 或 None（武器指针为空时返回 None）
            - name:    武器 ID 字符串（如 DESO_WEAPON）
            - damage:  伤害值
            - rof:     射速（帧数）
            - range:   射程
            - burst:   连发数
            - warhead: 弹头名称（WarheadTypeClass ID）
        """
        try:
            weapon_ptr = self.pm.read_int(type_class_ptr + slot_offset)
            if weapon_ptr == 0 or weapon_ptr is None:
                return None
            name = self.pm.read_string(weapon_ptr + 0x24)
            damage = self.pm.read_int(weapon_ptr + 0xA4)
            rof = self.pm.read_int(weapon_ptr + 0xB0)
            range_ = self.pm.read_int(weapon_ptr + 0xB4)
            burst = self.pm.read_int(weapon_ptr + 0x9C)
            warhead_ptr = self.pm.read_int(weapon_ptr + 0xAC)
            warhead_name = ''
            if warhead_ptr and warhead_ptr != 0:
                warhead_name = self.pm.read_string(warhead_ptr + 0x24)
            return {
                'name': name,
                'damage': damage,
                'rof': rof,
                'range': range_,
                'burst': burst,
                'warhead': warhead_name,
            }
        except Exception:
            return None

    def get_current_player_country(self, address):
        # 获取是否是人类玩家
        is_human = self.pm.read_bool(address + 0x1ec)
        # 获取是否当前人类玩家控制
        is_current_player_controlled = self.pm.read_bool(address + 0x1ed)
        # 获取玩家类型（与is_human差不多）
        player_type = self.pm.read_string(address + 0x15FF4, 20)
        # 获取是否是观察者
        is_spectator = self.pm.read_bool(address + 0x1f1)
        # 获取玩家国家的菜单索引(在选国菜单中的排列位置，并不是地图上的位置)
        country_index = self.pm.read_int(address + 0x30)
        # 获取玩家国家在地图中的位置
        map_position = self.pm.read_int(address + 0x16058)
        # 获取当前玩家的名字
        player_name = self.get_player_name(address + 0x1602A)
        # 先进入HouseTypeClass类
        housetypeclass_address = self.pm.read_int(address + 0x34)
        # 找64位偏移
        country = self.pm.read_string(housetypeclass_address + 0x64)
        return is_human, is_current_player_controlled, is_spectator, country_index, housetypeclass_address, country, player_type, map_position, player_name


    def get_player_AI_address(self):

        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        if not self._check_pymem():
            return None
        base_address = self.pm.base_address + self.address_list["object"]
        offsets = []
        val = self.get_value_by_pointer_chain(base_address, offsets) 
        # print(hex(val))
        all_players_address = {}
        for i in range(8):
            player_address = self.pm.read_int(val + i * 4)
            # print(hex(player_address))
            try:
                is_human, is_current_player_controlled, is_spectator, country_index, housetypeclass_address, country, player_type, map_position, player_name = self.get_current_player_country(player_address)
            except:
                break
            if country in ['Civilian', 'Special']:
                continue
            all_players_address[player_address] = {
                "is_human": is_human,
                "is_current_player_controlled": is_current_player_controlled,
                "is_spectator": is_spectator,
                "country_index": country_index,
                "housetypeclass_address": housetypeclass_address,
                "country_name": country,
                "player_type": player_type,
                "map_position": map_position,
                "player_name": player_name,
            }
        # for key in all_players_address:
        #     print(hex(key), all_players_address[key])
        #     print('\n')
        return all_players_address

    def get_current_player_name(self):
        if not self._check_pymem():
            return None
        base_address = self.pm.base_address + 0x68B380
        player_name = self.pm.read_string(base_address)
        return player_name


    def get_value_by_pointer_chain(self, base_addr, offsets=None):
        try:
            if not offsets:
                return self.pm.read_int(base_addr)
    
            addr = self.pm.read_int(base_addr)
    
            for offset in offsets[:-1]:
                addr = self.pm.read_int(addr + offset)
    
            return self.pm.read_int(addr + offsets[-1])
        except Exception as e:
            print(f"读取指针链出错: {e}")
            return None


    def read_multilevel_pointer(self, start_address, depth=1):
        current_addr = start_address
        
        try:
            for i in range(depth + 1):
                if i == depth:
                    return self.pm.read_int(current_addr)
                
                current_addr = self.pm.read_int(current_addr)
                
                if current_addr == 0:
                    return None
        except Exception as e:
            return None


    def get_money(self, player_address=None):
        if not self._check_pymem():
            return None
        if player_address is not None:
            try:
                return self.pm.read_int(player_address + 0x30C)
            except Exception:
                return None
        base_address = self.pm.base_address + 0x683D4C
        offsets = [0x30C]
        
        val = self.get_value_by_pointer_chain(base_address, offsets) 
        return val

    def get_score(self, player_address=None):
        """Read the live score stored in HouseClass at offset 0x54E8."""
        if not self._check_pymem():
            return None
        if player_address is None:
            players = self.get_player_AI_address()
            player_address = self._get_current_human_player_address(players) if players else None
        if player_address is None:
            return None
        try:
            return self.pm.read_int(player_address + 0x54E8)
        except Exception:
            return None


    def get_startgame_status(self):
        if not self._check_pymem():
            return None, None
        bs1 = self.pm.base_address + 0x68B274 # 该地址表示当前玩家个数，单机时为1，联机时为2~8
        bs2 = self.pm.base_address + 0x772F48
        offsets = []
    
        val = self.get_value_by_pointer_chain(bs1, offsets) 
        val2 = self.get_value_by_pointer_chain(bs2, offsets) 
        return val, val2

    def is_lan_game(self, val1=None, val2=None):
        """判断当前是否是联机游戏（val1 为人类玩家数，联机时为 2~8，单机时为 1）
        
        返回:
            bool: True 表示联机游戏，False 表示单机游戏
        """
        if not self._check_pymem():
            return False
        if val1 is None or val2 is None:
            val1, val2 = self.get_startgame_status()
        return val1 is not None and 2 <= val1 <= 8 and val2 == 0

    def is_really_in_game(self):
        """多重验证是否真的在游戏对局中
        
        仅靠 get_startgame_status 返回 (1, 0) 不够可靠，
        因为在菜单界面切换过程中也会短暂出现 (1, 0)。
        本方法通过额外检查游戏内才有效的内存数据来确认。
        支持单机（val1=1, val2=0）和联机（val1=2, val2=0）两种模式。
        
        返回:
            bool: True 表示确实在游戏对局中，False 表示不在
        """
        if not self._check_pymem():
            return False, None, None
        
        # 检查1：基本状态必须是 (1, 0) 单机 或 (2~8, 0) 联机（val1 为人类玩家数）
        val1, val2 = self.get_startgame_status()
        if val1 is None or val2 is None:
            return False, val1, val2
        if not ((val1 == 1 and val2 == 0) or (2 <= val1 <= 8 and val2 == 0)):
            return False, val1, val2
        
        # 检查2：游戏时间帧数必须是合理的正数（游戏中才会递增）
        game_time = self.get_game_time()
        if game_time is None or game_time <= 0:
            return False, val1, val2
        
        # 检查3：玩家基地址指针必须有效（游戏中才会被初始化）
        try:
            player_base = self.pm.base_address + self.address_list["player"]
            player_ptr = self.pm.read_int(player_base)
            if player_ptr == 0 or player_ptr is None:
                return False, val1, val2
            # 进一步验证：尝试读取玩家金钱偏移，确认指针链有效
            money = self.pm.read_int(player_ptr + 0x30C)
            if money is None or money < 0:
                return False, val1, val2
        except Exception:
            return False, val1, val2
        
        return True, val1, val2

    def get_menu_status(self):
        if not self._check_pymem():
            return None
        base_address = self.pm.base_address + 0x772F48

    def get_vehicle_count(self):
        if not self._check_pymem():
            return None
        base_address = self.pm.base_address + 0x4B4118 # 场上所有坦克的数目
        val = self.get_value_by_pointer_chain(base_address, []) 
        base_address = self.pm.base_address + 0x683D4C 
        offsets = [0x2E8] # 玩家所有坦克的数目
        val2 = self.get_value_by_pointer_chain(base_address, offsets) 
        return val, val2

    def get_infantry_count(self):
        if not self._check_pymem():
            return None
        base_address = self.pm.base_address + 0x683DF8 # 场上所有步兵的数目
        val = self.get_value_by_pointer_chain(base_address, []) 
        base_address = self.pm.base_address + 0x683D4C 
        offsets = [0x2F4] # 玩家所有步兵的数目
        val2 = self.get_value_by_pointer_chain(base_address, offsets) 
        return val, val2

    def get_building_count(self):
        if not self._check_pymem():
            return None
        base_address = self.pm.base_address + 0x68EB50 # 场上所有建筑的数目
        # base_address = self.pm.base_address + 0x70F5C8 # 场上所有建筑的数目（备选）
        val = self.get_value_by_pointer_chain(base_address, []) 
        base_address = self.pm.base_address + 0x683D4C 
        offsets = [0x2F0] # 玩家所有建筑的数目
        val2 = self.get_value_by_pointer_chain(base_address, offsets) 
        return val, val2

    def get_aircraft_count(self):
        if not self._check_pymem():
            return None
        base_address = self.pm.base_address + 0x68E3A0 # 场上所有飞机的数目
        val = self.get_value_by_pointer_chain(base_address, []) 
        base_address = self.pm.base_address + 0x683D4C 
        offsets = [0x2F8] # 玩家所有飞机的数目
        val2 = self.get_value_by_pointer_chain(base_address, offsets) 
        return val, val2

    def _get_current_human_player_address(self, all_players_address):
        """获取第一个人类玩家的地址（用于联机时只取自己的数据）
        
        返回:
            int or None: 
        """
        for addr, info in all_players_address.items():
            if info["is_current_player_controlled"]:
                return addr
        return None

    def get_vehicle_list(self, all_players_address=None, is_lan=False, rules_weapons=None, include_all_players=False):
        """获取当前场上所有属于人类玩家的坦克列表
        
        参数:
            all_players_address: 玩家地址字典，为 None 时自动获取
            is_lan: 是否联机模式，联机时只取第一个人类玩家（自己）的单位
        
        返回: list of dict, 每个 dict 包含:
            - address: 单位基址
            - name: 单位名称（如 MTNK）
            - cost: 单位造价
            - star: 星级 (0=新兵, 1=老兵, 3=精英)
            - side_address: 所属玩家地址
            - type: "vehicle"
        """
        if not self._check_pymem():
            return []
        base_address = self.pm.base_address + 0x4B410C # 存储当前场上所有坦克的地址
        
        all_count = self.get_vehicle_count()
        if all_count is None:
            return []
        if all_players_address is None:
            all_players_address = self.get_player_AI_address()

        my_address = self._get_current_human_player_address(all_players_address)
        if my_address is None:
            return []

        val = self.read_multilevel_pointer(base_address, depth=0)
        if val is None:
            return []
        
        result = []
        for i in range(all_count[0]):
            value = self.read_multilevel_pointer(val + i * 4, depth=0)
            if value is None:
                continue
            side_for_value = self.pm.read_int(value + 0x21c)
            if side_for_value not in all_players_address:
                continue
            if side_for_value != my_address and not include_all_players:
                continue
            # 获取单位名称，坦克单位的类型列表的偏移是6c4
            unit_type_list = self.pm.read_int(value + 0x6c4)
            unit_name = self.pm.read_string(unit_type_list + 0x24)
            # 读取造价（TechnoTypeClass + 0x610）
            unit_cost = self.pm.read_int(unit_type_list + 0x610)
            # 读取血量
            unit_current_health_value = self.pm.read_int(value + 0x6C)
            # 读取当前状态（1：攻击，2：移动，5：待机）
            unit_current_status_value = self.pm.read_int(value + 0xAC)
            # TechnoClass::Passengers：+0x114 为数量，+0x118 为链首。
            unit_inner_infantry_number = self.pm.read_int(value + 0x114)
            unit_last_inner_infantry = self.pm.read_int(value + 0x118)
            # 读取当前单位的坐标位置
            unit_x = self.pm.read_int(value + 0x9C)
            unit_y = self.pm.read_int(value + 0xA0)

            unit_full_health_value = self.pm.read_int(unit_type_list + 0xA0)
            unit_star_value = self.pm.read_int(value + 0x150)
            unit_star = 0
            if unit_star_value >= 0x3F800000 and unit_star_value < 0x40000000:
                unit_star = 1
            elif unit_star_value >= 0x40000000:
                unit_star = 3
            # 从 rulesmd 读取武器信息（若传入 rules_weapons 缓存）
            if rules_weapons is not None:
                unit_weapons = GameMemoryReader.get_unit_weapons_from_rules(
                    unit_name, None, weapons_cache=rules_weapons
                )
            else:
                unit_weapons = {'primary': None, 'secondary': None, 'elite_primary': None, 'elite_secondary': None}
            # 汇总单位级别的伤害类型标记
            _all_weapons = [unit_weapons['primary'], unit_weapons['secondary'],
                            unit_weapons['elite_primary'], unit_weapons['elite_secondary']]
            has_radiation_weapon = any(w and w.get('has_radiation') for w in _all_weapons)
            radiation_weapon_type = next((w['radiation_type'] for w in _all_weapons if w and w.get('has_radiation')), None)
            has_anim_damage_weapon = any(w and w.get('has_anim_damage') for w in _all_weapons)
            result.append({
                'address': value,
                'name': unit_name,
                'cost': unit_cost,
                'current_health': unit_current_health_value,
                'full_health': unit_full_health_value,
                'star': unit_star,
                'side_address': side_for_value,
                'type': 'vehicle',
                'primary_weapon': unit_weapons['primary'],
                'secondary_weapon': unit_weapons['secondary'],
                'elite_primary_weapon': unit_weapons['elite_primary'],
                'elite_secondary_weapon': unit_weapons['elite_secondary'],
                'has_radiation_weapon': has_radiation_weapon,       # 是否有辐射伤害武器
                'radiation_weapon_type': radiation_weapon_type,     # 'vanilla'/'custom'/None
                'has_anim_damage_weapon': has_anim_damage_weapon,   # 是否有动画伤害武器
            })
        return result

    def get_infantry_list(self, all_players_address=None, is_lan=False, rules_weapons=None, include_all_players=False):
        """获取当前场上所有属于人类玩家的步兵列表
        
        参数:
            all_players_address: 玩家地址字典，为 None 时自动获取
            is_lan: 是否联机模式，联机时只取第一个人类玩家（自己）的单位
        
        返回: list of dict, 每个 dict 包含:
            - address: 单位基址
            - name: 单位名称（如 GI）
            - cost: 单位造价
            - star: 星级 (0=新兵, 1=老兵, 3=精英)
            - side_address: 所属玩家地址
            - type: "infantry"
        """
        if not self._check_pymem():
            return []
        base_address = self.pm.base_address + 0x683DEC # 存储当前场上所有步兵的地址
        
        all_count = self.get_infantry_count()
        if all_count is None:
            return []
        if all_players_address is None:
            all_players_address = self.get_player_AI_address()

        my_address = self._get_current_human_player_address(all_players_address)
        if my_address is None:
            return []

        val = self.read_multilevel_pointer(base_address, depth=0)
        if val is None:
            return []
        
        result = []
        for i in range(all_count[0]):
            value = self.read_multilevel_pointer(val + i * 4, depth=0)
            if value is None:
                continue
            side_for_value = self.pm.read_int(value + 0x21c)
            if side_for_value not in all_players_address: # 如果当前的步兵不属于玩家和AI
                continue
            if side_for_value != my_address and not include_all_players: # 如果当前的步兵不属于玩家
                continue
            # 获取单位名称，步兵单位的类型列表的偏移是6c0
            unit_type_list = self.pm.read_int(value + 0x6c0)
            unit_name = self.pm.read_string(unit_type_list + 0x24)
            unit_current_health_value = self.pm.read_int(value + 0x6C)
            # 是否进入了载具，74：1表示进入了载具，0表示没有进入载具，11C表示载具的地址
            unit_is_in_vehicle = self.pm.read_int(value + 0x74)
            unit_in_which_vehicle = self.pm.read_int(value + 0x11C)
            
            # 单位当前动画的状态，3表示移动，4表示空闲动作，0表示待机或者攻击，1表示部署
            unit_current_anime_state = self.pm.read_int(value + 0x10C)
            # 单位当前的状态，1表示攻击，2表示移动，5表示不动
            unit_current_state = self.pm.read_int(value + 0xAC)
            # 满血值
            unit_full_health_value = self.pm.read_int(unit_type_list + 0xA0)
            # 读取造价（TechnoTypeClass + 0x0C8）
            unit_cost = self.pm.read_int(unit_type_list + 0x610)
            unit_star_value = self.pm.read_int(value + 0x150)
            unit_star = 0
            if unit_star_value >= 0x3F800000 and unit_star_value < 0x40000000:
                unit_star = 1
            elif unit_star_value >= 0x40000000:
                unit_star = 3
            # 读取武器信息：优先从 rulesmd 读取，如果没有传入则从内存读取
            if rules_weapons is not None:
                unit_weapons = GameMemoryReader.get_unit_weapons_from_rules(
                    unit_name, None, weapons_cache=rules_weapons
                )
                primary_weapon = unit_weapons['primary']
                secondary_weapon = unit_weapons['secondary']
                elite_primary_weapon = unit_weapons['elite_primary']
                elite_secondary_weapon = unit_weapons['elite_secondary']
            else:
                primary_weapon = self._read_weapon_info(unit_type_list, 0x898)
                secondary_weapon = self._read_weapon_info(unit_type_list, 0x8B4)
                elite_primary_weapon = self._read_weapon_info(unit_type_list, 0xA94)
                elite_secondary_weapon = self._read_weapon_info(unit_type_list, 0xAB0)
            # 汇总单位级别的伤害类型标记
            _all_weapons = [primary_weapon, secondary_weapon, elite_primary_weapon, elite_secondary_weapon]
            has_radiation_weapon = any(w and w.get('has_radiation') for w in _all_weapons)
            radiation_weapon_type = next((w['radiation_type'] for w in _all_weapons if w and w.get('has_radiation')), None)
            has_anim_damage_weapon = any(w and w.get('has_anim_damage') for w in _all_weapons)
            result.append({
                'address': value,
                'name': unit_name,
                'cost': unit_cost,
                'current_health': unit_current_health_value,
                'full_health': unit_full_health_value,
                'star': unit_star,
                'side_address': side_for_value,
                'type': 'infantry',
                'primary_weapon': primary_weapon,
                'secondary_weapon': secondary_weapon,
                'elite_primary_weapon': elite_primary_weapon,
                'elite_secondary_weapon': elite_secondary_weapon,
                'has_radiation_weapon': has_radiation_weapon,       # 是否有辐射伤害武器
                'radiation_weapon_type': radiation_weapon_type,     # 'vanilla'/'custom'/None
                'has_anim_damage_weapon': has_anim_damage_weapon,   # 是否有动画伤害武器
            })
        return result

    def get_building_list(self, all_players_address=None, is_lan=False, rules_weapons=None, include_all_players=False):
        """获取当前场上所有属于人类玩家的建筑列表

        参数:
            all_players_address: 玩家地址字典，为 None 时自动获取
            is_lan: 是否联机模式，联机时只取第一个人类玩家（自己）的单位
        
        返回: list of dict, 每个 dict 包含:
            - address: 单位基址
            - name: 单位名称（如 GAWEAP）
            - cost: 单位造价
            - star: 星级 (0=新兵, 1=老兵, 3=精英)
            - side_address: 所属玩家地址
            - type: "building"
        """
        if not self._check_pymem():
            return []
        base_address = self.pm.base_address + 0x68EB44 # 存储当前场上所有建筑的地址
        
        all_count = self.get_building_count()
        if all_count is None:
            return []
        if all_players_address is None:
            all_players_address = self.get_player_AI_address()

        my_address = self._get_current_human_player_address(all_players_address)
        if my_address is None:
            return []

        val = self.read_multilevel_pointer(base_address, depth=0)
        if val is None:
            return []
        
        result = []
        for i in range(all_count[0]):
            value = self.read_multilevel_pointer(val + i * 4, depth=0)
            if value is None:
                continue
            # 读取建筑所在的国家地址
            side_for_value = self.pm.read_int(value + 0x21c)
            if side_for_value not in all_players_address:
                continue
            if side_for_value != my_address and not include_all_players:
                continue
            # 获取单位名称，建筑单位的类型列表的偏移是520
            unit_type_list = self.pm.read_int(value + 0x520)
            unit_name = self.pm.read_string(unit_type_list + 0x24)
            # 读取造价
            unit_cost = self.pm.read_int(unit_type_list + 0x610)
            # 读取血量
            unit_current_health_value = self.pm.read_int(value + 0x6C)

            unit_full_health_value = self.pm.read_int(unit_type_list + 0xA0)
            unit_star_value = self.pm.read_int(value + 0x150)
            unit_star = 0
            if unit_star_value >= 0x3F800000 and unit_star_value < 0x40000000:
                unit_star = 1
            elif unit_star_value >= 0x40000000:
                unit_star = 3
            # 从 rulesmd 读取武器信息（若传入 rules_weapons 缓存）
            if rules_weapons is not None:
                unit_weapons = GameMemoryReader.get_unit_weapons_from_rules(
                    unit_name, None, weapons_cache=rules_weapons
                )
            else:
                unit_weapons = {'primary': None, 'secondary': None, 'elite_primary': None, 'elite_secondary': None}
            # 汇总单位级别的伤害类型标记
            _all_weapons = [unit_weapons['primary'], unit_weapons['secondary'],
                            unit_weapons['elite_primary'], unit_weapons['elite_secondary']]
            has_radiation_weapon = any(w and w.get('has_radiation') for w in _all_weapons)
            radiation_weapon_type = next((w['radiation_type'] for w in _all_weapons if w and w.get('has_radiation')), None)
            has_anim_damage_weapon = any(w and w.get('has_anim_damage') for w in _all_weapons)
            result.append({
                'address': value,
                'name': unit_name,
                'cost': unit_cost,
                'current_health': unit_current_health_value,
                'full_health': unit_full_health_value,
                'star': unit_star,
                'side_address': side_for_value,
                'type': 'building',
                'primary_weapon': unit_weapons['primary'],
                'secondary_weapon': unit_weapons['secondary'],
                'elite_primary_weapon': unit_weapons['elite_primary'],
                'elite_secondary_weapon': unit_weapons['elite_secondary'],
                'has_radiation_weapon': has_radiation_weapon,       # 是否有辐射伤害武器
                'radiation_weapon_type': radiation_weapon_type,     # 'vanilla'/'custom'/None
                'has_anim_damage_weapon': has_anim_damage_weapon,   # 是否有动画伤害武器
            })
        return result
    
    def get_aircraft_list(self, all_players_address=None, is_lan=False, include_all_players=False):
        """获取当前场上所有属于人类玩家的飞机列表
        
        参数:
            all_players_address: 玩家地址字典，为 None 时自动获取
            is_lan: 是否联机模式，联机时只取第一个人类玩家（自己）的单位
        
        返回: list of dict, 每个 dict 包含:
            - address: 单位基址
            - name: 单位名称（如 GI）
            - cost: 单位造价
            - star: 星级 (0=新兵, 1=老兵, 3=精英)
            - side_address: 所属玩家地址
            - type: "infantry"
        """
        if not self._check_pymem():
            return []
        base_address = self.pm.base_address + 0x68E394 # 存储当前场上所有飞机的地址
        
        all_count = self.get_aircraft_count()
        if all_count is None:
            return []
        if all_players_address is None:
            all_players_address = self.get_player_AI_address()

        my_address = self._get_current_human_player_address(all_players_address)
        if my_address is None:
            return []

        val = self.read_multilevel_pointer(base_address, depth=0)
        if val is None:
            return []
        
        result = []
        for i in range(all_count[0]):
            value = self.read_multilevel_pointer(val + i * 4, depth=0)
            if value is None:
                continue
            side_for_value = self.pm.read_int(value + 0x21c)
            if side_for_value not in all_players_address:
                continue
            if side_for_value != my_address and not include_all_players:
                continue
            # 获取单位名称，飞机单位的类型列表的偏移是6C4
            unit_type_list = self.pm.read_int(value + 0x6C4)
            unit_name = self.pm.read_string(unit_type_list + 0x24)
            unit_current_health_value = self.pm.read_int(value + 0x6C)
            unit_full_health_value = self.pm.read_int(unit_type_list + 0xA0)
            # 读取造价（TechnoTypeClass + 0x0C8）
            unit_cost = self.pm.read_int(unit_type_list + 0x610)
            unit_star_value = self.pm.read_int(value + 0x150)
            unit_star = 0
            if unit_star_value >= 0x3F800000 and unit_star_value < 0x40000000:
                unit_star = 1
            elif unit_star_value >= 0x40000000:
                unit_star = 3
            # 读取武器信息（Primary / Secondary / ElitePrimary / EliteSecondary）
            primary_weapon = self._read_weapon_info(unit_type_list, 0x898)
            secondary_weapon = self._read_weapon_info(unit_type_list, 0x8B4)
            elite_primary_weapon = self._read_weapon_info(unit_type_list, 0xA94)
            elite_secondary_weapon = self._read_weapon_info(unit_type_list, 0xAB0)
            result.append({
                'address': value,
                'name': unit_name,
                'cost': unit_cost,
                'current_health': unit_current_health_value,
                'full_health': unit_full_health_value,
                'star': unit_star,
                'side_address': side_for_value,
                'type': 'vehicle',
                'primary_weapon': primary_weapon,
                'secondary_weapon': secondary_weapon,
                'elite_primary_weapon': elite_primary_weapon,
                'elite_secondary_weapon': elite_secondary_weapon,
            })
        return result

    def _debug_list_all_units(self):
        if not self._check_pymem():
            return None
        base_address = self.pm.base_address + 0x70F5DC
        
        all_count = self.get_vehicle_count()
        all_count2 = self.get_infantry_count()
        all_players_address = self.get_player_AI_address()

        val = self.read_multilevel_pointer(base_address, depth=0)
        print(hex(val))
        for i in range(all_count[0]+all_count2[0]):
            value = self.read_multilevel_pointer(val + i * 4, depth=0)
            print(f'第{i+1}个单位地址: {hex(value)}')
        return val  
    
    def get_unit_number(self, name, offset, index, edi_address):
        if not self._check_pymem():
            return None
        pm = self.pm
        if isinstance(offset, str):
            offset = int(offset, 16)
        if isinstance(index, str):
            index = int(index)
        esi_address = edi_address + offset
        # print(hex(esi_address))
        weizhi_address = esi_address + 0x4 # 读取esi的下一个位置的地址
        # print(hex(weizhi_address))
        val = self.read_multilevel_pointer(weizhi_address, depth=0)
        if val is None:
            return 0
        # print(hex(val+index)) # 读取下一个位置的指针地址后，要加一个偏移量，才能得到单位的地址（就是操作码被写入的地址）
        finalval = self.read_multilevel_pointer(val + index, depth=0)
        if finalval is None or finalval < 0 or finalval >= 1000:
            return 0
        else:
            return finalval


    def get_current_game_info(self, rulesmd_value, start_time=None):
        if not self._check_pymem():
            return None
        pm = self.pm

        infantrys = rulesmd_value['infantry'] 
        vehicles = rulesmd_value['vehicle'] 
        aircrafts = rulesmd_value['aircraft'] 
        buildings = rulesmd_value['building'] 
        infantrys_offset = 0x5528
        vehicles_offset = 0x5514
        aircrafts_offset = 0x558C
        buildings_offset = 0x5550

        base_address = pm.base_address + 0x683D4C    
        edi_val = self.read_multilevel_pointer(base_address, depth=0)
        # print(hex(edi_val))

        time_address = pm.base_address + 0x68ED84
        current_time = pm.read_int(time_address)
        # print(f"当前时间: {current_time / 60:.2f} s")
        
        need_repeat_record = False # 希望在早期能尽可能多的记录数据
        if start_time is not None and current_time - start_time < 10000:
            need_repeat_record = True
        money = self.get_money()
        
        if not rulesmd_value['money']:
            rulesmd_value['money'].append((current_time, money))
        else:
            last_money = rulesmd_value['money'][-1][1]
            if last_money != money or need_repeat_record:
                rulesmd_value['money'].append((current_time, money))

        for infantry in infantrys:
            index = 4 * (int(infantrys[infantry]['id']) - 1)
            infantry_name = infantrys[infantry]['name']
            number = self.get_unit_number(infantry_name, infantrys_offset, index, edi_address=edi_val)
            if not infantrys[infantry]['num']:
                infantrys[infantry]['num'].append((current_time, number))
            else:
                last_number = infantrys[infantry]['num'][-1][1]
                if number != last_number or need_repeat_record:
                    infantrys[infantry]['num'].append((current_time, number))

        for vehicle in vehicles:
            if vehicle == 'agtnk':
                a = 3
            index = 4 * (int(vehicles[vehicle]['id']) - 1) 
            vehicle_name = vehicles[vehicle]['name']
            number = self.get_unit_number(vehicle_name, vehicles_offset, index, edi_address=edi_val)
            if not vehicles[vehicle]['num']:
                vehicles[vehicle]['num'].append((current_time, number))
            else:
                last_number = vehicles[vehicle]['num'][-1][1]
                if number != last_number or need_repeat_record:
                    vehicles[vehicle]['num'].append((current_time, number))
    
        for aircraft in aircrafts:
            index = 4 * (int(aircrafts[aircraft]['id']) - 1)
            aircraft_name = aircrafts[aircraft]['name']
            number = self.get_unit_number(aircraft_name, aircrafts_offset, index, edi_address=edi_val)
            if not aircrafts[aircraft]['num']:
                aircrafts[aircraft]['num'].append((current_time, number))
            else:
                last_number = aircrafts[aircraft]['num'][-1][1]
                if number != last_number or need_repeat_record:
                    aircrafts[aircraft]['num'].append((current_time, number))
    
        for building in buildings:
            index = 4 * (int(buildings[building]['id']) - 1)
            building_name = buildings[building]['name']
            number = self.get_unit_number(building_name, buildings_offset, index, edi_address=edi_val)
            if not buildings[building]['num']:
                buildings[building]['num'].append((current_time, number))
            else:
                last_number = buildings[building]['num'][-1][1]
                if number != last_number or need_repeat_record:
                    buildings[building]['num'].append((current_time, number))

        return current_time


    def get_player_name(self, player_address):
        if not self._check_pymem():
            return None
        
        # 首先尝试使用read_string方法
        bias = 0x2
        index = 0
        name = ''
        
        try:
            while True:
                each_str = self.pm.read_string(player_address + index * bias)
                if each_str is None or each_str == '':
                    break
                name += each_str
                index += 1
            # 如果成功读取到非空字符串，直接返回
            if name:
                return name
        except Exception:
            pass
        
        # 如果read_string失败，尝试读取原始字节并使用UTF-16 LE解码
        index = 0
        raw_data = []
        
        while True:
            try:
                byte_data = self.pm.read_bytes(player_address + index * bias, 2)
                if not byte_data or byte_data == b'\x00\x00':
                    break
                raw_data.extend(byte_data)
                index += 1
            except Exception:
                break
        
        # 尝试UTF-16 LE编码
        if raw_data:
            try:
                name = bytes(raw_data).decode('utf-16-le')
                name = ''.join([c for c in name if c.isprintable() or c in ' '])
                name = name.strip()
            except UnicodeDecodeError:
                # 尝试其他编码
                encodings = ['utf-16', 'gbk', 'gb2312', 'utf-8', 'ansi']
                for encoding in encodings:
                    try:
                        name = bytes(raw_data).decode(encoding)
                        name = ''.join([c for c in name if c.isprintable() or c in ' '])
                        name = name.strip()
                        if name:
                            break
                    except UnicodeDecodeError:
                        continue
        
        return name

    def get_gameover_player_info(self, player_AI_num=8):
        if not self._check_pymem():
            return None
        pm = self.pm
        base_address = pm.base_address + 0x68D1FC
        index = 0
        name_list = [None, None, None, 'lost_num', 'destroy_num', 'build_num', 'score']
        player_list = {}
        ai_index = 1
        while index < player_AI_num:
            over_flag = 0
            for i in range(7):
                if i == 0:
                    player_name = self.get_player_name(base_address + index * 0x70 + i * 0x10)
                    if not player_name:
                        over_flag = 1
                        break
                    if player_name == 'WAW指揮官':
                        player_name = f'WAW指揮官{ai_index}'
                        ai_index += 1
                    player_list[player_name] = {}
                elif name_list[i] is not None:
                    player_info = pm.read_int(base_address + index * 0x70 + i * 0x10)
                    player_list[player_name][name_list[i]] = player_info
            index += 1
            if over_flag == 1:
                break
        return player_list
    
    def set_score_no_random(self):
        if not self._check_pymem():
            return None
        addr = self.pm.base_address + 0x1C9A2A # 分数随机化指令地址
        # 原始指令长度 = 6字节
        nop_bytes = b'\x90' * 6
        # 写入NOP
        self.pm.write_bytes(addr, nop_bytes, 6)
        self.random_set = True
        return 1
    
    def get_victory_label(self):
        if not self._check_pymem():
            return None
        addr = self.pm.base_address + 0x68D228 # 胜利失败的标签
        return self.pm.read_int(addr)

    def get_game_time(self):
        """获取当前游戏内时间（帧数）"""
        if not self._check_pymem():
            return None
        time_address = self.pm.base_address + 0x68ED84
        return self.pm.read_int(time_address)

    def get_current_game_info_v2(self, name_mapping=None, kill_monitor=None, death_hook=None,
                                 rulesmd_value=None, artmd_value=None,
                                 death_hook_all_units=False, direct_kill_hook=None):
        """获取当前时刻的游戏快照
        
        返回当前时间点下场上所有单位的实时状态，包括血量、星级、击杀价值等。
        不再写入 rulesmd_value，而是直接返回一个快照字典。
        
        参数:
            name_mapping: 单位ID到中文名称的映射表（由 helpers.get_unit_name_mapping 生成）
            kill_monitor: KillValueMonitor 实例（可选，用于注册新单位和轮询击杀事件）
            rulesmd_value: 已解析的 rulesmd 字典（可选，传入后会从文件读取武器信息，更准确且不依赖内存地址）
        
        返回:
            dict: 当前时刻的游戏快照，格式如下:
            {
                'current_time': 帧数,
                'current_money': 金錢数,
                'current_vehicle': {hex(address): {ID, name, current_health, full_health, star, kill_value}, ...},
                'current_infantry': 同理,
                'current_aircraft': 同理,
                'current_building': 同理
            }
        """       
        if not self._check_pymem():
            return None
        pm = self.pm

        # 获取当前游戏时间
        current_time = self.get_game_time()
        if current_time is None:
            return None

        # 获取金钱
        money = self.get_money()

        # 获取所有玩家地址
        all_players_address = self.get_player_AI_address()
        if all_players_address is None:
            return None

        # ── 轮询击杀事件（如果有监控器的话） ──
        new_kill_events = []
        if kill_monitor is not None:
            new_kill_events = kill_monitor.poll_events()

        # 判断是否联机模式
        is_lan = self.is_lan_game()

        # ── 预先解析 rulesmd 武器缓存（一次性，避免每个单位重复遍历）──
        rules_weapons = None
        if rulesmd_value is not None:
            rules_weapons = GameMemoryReader.parse_weapons_from_rules(rulesmd_value, artmd_value=artmd_value)

        # ── 获取各类单位的实时快照 ──
        # Read all factions once for the match-history recorder.  The normal
        # callers of these helpers still default to the current human player.
        infantry_list = self.get_infantry_list(
            all_players_address=all_players_address, is_lan=is_lan,
            rules_weapons=rules_weapons, include_all_players=True
        )
        vehicle_list = self.get_vehicle_list(
            all_players_address=all_players_address, is_lan=is_lan,
            rules_weapons=rules_weapons, include_all_players=True
        )
        building_list = self.get_building_list(
            all_players_address=all_players_address, is_lan=is_lan,
            rules_weapons=rules_weapons, include_all_players=True
        )
        aircraft_list = self.get_aircraft_list(
            all_players_address=all_players_address, is_lan=is_lan,
            include_all_players=True
        )
        direct_timeline_events = []
        if direct_kill_hook is not None and getattr(direct_kill_hook, 'installed', False):
            def _ini_cost(unit_id):
                """Read the victim value from the loaded TechnoType INI section."""
                if not unit_id or not rulesmd_value:
                    return 0
                section = rulesmd_value.get(str(unit_id).lower())
                if not isinstance(section, dict):
                    section = rulesmd_value.get(str(unit_id))
                if not isinstance(section, dict):
                    return 0
                raw_cost = section.get('cost', 0)
                try:
                    return max(0, int(str(raw_cost).split(';', 1)[0].strip()))
                except (TypeError, ValueError):
                    return 0

            for direct_event in direct_kill_hook.poll():
                killer_id = (direct_event.killer_id or '').lower()
                victim_id = (direct_event.victim_id or '').lower()
                if not killer_id or not direct_event.killer_address:
                    # RegisterDestruction(nullptr) is a real game event, but it
                    # has no concrete attacker and is not a kill timeline item.
                    continue
                victim_cost = _ini_cost(victim_id)
                killer_address = direct_event.killer_address
                self._direct_kill_totals[killer_address] = (
                    self._direct_kill_totals.get(killer_address, 0) + victim_cost
                )
                direct_timeline_events.append({
                    'time': current_time,
                    'frame': direct_event.frame,
                    'player_address': hex(direct_event.killer_owner_address) if direct_event.killer_owner_address else '',
                    'attacker_address': hex(killer_address),
                    'victim_address': hex(direct_event.victim_address) if direct_event.victim_address else '',
                    'attacker_id': killer_id,
                    'attacker_name': name_mapping.get(killer_id, killer_id) if name_mapping else killer_id,
                    'victim_id': victim_id,
                    'victim_name': name_mapping.get(victim_id, victim_id) if name_mapping else victim_id,
                    'kill_value': victim_cost,
                })

        death_events = []
        if death_hook is not None and getattr(death_hook, 'installed', False):
            # Keep the shellcode's proximity fallback limited to units that can
            # actually cause unattributed damage. Direct kills are recorded by
            # address regardless of this table.
            hook_units = []
            for unit in infantry_list + vehicle_list + aircraft_list + building_list:
                if not death_hook_all_units and not (
                        unit.get('has_radiation_weapon') or unit.get('has_anim_damage_weapon')):
                    continue
                try:
                    x = self.pm.read_int(unit['address'] + 0x9C)
                    y = self.pm.read_int(unit['address'] + 0xA0)
                    hook_units.append((unit['address'], x, y))
                except Exception:
                    continue
            death_hook.update_units(hook_units)
            death_events = death_hook.poll_events()

        # The veterancy hook and death hook run at different game call sites.
        # A kill-value event can therefore arrive one snapshot before its
        # victim-address event. Keep both sides briefly so ordering does not
        # permanently turn a resolvable kill into "unknown".
        kill_events = list(self._timeline_pending_kills)
        kill_events.extend((event, current_time, 0) for event in new_kill_events)
        # The two hooks run from different game call sites.  In practice the
        # death hook can lag the veterancy event by several polling cycles
        # (especially when the game processes a burst of deaths), so a two
        # cycle cache is too short and permanently turns valid victims into
        # "unknown".  Keep entries for roughly five seconds at the normal
        # 0.2s polling interval; stale entries are still bounded and dropped.
        timeline_event_cache_cycles = 25
        pending_deaths = [
            (event, age + 1)
            for event, age in self._timeline_pending_deaths
            if age < timeline_event_cache_cycles
        ]
        pending_deaths.extend((event, 0) for event in death_events)
        death_events = [event for event, _age in pending_deaths]
        self._timeline_pending_kills = []
        self._timeline_pending_deaths = []
        my_address = self._get_current_human_player_address(all_players_address)
        own_lists = {
            'infantry': [u for u in infantry_list if u.get('side_address') == my_address],
            'vehicle': [u for u in vehicle_list if u.get('side_address') == my_address],
            'building': [u for u in building_list if u.get('side_address') == my_address],
            'aircraft': [u for u in aircraft_list if u.get('side_address') == my_address],
        }

        # Attach stable names/owners while the involved objects are still
        # available.  The hook itself only exposes attacker/victim addresses.
        unit_by_address = {
            unit['address']: unit
            for unit in infantry_list + vehicle_list + aircraft_list + building_list
        }
        previous_units = self._timeline_unit_registry
        registered_by_address = {}
        if kill_monitor is not None:
            registered_by_address = {
                stats.get('unit_address'): stats
                for stats in kill_monitor.get_all_stats().values()
            }
        last_attacker_index = {}
        if kill_events and self.pm is not None:
            for unit in unit_by_address.values():
                address = unit.get('address')
                if not address:
                    continue
                try:
                    last_attacker = self.pm.read_int(address + 0x1A0)
                except Exception:
                    continue
                if last_attacker:
                    last_attacker_index.setdefault(last_attacker, []).append(unit)
        # DeathHook gives the exact victim address. Pair events by attacker;
        # when several kills arrive in one poll, use the victim cost as a
        # stable secondary key instead of leaving every event unresolved.
        death_by_attacker = {}
        for death in death_events:
            attacker_addr = death.get('attacker_addr')
            victim_addr = death.get('victim_addr')
            if attacker_addr and victim_addr:
                death_by_attacker.setdefault(attacker_addr, []).append(death)

        # Keep a single pool as a fallback.  Some game paths leave the
        # attacker backlink unavailable in one hook even though the victim
        # address is valid.  A unique death record (or the closest cost match
        # in a small batch) is still a better result than discarding it.
        available_deaths = list(death_events)
        claimed_deaths = set()

        def _victim_info(address):
            if not address:
                return {}
            return (
                unit_by_address.get(address)
                or previous_units.get(address)
                or registered_by_address.get(address)
                or {}
            )

        timeline_kill_events = []
        for event, event_time, event_age in kill_events:
            attacker = unit_by_address.get(event.get('unit_address'), {})
            victim_addr = event.get('victim_addr') or 0
            if not victim_addr:
                candidates = [
                    candidate for candidate in
                    death_by_attacker.get(event.get('unit_address'), [])
                    if id(candidate) not in claimed_deaths
                ]
                if candidates:
                    kill_value = float(event.get('kill_value') or 0)
                    if len(candidates) == 1:
                        chosen = candidates.pop(0)
                    else:
                        def _distance(candidate):
                            info = _victim_info(candidate.get('victim_addr'))
                            cost = float(info.get('cost') or 0)
                            return abs(cost - kill_value) if cost and kill_value else 0
                        chosen = min(candidates, key=_distance)
                    victim_addr = chosen.get('victim_addr') or 0
                    claimed_deaths.add(id(chosen))
                else:
                    # If the backlink differs between hooks, only use a
                    # globally unique candidate, or choose the closest cost
                    # when several deaths arrived together.
                    fallback = [
                        candidate for candidate in available_deaths
                        if id(candidate) not in claimed_deaths
                        and candidate.get('victim_addr')
                    ]
                    if fallback:
                        kill_value = float(event.get('kill_value') or 0)

                        def _fallback_distance(candidate):
                            info = _victim_info(candidate.get('victim_addr'))
                            cost = float(info.get('cost') or 0)
                            return abs(cost - kill_value) if cost and kill_value else 0

                        chosen = min(fallback, key=_fallback_distance)
                        # Do not steal an ambiguous death from unrelated
                        # simultaneous kills unless its cost is informative.
                        chosen_info = _victim_info(chosen.get('victim_addr'))
                        chosen_cost = float(chosen_info.get('cost') or 0)
                        if len(fallback) == 1 or (chosen_cost and kill_value):
                            victim_addr = chosen.get('victim_addr') or 0
                            claimed_deaths.add(id(chosen))
            victim = _victim_info(victim_addr)
            if not victim and victim_addr:
                victim = self._read_unit_identity(victim_addr)
            if not victim:
                victim = self._find_victim_by_last_attacker(
                    event.get('unit_address'),
                    kill_value=event.get('kill_value', 0),
                    last_attacker_index=last_attacker_index,
                )
            if not victim and not victim_addr and event_age < timeline_event_cache_cycles:
                self._timeline_pending_kills.append((event, event_time, event_age + 1))
                continue
            attacker_id = str(event.get('unit_name', '')).lower()
            victim_id = str(victim.get('name') or victim.get('unit_name') or '').lower()
            timeline_kill_events.append({
                'time': event_time,
                'player_address': hex(attacker.get('side_address')) if attacker.get('side_address') else '',
                'attacker_address': hex(event.get('unit_address', 0)) if event.get('unit_address') else '',
                'victim_address': hex(victim.get('address') or victim_addr) if (victim.get('address') or victim_addr) else '',
                'attacker_id': attacker_id,
                'attacker_name': name_mapping.get(attacker_id, event.get('unit_name', attacker_id)) if name_mapping else event.get('unit_name', attacker_id),
                'victim_id': victim_id,
                'victim_name': name_mapping.get(victim_id, victim.get('name') or victim.get('unit_name') or '') if name_mapping else victim.get('name') or victim.get('unit_name') or '',
                'kill_value': round(event.get('kill_value', 0)),
            })
        if direct_kill_hook is not None and getattr(direct_kill_hook, 'installed', False):
            # Direct events already contain both type IDs and addresses.  Do
            # not run the legacy veterancy/death-address pairing path.
            timeline_kill_events = direct_timeline_events
            self._timeline_pending_kills = []
            self._timeline_pending_deaths = []
        self._timeline_pending_deaths.extend(
            (event, 0) for event in available_deaths
            if id(event) not in claimed_deaths
        )
        self._timeline_unit_registry.update({
            address: {
                'name': unit.get('name', ''),
                'cost': unit.get('cost', 0),
                'side_address': unit.get('side_address'),
                'address': address,
                'type': unit.get('type', ''),
            }
            for address, unit in unit_by_address.items()
        })

        # ── 注册新单位到击杀监控器 ──
        if kill_monitor is not None:
            registered = kill_monitor.get_registered_addresses()
            for unit in infantry_list + vehicle_list:
                if unit['address'] not in registered:
                    kill_monitor.register_unit(
                        unit['address'], unit['cost'],
                        unit_name=unit['name'], unit_type=unit['type']
                    )

        # ── 辅助函数：获取单个单位的击杀价值 ──
        VETERANCY_OFFSET = 0x150
        def get_kill_value(unit):
            """获取单位的真实击杀价值
            
            优先从 KillValueMonitor 中获取（Hook 记录的真实累计值，不受3星截断影响），
            如果没有 monitor 则 fallback 到从内存读取经验值计算（会受截断影响）。
            """
            # 优先从 KillValueMonitor 获取真实击杀价值
            if direct_kill_hook is not None and getattr(direct_kill_hook, 'installed', False):
                return round(self._direct_kill_totals.get(unit.get('address'), 0))
            if kill_monitor is not None:
                unit_stats = kill_monitor.get_unit_stats(unit['address'])
                if unit_stats is not None:
                    return round(unit_stats['total_kill_value'])
            
            # fallback：从内存读取经验值（注意：3星后会被截断为2.0）
            VETERAN_RATIO = 3
            try:
                vet_bytes = pm.read_bytes(unit['address'] + VETERANCY_OFFSET, 4)
                vet = struct.unpack('<f', vet_bytes)[0]
            except:
                vet = 0.0
            return round(vet * unit['cost'] * VETERAN_RATIO)

        # ── 辅助函数：将单位列表转换为以地址为key的字典 ──
        def build_unit_dict(unit_list, has_kill_value=False):
            """将单位列表转换为 {hex(address): {单位信息}} 的字典"""
            result = {}
            for unit in unit_list:
                addr_key = hex(unit['address'])
                unit_id = unit['name'].lower()
                cn_name = name_mapping.get(unit_id, unit['name']) if name_mapping else unit['name']
                info = {
                    'ID': unit_id,
                    'name': cn_name,
                    'current_health': unit.get('current_health', 0),
                    'full_health': unit.get('full_health', 0),
                    'star': unit['star'],
                }
                if has_kill_value:
                    info['kill_value'] = get_kill_value(unit)
                result[addr_key] = info
            return result

        # ── 构建快照 ──
        player_records = {}
        for player_address, player_info in all_players_address.items():
            player_key = hex(player_address)
            player_records[player_key] = {
                'player_address': player_key,
                'player_name': player_info.get('player_name', ''),
                'country': player_info.get('country_name', ''),
                'map_position': player_info.get('map_position'),
                'player_type': player_info.get('player_type', ''),
                'is_human': bool(player_info.get('is_human', False)),
                'is_current_player_controlled': bool(player_info.get('is_current_player_controlled', False)),
                'current_money': self.get_money(player_address),
                'current_score': self.get_score(player_address),
                'vehicle': build_unit_dict(
                    [u for u in vehicle_list if u.get('side_address') == player_address],
                    has_kill_value=True,
                ),
                'infantry': build_unit_dict(
                    [u for u in infantry_list if u.get('side_address') == player_address],
                    has_kill_value=True,
                ),
                'aircraft': build_unit_dict(
                    [u for u in aircraft_list if u.get('side_address') == player_address],
                    has_kill_value=True,
                ),
                'building': build_unit_dict(
                    [u for u in building_list if u.get('side_address') == player_address],
                    has_kill_value=True,
                ),
                'kill_events': [
                    event for event in timeline_kill_events
                    if event.get('player_address') == player_key
                ],
            }

        snapshot = {
            'current_time': current_time,
            'current_money': money,
            'current_vehicle': build_unit_dict(own_lists['vehicle'], has_kill_value=True),
            'current_infantry': build_unit_dict(own_lists['infantry'], has_kill_value=True),
            'current_aircraft': build_unit_dict(own_lists['aircraft'], has_kill_value=True),
            'current_building': build_unit_dict(own_lists['building'], has_kill_value=True),
            'current_score': self.get_score(my_address),
            'kill_events': [
                event for event in timeline_kill_events
                if my_address is not None and event.get('player_address') == hex(my_address)
            ],
            'player_records': player_records,
        }

        return snapshot

    def get_ai_country_names(self):
        """获取当前游戏中所有AI玩家的国家名称列表
        
        返回:
            list: AI国家名称列表，例如 ['Americans', 'French']
        """
        all_players = self.get_player_AI_address()
        if all_players is None:
            return []
        ai_countries = []
        for addr, info in all_players.items():
            if not info['is_human'] and info['country_name'] not in ['Civilian', 'Special']:
                ai_countries.append(info['country_name'])
        return ai_countries

def monitor_all_kill_values(gamememory_reader, poll_interval=0.1, refresh_interval=5.0):
    """
    监控所有人类玩家的步兵和坦克的击杀价值
    
    参数:
        gamememory_reader: GameMemoryReader 实例
        poll_interval: 轮询间隔（秒），默认 0.1s
        refresh_interval: 单位列表刷新间隔（秒），默认 5s
    """
    kernel32 = ctypes.windll.kernel32
    
    print("=" * 80)
    print("  RA2/YR 全局击杀价值监控")
    print("=" * 80)
    print()
    
    # 获取进程句柄
    pid = get_process_id("gamemd.exe")
    if pid is None:
        print("  错误：找不到 gamemd.exe 进程！")
        return
    
    handle = kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
    if handle == 0:
        print("  错误：无法打开进程，请以管理员身份运行！")
        return
    
    print(f"  进程 PID: {pid}")
    
    # 创建监控器
    monitor = KillValueMonitor(handle)
    
    try:
        # 安装 Hook
        print("\n[1] 安装 Hook...")
        if not monitor.install():
            print("  Hook 安装失败！")
            return
        
        # 获取初始单位列表
        print("\n[2] 扫描玩家单位...")
        all_players_address = gamememory_reader.get_player_AI_address()
        registered_addresses = set()  # 已注册的单位地址集合（全部玩家单位，用于经验升级监控）
        hook_capable_addresses = set()  # 只含有辐射/动画伤害能力的单位（用于 DeathHook 归属查找）
        # 玩家自己的 House 地址（用于过滤玩家自己单位的死亡事件）
        _my_house_addr = gamememory_reader._get_current_human_player_address(all_players_address) if all_players_address else None
        
        def refresh_unit_list():
            """刷新单位列表，注册新单位"""
            nonlocal registered_addresses, hook_capable_addresses, _my_house_addr
            players = gamememory_reader.get_player_AI_address()
            if players is None:
                return 0
            
            # 每次刷新时更新玩家 House 地址
            _my_house_addr = gamememory_reader._get_current_human_player_address(players)

            new_count = 0
            # 获取步兵列表
            infantry_list = gamememory_reader.get_infantry_list(all_players_address=players)
            for unit in infantry_list:
                if unit['address'] not in registered_addresses:
                    monitor.register_unit(
                        unit['address'], unit['cost'],
                        unit_name=unit['name'], unit_type='infantry'
                    )
                    registered_addresses.add(unit['address'])
                    # 只有具备辐射或动画伤害能力的单位才加入 hook 归属查找表
                    if unit.get('has_radiation_weapon') or unit.get('has_anim_damage_weapon'):
                        hook_capable_addresses.add(unit['address'])
                    new_count += 1
            
            # 获取坦克列表
            vehicle_list = gamememory_reader.get_vehicle_list(all_players_address=players)
            for unit in vehicle_list:
                if unit['address'] not in registered_addresses:
                    monitor.register_unit(
                        unit['address'], unit['cost'],
                        unit_name=unit['name'], unit_type='vehicle'
                    )
                    registered_addresses.add(unit['address'])
                    # 只有具备辐射或动画伤害能力的单位才加入 hook 归属查找表
                    if unit.get('has_radiation_weapon') or unit.get('has_anim_damage_weapon'):
                        hook_capable_addresses.add(unit['address'])
                    new_count += 1
            
            return new_count
        
        # 首次扫描
        new_count = refresh_unit_list()
        print(f"  已注册 {len(registered_addresses)} 个单位（步兵+坦克）")
        
        # 开始监控
        print(f"\n{'='*80}")
        print("  Hook 已安装，开始全局击杀价值监控...")
        print(f"{'='*80}")
        print()
        print("  提示：")
        print(f"  - 每 {refresh_interval}s 自动刷新单位列表（检测新造的单位）")
        print("  - 按 Ctrl+C 停止监控（会自动恢复原始代码）")
        print()
        
        # 表头
        print(f"  {'时间':<8} {'单位名称':<12} {'类型':<8} {'造价':<6} {'增量':<10} {'击杀价值':<10} {'单位累计':<10} {'等级'}")
        print(f"  {'-'*80}")
        
        start_time = time.time()
        last_refresh_time = start_time
        last_status_time = start_time
        last_debug_time = start_time  # 每5秒打印一次Hook状态（调试用）
        total_events = 0
        # 用于去重：记录「本轮经验升级事件」中已处理的 victim_addr
        # 直击击杀会同时触发经验升级和单位死亡两路，死亡路需跳过已记录的 victim
        _direct_kill_victims = set()  # 每轮 poll 后清空

        # ── 安装单位死亡 Hook        # 原理：Shellcode 在 [esi+0x1A0]==0 时，直接遍历 Python 维护的辐射工兵表，
        # 用曼哈顿距离找最近的辐射工兵，同步写入 [esi+0x1A0]，无时序问题。
        # Python 端只需持续调用 death_hook.update_units() 更新辐射工兵表即可。
        death_hook = DeathHook(handle)
        death_hook.install(verbose=True)
        _last_death_stats = {'trigger_count': 0, 'patched_count': 0, 'last_victim_addr': 0}  # 调试用
        _death_kill_read_idx = 0  # 击杀环形缓冲区读取索引

        try:
            while True:
                time.sleep(poll_interval)
                
                # 定期刷新单位列表（检测新造的单位）
                now = time.time()
                if now - last_refresh_time >= refresh_interval:
                    last_refresh_time = now
                    new_count = refresh_unit_list()
                    if new_count > 0:
                        elapsed = now - start_time
                        print(f"  {elapsed:.0f}s{'':>3} {'[刷新]':<12} 新增 {new_count} 个单位，总计 {len(registered_addresses)} 个")

                # ── 每 5 秒强制打印一次 Hook 状态（调试用，确认 Hook 是否在工作）──
                if now - last_debug_time >= 5.0:
                    last_debug_time = now
                    elapsed_dbg = now - start_time
                    if death_hook.installed:
                        stats_dbg = death_hook.read_stats()
                        print(f"  {elapsed_dbg:.0f}s{'':>3} [Hook状态] installed=True  trigger={stats_dbg['trigger_count']}  patched={stats_dbg['patched_count']}  last_victim=0x{stats_dbg['last_victim_addr']:08X}", flush=True)
                    else:
                        print(f"  {elapsed_dbg:.0f}s{'':>3} [Hook状态] installed=False  ← Hook未安装！", flush=True)

                # ── 更新 DeathHook 辐射工兵表（Shellcode 直接读取，同步完成归属）──
                if death_hook.installed:
                    try:
                        # 构建辐射/动画伤害单位列表：(addr, x, y)，只含有实际能造成辐射/动画伤害的单位
                        units_for_hook = []
                        for unit_addr in hook_capable_addresses:
                            xb = read_mem(handle, unit_addr + 0x9C, 4)
                            yb = read_mem(handle, unit_addr + 0xA0, 4)
                            if xb and yb:
                                x = struct.unpack('<i', xb)[0]
                                y = struct.unpack('<i', yb)[0]
                                units_for_hook.append((unit_addr, x, y))
                        death_hook.update_units(units_for_hook)

                        # 调试：打印 Shellcode 触发统计（任何单位死亡都会触发）
                        stats = death_hook.read_stats()
                        if stats['trigger_count'] > _last_death_stats['trigger_count']:
                            delta_trigger = stats['trigger_count'] - _last_death_stats['trigger_count']
                            elapsed = time.time() - start_time
                            # 尝试读取死亡单位名称
                            victim_addr = stats.get('last_victim_addr', 0)
                            victim_name = '未知'
                            if victim_addr and victim_addr > 0x10000:
                                try:
                                    type_list_b = read_mem(handle, victim_addr + 0x6C4, 4)
                                    if type_list_b and len(type_list_b) == 4:
                                        type_list = struct.unpack('<I', type_list_b)[0]
                                        if type_list > 0x10000:
                                            name_b = read_mem(handle, type_list + 0x24, 32)
                                            if name_b:
                                                victim_name = name_b.split(b'\x00')[0].decode('ascii', errors='replace')
                                except Exception as e_name:
                                    victim_name = f'读取失败({e_name})'
                            attacker_info = ''
                            if stats['patched_count'] > _last_death_stats['patched_count']:
                                delta_patch = stats['patched_count'] - _last_death_stats['patched_count']
                                attacker_info = f' ← 动画归属修复 +{delta_patch}'
                            print(f"  {elapsed:.1f}s{'':>3} [死亡] 单位 {victim_name}（地址 0x{victim_addr:08X}）死亡，触发 +{delta_trigger} 次{attacker_info}", flush=True)
                            _last_death_stats = dict(stats)

                        # ── 先轮询经验升级事件（直击击杀），记录 victim_addr 用于后续去重 ──
                        _direct_kill_victims.clear()
                        events = monitor.poll_events()
                        for event in events:
                            total_events += 1
                            elapsed = time.time() - start_time
                            time_str = f"{elapsed:.1f}s"
                            
                            # 读取游戏中的经验值
                            game_vet = read_float(handle, event['vet_addr'])
                            rank = get_rank_name(game_vet or event['new_vet'])
                            
                            is_capped = (game_vet is not None and game_vet >= 2.0 and event['new_vet'] > 2.0)
                            cap_marker = " ⚠截断" if is_capped else ""
                            
                            type_label = "步兵" if event['unit_type'] == 'infantry' else "坦克"

                            # 尝试读取被杀单位名称
                            victim_name = ""
                            victim_addr = event.get('victim_addr', 0)
                            if victim_addr and victim_addr > 0x10000:
                                try:
                                    type_ptr_b = read_mem(handle, victim_addr + 0x6C4, 4)
                                    if type_ptr_b and len(type_ptr_b) == 4:
                                        type_ptr = struct.unpack('<I', type_ptr_b)[0]
                                        if type_ptr > 0x10000:
                                            name_b = read_mem(handle, type_ptr + 0x24, 32)
                                            if name_b:
                                                victim_name = name_b.split(b'\x00')[0].decode('ascii', errors='replace')
                                except Exception:
                                    pass
                            victim_info = f" → 击杀:{victim_name}(0x{victim_addr:08X})" if victim_name else (f" → 0x{victim_addr:08X}" if victim_addr > 0x10000 else "")
                            
                            # 记录本次直击击杀的 victim_addr，供死亡路去重
                            if victim_addr and victim_addr > 0x10000:
                                _direct_kill_victims.add(victim_addr)

                            print(f"  {time_str:<8} {event['unit_name']:<12} {type_label:<8} ${event['unit_cost']:<5} +{event['delta']:<9.4f} {event['kill_value']:<10.0f} {event['total_kill_value']:<10.0f} {rank}{cap_marker}{victim_info}")

                        # ── 再轮询死亡地址击杀事件，对直击击杀去重，只保留动画击杀 ──
                        kill_events, _death_kill_read_idx = death_hook.poll_kill_events(_death_kill_read_idx)
                        for ke in kill_events:
                            elapsed = time.time() - start_time
                            time_str = f"{elapsed:.1f}s"
                            victim_addr   = ke['victim_addr']
                            attacker_addr = ke['attacker_addr']

                            # ── 去重：若该 victim 已被经验升级路记录（直击击杀），跳过 ──
                            if victim_addr in _direct_kill_victims:
                                continue

                            # 找到攻击者（辐射工兵）在 monitor 中的注册信息
                            attacker_vet_addr = attacker_addr + VETERANCY_OFFSET
                            attacker_unit = monitor.units.get(attacker_vet_addr)
                            if attacker_unit is None:
                                # 攻击者不在监控列表，跳过
                                continue

                            # 从游戏内存读取死亡单位的造价
                            # TechnoClass + 0x6C4 → TypeClass 指针
                            # 造价在 TypeClass + 0x610（已验证偏移）
                            victim_cost = 1000  # 默认值
                            try:
                                type_ptr_b = read_mem(handle, victim_addr + 0x6C4, 4)
                                if type_ptr_b and len(type_ptr_b) == 4:
                                    type_ptr = struct.unpack('<I', type_ptr_b)[0]
                                    if type_ptr > 0x10000:
                                        cost_b = read_mem(handle, type_ptr + 0x610, 4)
                                        if cost_b and len(cost_b) == 4:
                                            victim_cost = struct.unpack('<i', cost_b)[0]
                                            if victim_cost <= 0 or victim_cost > 100000:
                                                victim_cost = 1000  # 无效值则用默认
                            except Exception:
                                pass

                            # 计算击杀价值（按造价）
                            kill_value = victim_cost

                            # 更新攻击者统计
                            attacker_unit['kill_count'] += 1
                            attacker_unit['total_kill_value'] += kill_value

                            total_events += 1
                            rank = get_rank_name(attacker_unit.get('last_vet', 0.0))
                            type_label = "步兵" if attacker_unit['unit_type'] == 'infantry' else "坦克"
                            print(f"  {time_str:<8} {attacker_unit['unit_name']:<12} {type_label:<8} ${attacker_unit['unit_cost']:<5} {'🔥动画':<9} {kill_value:<10.0f} {attacker_unit['total_kill_value']:<10.0f} {rank} 🔥动画击杀", flush=True)

                    except Exception as e_hook:
                        elapsed = time.time() - start_time
                        print(f"  {elapsed:.1f}s{'':>3} [DeathHook异常] {e_hook}", flush=True)
                else:
                    # Hook 未安装，每 10 秒提示一次
                    if not hasattr(death_hook, '_warn_printed'):
                        death_hook._warn_printed = False
                    if not death_hook._warn_printed:
                        print(f"  [DeathHook] ⚠ Hook 未安装，死亡检测不可用（trigger_count 将始终为 0）", flush=True)
                        death_hook._warn_printed = True

                    # Hook 未安装时，仍然处理经验升级事件
                    _direct_kill_victims.clear()
                    events = monitor.poll_events()
                    for event in events:
                        total_events += 1
                        elapsed = time.time() - start_time
                        time_str = f"{elapsed:.1f}s"
                        game_vet = read_float(handle, event['vet_addr'])
                        rank = get_rank_name(game_vet or event['new_vet'])
                        is_capped = (game_vet is not None and game_vet >= 2.0 and event['new_vet'] > 2.0)
                        cap_marker = " ⚠截断" if is_capped else ""
                        type_label = "步兵" if event['unit_type'] == 'infantry' else "坦克"
                        victim_addr = event.get('victim_addr', 0)
                        victim_info = f" → 0x{victim_addr:08X}" if victim_addr > 0x10000 else ""
                        print(f"  {time_str:<8} {event['unit_name']:<12} {type_label:<8} ${event['unit_cost']:<5} +{event['delta']:<9.4f} {event['kill_value']:<10.0f} {event['total_kill_value']:<10.0f} {rank}{cap_marker}{victim_info}")
                
                # 每 30 秒输出一次汇总
                if now - last_status_time >= 30:
                    last_status_time = now
                    elapsed = now - start_time
                    summary = monitor.get_summary()
                    print(f"  {elapsed:.0f}s{'':>3} {'[汇总]':<12} 监控 {summary['total_units']} 个单位 | 总击杀 {summary['total_kills']} 次 | 总价值 {summary['total_kill_value']:.0f}")
        
        except KeyboardInterrupt:
            death_hook.uninstall()
            pass
        
        # 最终统计
        elapsed = time.time() - start_time
        summary = monitor.get_summary()
        
        print(f"\n\n{'='*80}")
        print(f"  ★★★ 全局击杀价值统计 ★★★")
        print(f"{'='*80}")
        print()
        print(f"  监控时长: {elapsed:.1f} 秒 ({elapsed/60:.1f} 分钟)")
        print(f"  监控单位数: {summary['total_units']}")
        print(f"  总击杀次数: {summary['total_kills']}")
        print(f"  总击杀价值: {summary['total_kill_value']:.0f}")
        print()
        
        # 按单位统计
        all_stats = monitor.get_all_stats()
        # 按击杀价值排序
        sorted_units = sorted(
            all_stats.values(),
            key=lambda u: u['total_kill_value'],
            reverse=True
        )
        
        # 只显示有击杀的单位
        active_units = [u for u in sorted_units if u['kill_count'] > 0]
        
        if active_units:
            print(f"  ── 各单位击杀排行 ──")
            print(f"  {'#':<4} {'名称':<12} {'类型':<8} {'造价':<6} {'击杀数':<8} {'击杀价值':<12} {'真实经验':<12} {'等级'}")
            print(f"  {'-'*76}")
            
            for i, unit in enumerate(active_units):
                game_vet = read_float(handle, unit['vet_addr'])
                rank = get_rank_name(game_vet or unit['real_total_vet'])
                type_label = "步兵" if unit['unit_type'] == 'infantry' else "坦克"
                print(f"  {i+1:<4} {unit['unit_name']:<12} {type_label:<8} ${unit['unit_cost']:<5} {unit['kill_count']:<8} {unit['total_kill_value']:<12.0f} {unit['real_total_vet']:<12.4f} {rank}")
            
            # 按单位类型汇总
            print(f"\n  ── 按类型汇总 ──")
            type_stats = {}
            for unit in active_units:
                t = unit['unit_type']
                if t not in type_stats:
                    type_stats[t] = {'count': 0, 'kills': 0, 'value': 0.0}
                type_stats[t]['count'] += 1
                type_stats[t]['kills'] += unit['kill_count']
                type_stats[t]['value'] += unit['total_kill_value']
            
            for t, stats in type_stats.items():
                type_label = "步兵" if t == 'infantry' else "坦克"
                print(f"  {type_label}: {stats['count']} 个单位, {stats['kills']} 次击杀, 总价值 {stats['value']:.0f}")
            
            # 按单位名称汇总
            print(f"\n  ── 按单位名称汇总 ──")
            name_stats = {}
            for unit in active_units:
                n = unit['unit_name']
                if n not in name_stats:
                    name_stats[n] = {'count': 0, 'kills': 0, 'value': 0.0, 'cost': unit['unit_cost']}
                name_stats[n]['count'] += 1
                name_stats[n]['kills'] += unit['kill_count']
                name_stats[n]['value'] += unit['total_kill_value']
            
            sorted_names = sorted(name_stats.items(), key=lambda x: x[1]['value'], reverse=True)
            print(f"  {'名称':<12} {'造价':<6} {'单位数':<8} {'总击杀':<8} {'总价值':<12}")
            print(f"  {'-'*50}")
            for name, stats in sorted_names:
                print(f"  {name:<12} ${stats['cost']:<5} {stats['count']:<8} {stats['kills']:<8} {stats['value']:<12.0f}")
        else:
            print("  没有检测到任何击杀事件。")
        
        print()
    
    finally:
        monitor.uninstall()
        kernel32.CloseHandle(handle)


def main():
    gamememory_reader = GameMemoryReader('gamemd.exe')
    if gamememory_reader.pm is None:
        print("无法连接到游戏进程！")
        return
    
    print("\n选择模式：")
    print("  1. 查看当前单位列表")
    print("  2. 全局击杀价值监控")
    choice = input("\n请输入选项 (1/2): ").strip()
    
    if choice == '1':
        player_AI_address = gamememory_reader.get_player_AI_address()
        is_lan = gamememory_reader.is_lan_game()
        print("\n=== 步兵列表 ===")
        infantry_list = gamememory_reader.get_infantry_list(all_players_address=player_AI_address, is_lan=is_lan)
        for i, unit in enumerate(infantry_list):
            print(f"  {i+1}. {unit['name']:<12} 造价=${unit['cost']:<5} 星级={unit['star']} 地址={hex(unit['address'])}")
        print(f"  共 {len(infantry_list)} 个步兵")
        
        print("\n=== 坦克列表 ===")
        vehicle_list = gamememory_reader.get_vehicle_list(all_players_address=player_AI_address, is_lan=is_lan)
        # for i, unit in enumerate(vehicle_list):
        #     print(f"  {i+1}. {unit['name']:<12} 造价=${unit['cost']:<5} 星级={unit['star']} 地址={hex(unit['address'])}")
        print(f"  共 {len(vehicle_list)} 个坦克")

        current_player_name = gamememory_reader.get_current_player_name()
        print(f"当前玩家名称: {current_player_name}")
        player_list= gamememory_reader.get_gameover_player_info(len(player_AI_address))
        print(f"游戏结束玩家信息:")
        for key in player_list:
            print(f"玩家: {key}\n {player_list[key]}")

    elif choice == '2':
        monitor_all_kill_values(gamememory_reader)
    
    else:
        print("无效选项")
    

if __name__ == "__main__":
    main()
