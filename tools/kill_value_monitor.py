"""
RA2/YR 全局击杀价值监控工具（独立运行脚本）

依赖 launcher_lib，需在项目根目录下运行：
    python tools/kill_value_monitor.py
"""
import os
import sys
import ctypes
import struct
import time

# 将项目根目录加入 sys.path，使 launcher_lib 可被导入
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from launcher_lib.utils.track_kill_value_hook3 import (
    KillValueMonitor, DeathHook, get_process_id, read_mem, read_float,
    get_rank_name, VETERANCY_OFFSET, PROCESS_ALL_ACCESS,
)
from launcher_lib.utils.jizhiduqu3 import GameMemoryReader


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
        last_debug_time = start_time
        total_events = 0
        _direct_kill_victims = set()

        # 安装单位死亡 Hook
        death_hook = DeathHook(handle)
        death_hook.install(verbose=True)
        _last_death_stats = {'trigger_count': 0, 'patched_count': 0, 'last_victim_addr': 0}
        _death_kill_read_idx = 0

        try:
            while True:
                time.sleep(poll_interval)

                now = time.time()
                if now - last_refresh_time >= refresh_interval:
                    last_refresh_time = now
                    new_count = refresh_unit_list()
                    if new_count > 0:
                        elapsed = now - start_time
                        print(f"  {elapsed:.0f}s{'':>3} {'[刷新]':<12} 新增 {new_count} 个单位，总计 {len(registered_addresses)} 个")

                if now - last_debug_time >= 5.0:
                    last_debug_time = now
                    elapsed_dbg = now - start_time
                    if death_hook.installed:
                        stats_dbg = death_hook.read_stats()
                        print(f"  {elapsed_dbg:.0f}s{'':>3} [Hook状态] installed=True  trigger={stats_dbg['trigger_count']}  patched={stats_dbg['patched_count']}  last_victim=0x{stats_dbg['last_victim_addr']:08X}", flush=True)
                    else:
                        print(f"  {elapsed_dbg:.0f}s{'':>3} [Hook状态] installed=False  ← Hook未安装！", flush=True)

                if death_hook.installed:
                    try:
                        units_for_hook = []
                        for unit_addr in hook_capable_addresses:
                            xb = read_mem(handle, unit_addr + 0x9C, 4)
                            yb = read_mem(handle, unit_addr + 0xA0, 4)
                            if xb and yb:
                                x = struct.unpack('<i', xb)[0]
                                y = struct.unpack('<i', yb)[0]
                                units_for_hook.append((unit_addr, x, y))
                        death_hook.update_units(units_for_hook)

                        stats = death_hook.read_stats()
                        if stats['trigger_count'] > _last_death_stats['trigger_count']:
                            delta_trigger = stats['trigger_count'] - _last_death_stats['trigger_count']
                            elapsed = time.time() - start_time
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
                            if victim_addr and victim_addr > 0x10000:
                                _direct_kill_victims.add(victim_addr)
                            print(f"  {time_str:<8} {event['unit_name']:<12} {type_label:<8} ${event['unit_cost']:<5} +{event['delta']:<9.4f} {event['kill_value']:<10.0f} {event['total_kill_value']:<10.0f} {rank}{cap_marker}{victim_info}")

                        kill_events, _death_kill_read_idx = death_hook.poll_kill_events(_death_kill_read_idx)
                        for ke in kill_events:
                            elapsed = time.time() - start_time
                            time_str = f"{elapsed:.1f}s"
                            victim_addr   = ke['victim_addr']
                            attacker_addr = ke['attacker_addr']
                            if victim_addr in _direct_kill_victims:
                                continue
                            attacker_vet_addr = attacker_addr + VETERANCY_OFFSET
                            attacker_unit = monitor.units.get(attacker_vet_addr)
                            if attacker_unit is None:
                                continue
                            victim_cost = 1000
                            try:
                                type_ptr_b = read_mem(handle, victim_addr + 0x6C4, 4)
                                if type_ptr_b and len(type_ptr_b) == 4:
                                    type_ptr = struct.unpack('<I', type_ptr_b)[0]
                                    if type_ptr > 0x10000:
                                        cost_b = read_mem(handle, type_ptr + 0x610, 4)
                                        if cost_b and len(cost_b) == 4:
                                            victim_cost = struct.unpack('<i', cost_b)[0]
                                            if victim_cost <= 0 or victim_cost > 100000:
                                                victim_cost = 1000
                            except Exception:
                                pass
                            kill_value = victim_cost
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
                    if not getattr(death_hook, '_warn_printed', False):
                        print(f"  [DeathHook] ⚠ Hook 未安装，死亡检测不可用（trigger_count 将始终为 0）", flush=True)
                        death_hook._warn_printed = True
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

                if now - last_status_time >= 30:
                    last_status_time = now
                    elapsed = now - start_time
                    summary = monitor.get_summary()
                    print(f"  {elapsed:.0f}s{'':>3} {'[汇总]':<12} 监控 {summary['total_units']} 个单位 | 总击杀 {summary['total_kills']} 次 | 总价值 {summary['total_kill_value']:.0f}")

        except KeyboardInterrupt:
            death_hook.uninstall()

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

        all_stats = monitor.get_all_stats()
        sorted_units = sorted(all_stats.values(), key=lambda u: u['total_kill_value'], reverse=True)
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
    monitor_all_kill_values(gamememory_reader)


if __name__ == "__main__":
    main()
