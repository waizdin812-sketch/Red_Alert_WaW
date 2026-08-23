"""
RA2/YR 单位击杀价值监控模块（环形缓冲区 Hook 版）

原理：
  通过在 gamemd.exe 的经验值更新函数中注入代码（Code Cave Hook），
  在引擎截断经验值之前，将真实的经验增量保存到环形缓冲区中。
  Python 脚本轮询读取缓冲区，就能得到精确的击杀价值。

  环形缓冲区方案（相比单槽版本）：
  - 支持同时监控所有单位（不限于单个单位）
  - 256 个槽位，0.1s 轮询间隔下支持每秒 2560 次事件，几乎零丢失
  - Hook 代码仅多 5 条指令，仍然纳秒级执行

Hook 点：0x00C2CCC6（fadd dword ptr [ecx] 之前）
  在 fadd 之前先读取 [ecx] 的旧经验值，执行 fadd 后保存真实新经验值。
  通过 ecx（单位+0x150 的地址）识别是哪个单位。

环形缓冲区布局：
  Header (16 字节):
    +0x00: DWORD  write_index  (写入索引，Hook 每次触发后递增)
    +0x04: DWORD  reserved1
    +0x08: DWORD  reserved2
    +0x0C: DWORD  reserved3

  Slots (256 × 16 字节 = 4096 字节):
    每个 Slot (16 字节):
      +0x00: float  new_vet    (新经验值，fadd 之后，未截断)
      +0x04: DWORD  vet_addr   (ecx 的值，即 攻击者基址+0x150)
      +0x08: float  old_vet    (旧经验值，fadd 之前 [ecx] 的实际值)
      +0x0C: DWORD  victim_addr (被杀单位地址，来自 [ecx+0x50] = [攻击者+0x1A0])

  总大小: 16 + 4096 = 4112 字节

使用方法：
  方式一：独立运行（监控单个单位）
    python track_kill_value_hook.py

  方式二：作为模块导入（监控所有单位）
    from track_kill_value_hook import KillValueMonitor
    monitor = KillValueMonitor(handle)
    monitor.install()
    events = monitor.poll_events()  # 返回所有新的击杀事件
    monitor.uninstall()
"""

import ctypes
import ctypes.wintypes as wintypes
from collections import deque
import struct
import threading
import time


# ============================================================
# 配置区（独立运行时使用）
# ============================================================

# 要监控的单位地址（独立运行时使用）
UNIT_ADDRESS = 0x170A0400  # ← 改成你的单位地址

# 该单位的造价
UNIT_COST = 700  # ← 改成你的单位造价

# 进程名
PROCESS_NAME = "gamemd.exe"

# 轮询间隔（秒）
POLL_INTERVAL = 0.1

# 经验值偏移
VETERANCY_OFFSET = 0x150

# 血量偏移
HEALTH_OFFSET = 0x6C

VETERAN_RATIO = 3

# ============================================================
# Hook 相关常量
# ============================================================

# Hook 点：fadd dword ptr [ecx] 的地址（在经验值累加之前）
HOOK_ADDRESS = 0x00C2CCC6

# 需要覆盖的原始指令（10 字节）：
# 00C2CCC6: D8 01                 fadd dword ptr [ecx]    (2字节)
# 00C2CCC8: D9 11                 fst dword ptr [ecx]     (2字节)
# 00C2CCCA: 8B 15 E0 71 88 00     mov edx,[0x008871E0]    (6字节)
ORIGINAL_BYTES_LEN = 10
RETURN_ADDRESS = HOOK_ADDRESS + ORIGINAL_BYTES_LEN  # 0x00C2CCD0

# 原始代码字节（用于验证和恢复）
EXPECTED_ORIGINAL_BYTES = b'\xD8\x01\xD9\x11\x8B\x15\xE0\x71\x88\x00'

# 环形缓冲区参数
RING_BUFFER_SLOTS = 4096      # 槽位数量（必须是 2 的幂）
RING_BUFFER_SLOT_SIZE = 16    # 每个槽 16 字节
RING_BUFFER_HEADER_SIZE = 16  # 头部 16 字节
RING_BUFFER_TOTAL_SIZE = RING_BUFFER_HEADER_SIZE + RING_BUFFER_SLOTS * RING_BUFFER_SLOT_SIZE

# ============================================================
# Windows API 定义
# ============================================================
PROCESS_ALL_ACCESS = 0x1F0FFF
MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
MEM_RELEASE = 0x8000
PAGE_EXECUTE_READWRITE = 0x40
PAGE_READWRITE = 0x04

class PROCESSENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", ctypes.c_char * 260),
    ]

kernel32 = ctypes.windll.kernel32


def get_process_id(process_name):
    """通过进程名获取 PID"""
    TH32CS_SNAPPROCESS = 0x00000002
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snapshot == -1:
        return None
    pe = PROCESSENTRY32()
    pe.dwSize = ctypes.sizeof(PROCESSENTRY32)
    if kernel32.Process32First(snapshot, ctypes.byref(pe)):
        while True:
            name = pe.szExeFile.decode('utf-8', errors='ignore').lower()
            if name == process_name.lower():
                pid = pe.th32ProcessID
                kernel32.CloseHandle(snapshot)
                return pid
            if not kernel32.Process32Next(snapshot, ctypes.byref(pe)):
                break
    kernel32.CloseHandle(snapshot)
    return None


def read_mem(handle, address, size):
    """读取进程内存"""
    buf = ctypes.create_string_buffer(size)
    bytes_read = ctypes.c_size_t(0)
    result = kernel32.ReadProcessMemory(
        handle, ctypes.c_void_p(address), buf, size, ctypes.byref(bytes_read)
    )
    if result == 0:
        return None
    return buf.raw[:bytes_read.value]


def write_mem(handle, address, data):
    """写入进程内存"""
    buf = ctypes.create_string_buffer(data)
    bytes_written = ctypes.c_size_t(0)
    result = kernel32.WriteProcessMemory(
        handle, ctypes.c_void_p(address), buf, len(data), ctypes.byref(bytes_written)
    )
    return result != 0


def read_dword(handle, address):
    data = read_mem(handle, address, 4)
    if data and len(data) == 4:
        return struct.unpack('<I', data)[0]
    return None


def read_float(handle, address):
    import math
    data = read_mem(handle, address, 4)
    if data and len(data) == 4:
        val = struct.unpack('<f', data)[0]
        if math.isnan(val) or math.isinf(val):
            return None
        return val
    return None


def alloc_mem(handle, size, address=0):
    """在目标进程中分配内存"""
    addr = kernel32.VirtualAllocEx(
        handle, ctypes.c_void_p(address), size,
        MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE
    )
    return addr


def free_mem(handle, address):
    """释放目标进程中的内存"""
    kernel32.VirtualFreeEx(handle, ctypes.c_void_p(address), 0, MEM_RELEASE)


def set_mem_protection(handle, address, size, protection):
    """修改内存保护属性"""
    old_protect = ctypes.c_ulong(0)
    result = kernel32.VirtualProtectEx(
        handle, ctypes.c_void_p(address), size,
        protection, ctypes.byref(old_protect)
    )
    return old_protect.value if result else None


def get_rank_name(veterancy):
    if veterancy >= 2.0:
        return "精英 ★★★"
    elif veterancy >= 1.0:
        return "老兵 ★★"
    else:
        return "新兵 ★"


class RingBufferHook:
    """
    环形缓冲区 Code Cave Hook 管理器

    在 0x00C2CCC6 处注入跳转，跳到代码洞中。
    代码洞将每次经验值更新事件写入环形缓冲区的下一个槽位。
    Python 端通过 read_index 追赶 write_index 来读取所有事件。
    """

    def __init__(self, handle):
        self.handle = handle
        self.cave_addr = 0        # 代码洞地址
        self.ring_addr = 0        # 环形缓冲区地址
        self.original_bytes = b'' # 原始代码备份
        self.installed = False

    def install(self, verbose=True):
        """安装 Hook"""
        if verbose:
            print("  [Hook] 安装环形缓冲区 Code Cave Hook...")

        # 1. 备份原始代码
        self.original_bytes = read_mem(self.handle, HOOK_ADDRESS, ORIGINAL_BYTES_LEN)
        if self.original_bytes is None:
            if verbose:
                print("  [Hook] 错误：无法读取原始代码！")
            return False

        if verbose:
            print(f"  [Hook] 原始代码备份: {' '.join(f'{b:02X}' for b in self.original_bytes)}")

        # 2. 分配内存：代码洞(128字节) + 环形缓冲区(4112字节)
        total_alloc = 128 + RING_BUFFER_TOTAL_SIZE  # 约 4240 字节
        self.cave_addr = alloc_mem(self.handle, total_alloc)
        if self.cave_addr == 0:
            if verbose:
                print("  [Hook] 错误：无法分配内存！")
            return False

        self.ring_addr = self.cave_addr + 128  # 环形缓冲区在代码洞后面

        if verbose:
            print(f"  [Hook] 代码洞地址: 0x{self.cave_addr:08X}")
            print(f"  [Hook] 环形缓冲区地址: 0x{self.ring_addr:08X}")
            print(f"  [Hook] 环形缓冲区大小: {RING_BUFFER_TOTAL_SIZE} 字节 ({RING_BUFFER_SLOTS} 槽)")

        # 3. 初始化环形缓冲区（全部清零）
        init_data = b'\x00' * RING_BUFFER_TOTAL_SIZE
        write_mem(self.handle, self.ring_addr, init_data)

        # 4. 构建代码洞的机器码
        cave_code = self._build_cave_code()
        if verbose:
            print(f"  [Hook] 代码洞大小: {len(cave_code)} 字节")

        # 5. 写入代码洞
        if not write_mem(self.handle, self.cave_addr, cave_code):
            if verbose:
                print("  [Hook] 错误：无法写入代码洞！")
            self._cleanup()
            return False

        # 6. 修改原始代码处的内存保护
        old_protect = set_mem_protection(
            self.handle, HOOK_ADDRESS, ORIGINAL_BYTES_LEN, PAGE_EXECUTE_READWRITE
        )
        if old_protect is None:
            if verbose:
                print("  [Hook] 错误：无法修改内存保护！")
            self._cleanup()
            return False

        # 7. 在 Hook 点写入 JMP 到代码洞
        jmp_offset = self.cave_addr - (HOOK_ADDRESS + 5)
        hook_code = b'\xE9' + struct.pack('<i', jmp_offset)
        hook_code += b'\x90' * (ORIGINAL_BYTES_LEN - 5)

        if not write_mem(self.handle, HOOK_ADDRESS, hook_code):
            if verbose:
                print("  [Hook] 错误：无法写入 JMP 指令！")
            set_mem_protection(self.handle, HOOK_ADDRESS, ORIGINAL_BYTES_LEN, old_protect)
            self._cleanup()
            return False

        self.installed = True
        if verbose:
            print("  [Hook] ✅ Hook 安装成功！")
        return True

    def _build_cave_code(self):
        """
        构建代码洞的机器码（环形缓冲区版本）

        Hook 点在 fadd [ecx] 之前，此时：
        - st(0) = 经验增量（fdivp 的结果）
        - [ecx] = 旧经验值（游戏中的实际值，可能被截断过）

        功能：
        1. push eax, edx（保存寄存器）
        2. 读取 write_index，计算槽位地址
        3. 保存 [ecx]（旧经验值）到槽位 +0x08
        4. 执行 fadd [ecx]（st(0) = 真实新经验值）
        5. 保存 st(0)（新经验值）到槽位 +0x00
        6. 保存 ecx（vet_addr）到槽位 +0x04
        7. write_index = (write_index + 1) & 0xFF
        8. pop edx, eax（恢复寄存器）
        9. 执行原始 fst [ecx] 和 mov edx,[0x008871E0]
        10. JMP 回 RETURN_ADDRESS
        """
        ring_header = self.ring_addr          # write_index 的地址
        ring_slots = self.ring_addr + RING_BUFFER_HEADER_SIZE  # 第一个槽的地址
        slot_mask = RING_BUFFER_SLOTS - 1     # 0xFF（用于取模）

        code = bytearray()

        # ── push eax; push edx ──
        code += b'\x50'       # push eax
        code += b'\x52'       # push edx

        # ── 步骤1: 读取 [ecx]（旧经验值），暂存到 edx ──
        # mov eax, [ecx]
        code += b'\x8B\x01'   # mov eax, [ecx]
        # mov edx, eax  (edx = 旧经验值的位模式)
        code += b'\x89\xC2'   # mov edx, eax

        # ── 步骤2: 执行原始 fadd dword ptr [ecx] ──
        code += b'\xD8\x01'   # fadd dword ptr [ecx]

        # ── 步骤3: 读取 write_index，计算槽位地址 ──
        # mov eax, [ring_header]  (eax = write_index)
        code += b'\xA1'
        code += struct.pack('<I', ring_header)

        # 计算槽位地址: slot_addr = ring_slots + (write_index & mask) * 16
        # and eax, slot_mask
        code += b'\x25'
        code += struct.pack('<I', slot_mask)

        # shl eax, 4  (eax *= 16，因为每个槽 16 字节)
        code += b'\xC1\xE0\x04'

        # add eax, ring_slots  (eax = 槽位绝对地址)
        code += b'\x05'
        code += struct.pack('<I', ring_slots)

        # ── 步骤4: 写入槽位数据 ──
        # 保存旧经验值 (edx) 到 [eax + 0x08]
        code += b'\x89\x50\x08'  # mov [eax+8], edx

        # 保存 ecx (vet_addr) 到 [eax + 0x04]
        code += b'\x89\x48\x04'  # mov [eax+4], ecx

        # 保存 st(0) (新经验值) 到 [eax + 0x00]
        code += b'\xD9\x10'      # fst dword ptr [eax]

        # 保存被杀单位地址到 [eax + 0x0C]
        # 攻击者基址 = ecx - 0x150
        # 被杀单位 = [攻击者 + 0x1A0] = [ecx - 0x150 + 0x1A0] = [ecx + 0x50]
        # 使用 edx 作为临时寄存器（edx 此时已经保存了旧经验值，可以复用）
        code += b'\x8B\x51\x50'  # mov edx, [ecx+0x50]  ; edx = 被杀单位地址
        code += b'\x89\x50\x0C'  # mov [eax+0x0C], edx  ; 写入槽位

        # ── 步骤5: 递增 write_index ──
        # mov eax, [ring_header]
        code += b'\xA1'
        code += struct.pack('<I', ring_header)
        # inc eax
        code += b'\x40'
        # and eax, slot_mask  (环形取模)
        code += b'\x25'
        code += struct.pack('<I', slot_mask)
        # mov [ring_header], eax
        code += b'\xA3'
        code += struct.pack('<I', ring_header)

        # ── pop edx; pop eax ──
        code += b'\x5A'       # pop edx
        code += b'\x58'       # pop eax

        # ── 执行剩余原始指令 ──
        # fst dword ptr [ecx]
        code += b'\xD9\x11'
        # mov edx,[0x008871E0]
        code += b'\x8B\x15\xE0\x71\x88\x00'

        # ── JMP 回原始代码 ──
        jmp_from = self.cave_addr + len(code) + 5
        jmp_offset = RETURN_ADDRESS - jmp_from
        code += b'\xE9'
        code += struct.pack('<i', jmp_offset)

        return bytes(code)

    def read_write_index(self):
        """读取当前 write_index"""
        data = read_mem(self.handle, self.ring_addr, 4)
        if data and len(data) == 4:
            return struct.unpack('<I', data)[0]
        return 0

    def read_slot(self, index):
        """读取指定索引的槽位数据"""
        slot_addr = self.ring_addr + RING_BUFFER_HEADER_SIZE + (index % RING_BUFFER_SLOTS) * RING_BUFFER_SLOT_SIZE
        data = read_mem(self.handle, slot_addr, RING_BUFFER_SLOT_SIZE)
        if data is None or len(data) < RING_BUFFER_SLOT_SIZE:
            return None
        new_vet = struct.unpack_from('<f', data, 0)[0]
        vet_addr = struct.unpack_from('<I', data, 4)[0]
        old_vet = struct.unpack_from('<f', data, 8)[0]
        victim_addr = struct.unpack_from('<I', data, 12)[0]
        return {
            'new_vet': new_vet,
            'vet_addr': vet_addr,
            'old_vet': old_vet,
            'victim_addr': victim_addr,  # 被杀单位地址（来自 [攻击者+0x1A0]）
        }

    def read_slots_batch(self, start_index, count):
        """批量读取多个槽位（减少跨进程调用次数）"""
        if count <= 0:
            return []
        # 如果连续的槽位没有跨越环形边界，一次性读取
        start_mod = start_index % RING_BUFFER_SLOTS
        if start_mod + count <= RING_BUFFER_SLOTS:
            # 连续区域，一次读取
            addr = self.ring_addr + RING_BUFFER_HEADER_SIZE + start_mod * RING_BUFFER_SLOT_SIZE
            total_bytes = count * RING_BUFFER_SLOT_SIZE
            data = read_mem(self.handle, addr, total_bytes)
            if data is None or len(data) < total_bytes:
                return []
            results = []
            for i in range(count):
                offset = i * RING_BUFFER_SLOT_SIZE
                new_vet = struct.unpack_from('<f', data, offset)[0]
                vet_addr = struct.unpack_from('<I', data, offset + 4)[0]
                old_vet = struct.unpack_from('<f', data, offset + 8)[0]
                victim_addr = struct.unpack_from('<I', data, offset + 12)[0]
                results.append({
                    'new_vet': new_vet,
                    'vet_addr': vet_addr,
                    'old_vet': old_vet,
                    'victim_addr': victim_addr,  # 被杀单位地址（来自 [攻击者+0x1A0]）
                })
            return results
        else:
            # 跨越边界，分两次读取
            first_count = RING_BUFFER_SLOTS - start_mod
            second_count = count - first_count
            results = self.read_slots_batch(start_index, first_count)
            results += self.read_slots_batch(start_index + first_count, second_count)
            return results

    def uninstall(self, verbose=True):
        """卸载 Hook，恢复原始代码"""
        if not self.installed:
            return

        if verbose:
            print("  [Hook] 卸载 Hook，恢复原始代码...")

        if self.original_bytes:
            old_protect = set_mem_protection(
                self.handle, HOOK_ADDRESS, ORIGINAL_BYTES_LEN, PAGE_EXECUTE_READWRITE
            )
            write_mem(self.handle, HOOK_ADDRESS, self.original_bytes)
            if old_protect is not None:
                set_mem_protection(self.handle, HOOK_ADDRESS, ORIGINAL_BYTES_LEN, old_protect)

        self._cleanup()
        self.installed = False
        if verbose:
            print("  [Hook] ✅ 原始代码已恢复")

    def _cleanup(self):
        """清理分配的内存"""
        if self.cave_addr:
            free_mem(self.handle, self.cave_addr)
            self.cave_addr = 0
            self.ring_addr = 0


# ============================================================
# 单位死亡 Hook（动画伤害归属修复 + 击杀事件记录）
# ============================================================
# 问题根源：
#   动画伤害（辐射、火焰等）杀死单位时，[被杀单位+0x1A0]（最后攻击者指针）= null
#   游戏经验分配函数检查此字段，为 null 则跳过，经验不会分配给任何人
#   同时，动画伤害的经验分配路径不经过 fadd Hook（0x00C2CCC6），
#   所以 RingBufferHook 无法捕获动画击杀事件。
#
# 修复方案：
#   1. 修复 [victim+0x1A0]（攻击者归属），让游戏正确分配经验
#   2. 同时在共享内存的环形缓冲区里记录 (victim_addr, attacker_addr)
#      Python 轮询读取，直接计算击杀价值，不依赖 fadd Hook
#
# 共享内存布局（1024字节）：
#   头部（32字节）：
#     +0x000: DWORD  unit_count        辐射工兵数量（最多32个，Python写）
#     +0x004: DWORD  trigger_count     触发次数（Shellcode写，调试用）
#     +0x008: DWORD  patched_count     成功补填次数（Shellcode写，调试用）
#     +0x00C: DWORD  last_victim       最近死亡单位地址（Shellcode写，调试用）
#     +0x010: DWORD  kill_write_idx    击杀环形缓冲区写索引（Shellcode写）
#     +0x014: DWORD[3]  reserved
#   单位地址表（Python写）：
#     +0x020: DWORD[32]  unit_addrs    辐射工兵地址列表
#     +0x0A0: DWORD[32]  unit_x        X坐标列表（+0x9C）
#     +0x120: DWORD[32]  unit_y        Y坐标列表（+0xA0）
#   击杀环形缓冲区（Shellcode写，Python读）：
#     +0x1A0: 32槽 × 8字节 = 256字节
#       每槽：+0: DWORD victim_addr, +4: DWORD attacker_addr
#
# Hook 点：0x00B9DE10（mov ecx,esi + call 0x00B9DE30，7字节）
#   CE 验证：血量写0（EAX=0）后紧接着调用死亡处理函数
#   00B9DE10: 8B CE        mov ecx, esi      ← esi = 死亡单位
#   00B9DE12: E8 19000000  call 0x00B9DE30   ← 死亡处理函数
#   期望字节：8B CE E8 19 00 00 00

DEATH_HOOK_ADDRESS  = 0x00B9DE10
DEATH_HOOK_LEN      = 7
DEATH_HOOK_EXPECTED = bytes([0x8B, 0xCE, 0xE8, 0x19, 0x00, 0x00, 0x00])  # mov ecx,esi + call
DEATH_HOOK_RETURN   = DEATH_HOOK_ADDRESS + DEATH_HOOK_LEN  # 0x00B9DE17
# call 的目标地址（死亡处理函数入口）
DEATH_FUNC_ADDRESS  = 0x00B9DE30  # push esi; push ebx ...

DEATH_HOOK_MAX_UNITS = 32   # 最多支持32个辐射工兵
DEATH_HOOK_MEM_SIZE  = 0x10000 # 覆盖至击杀环并留出余量

# 击杀环形缓冲区参数
DEATH_KILL_SLOTS     = 4096 # 击杀缓冲区槽位数（必须是2的幂）
DEATH_KILL_SLOT_SIZE = 8    # 每槽8字节：victim_addr(4) + attacker_addr(4)

# 共享内存偏移
DH_OFF_UNIT_COUNT    = 0x000  # DWORD：辐射工兵数量（Python写）
DH_OFF_TRIGGER_COUNT = 0x004  # DWORD：触发次数（Shellcode写，调试用）
DH_OFF_PATCHED_COUNT = 0x008  # DWORD：成功补填次数（Shellcode写，调试用）
DH_OFF_LAST_VICTIM   = 0x00C  # DWORD：最近一次死亡单位地址（Shellcode写，调试用）
DH_OFF_KILL_WRITE_IDX= 0x010  # DWORD：击杀环形缓冲区写索引（Shellcode写）
DH_OFF_UNIT_ADDRS    = 0x020  # DWORD[32]：辐射工兵地址列表（Python写）
DH_OFF_UNIT_X        = 0x0A0  # DWORD[32]：X坐标列表（Python写）
DH_OFF_UNIT_Y        = 0x120  # DWORD[32]：Y坐标列表（Python写）
DH_OFF_KILL_BUF      = 0x1A0  # 击杀环形缓冲区（Shellcode写，Python读）

LAST_ATTACKER_OFFSET = 0x1A0  # TechnoClass+0x1A0 = 最后攻击者指针
COORD_X_OFFSET_DH    = 0x9C   # TechnoClass+0x9C = X坐标
COORD_Y_OFFSET_DH    = 0xA0   # TechnoClass+0xA0 = Y坐标


class DeathHook:
    """
    单位死亡 Hook：动画伤害归属修复

    Shellcode 在 [esi+0x1A0] == 0 时，直接遍历 Python 维护的辐射工兵地址表，
    用曼哈顿距离找最近的辐射工兵，直接写入 [esi+0x1A0]，
    全部在游戏线程内同步完成，无时序问题。

    使用方法：
      hook = DeathHook(handle)
      hook.install()
      # 游戏运行时持续调用：
      hook.update_units([(addr1, x1, y1), (addr2, x2, y2), ...])
      hook.uninstall()
    """

    def __init__(self, handle):
        self.handle = handle
        self.cave_addr = 0
        self.mem_addr = 0
        self.original_bytes = b''
        self.installed = False
        self.read_index = 0
        self.dropped_events = 0
        self._poll_lock = threading.Lock()
        self._queue_lock = threading.Lock()
        self._event_queue = deque()
        self._pump_stop = None
        self._pump_thread = None

    def install(self, verbose=True):
        if self.installed:
            return True

        if verbose:
            print(f"  [DeathHook] 安装单位死亡 Hook（同步归属修复）...")
            print(f"  [DeathHook] Hook 点: 0x{DEATH_HOOK_ADDRESS:08X}")

        # 1. 读取并验证原始字节
        self.original_bytes = read_mem(self.handle, DEATH_HOOK_ADDRESS, DEATH_HOOK_LEN)
        if self.original_bytes is None:
            if verbose:
                print("  [DeathHook] ❌ 无法读取 Hook 点内存！")
            return False

        actual_hex = ' '.join(f'{b:02X}' for b in self.original_bytes)
        expect_hex = ' '.join(f'{b:02X}' for b in DEATH_HOOK_EXPECTED)
        if verbose:
            print(f"  [DeathHook] 实际字节: {actual_hex}")
            print(f"  [DeathHook] 期望字节: {expect_hex}")

        if self.original_bytes != DEATH_HOOK_EXPECTED:
            if verbose:
                print(f"  [DeathHook] ⚠ 字节不符！请用 CE 在 0x{DEATH_HOOK_ADDRESS:08X} 处确认实际字节")
                print(f"  [DeathHook]   实际: {actual_hex}")
                print(f"  [DeathHook]   期望: {expect_hex}")
                print(f"  [DeathHook] 跳过安装，动画伤害归属修复不可用")
            return False

        # 2. 分配共享内存
        self.mem_addr = alloc_mem(self.handle, DEATH_HOOK_MEM_SIZE)
        if not self.mem_addr:
            if verbose:
                print("  [DeathHook] ❌ 无法分配共享内存！")
            return False
        write_mem(self.handle, self.mem_addr, b'\x00' * DEATH_HOOK_MEM_SIZE)

        # 3. 分配代码洞（需要更大空间，约400字节）
        self.cave_addr = alloc_mem(self.handle, 512)
        if not self.cave_addr:
            if verbose:
                print("  [DeathHook] ❌ 无法分配代码洞！")
            free_mem(self.handle, self.mem_addr)
            return False

        # 4. 构建 Shellcode
        cave_code = self._build_cave_code()
        if verbose:
            print(f"  [DeathHook] 代码洞: 0x{self.cave_addr:08X}，共享内存: 0x{self.mem_addr:08X}")
            print(f"  [DeathHook] Shellcode 大小: {len(cave_code)} 字节")

        write_mem(self.handle, self.cave_addr, cave_code)

        # 5. 写入 JMP 到代码洞（7字节：JMP rel32 + 2 NOP）
        set_mem_protection(self.handle, DEATH_HOOK_ADDRESS, DEATH_HOOK_LEN, PAGE_EXECUTE_READWRITE)
        jmp_offset = self.cave_addr - (DEATH_HOOK_ADDRESS + 5)
        hook_bytes = b'\xE9' + struct.pack('<i', jmp_offset) + b'\x90\x90'  # JMP + 2 NOP
        write_mem(self.handle, DEATH_HOOK_ADDRESS, hook_bytes)

        self.installed = True
        # Start reading after any slots left by a previous process/session.
        self.read_index = self.read_stats().get('kill_write_idx', 0)
        if verbose:
            print(f"  [DeathHook] ✅ 安装成功！Hook 点: 0x{DEATH_HOOK_ADDRESS:08X}（CE 验证的死亡处理调用点）")
            print(f"  [DeathHook] 原理：在死亡处理函数调用前，检查并修复 [victim+0x1A0] 攻击者归属")
        return True

    def poll_events(self):
        """Return new death events without exposing the ring-buffer cursor."""
        with self._queue_lock:
            queued = list(self._event_queue)
            self._event_queue.clear()
        with self._poll_lock:
            events, self.read_index = self.poll_kill_events(self.read_index)
        queued.extend(events)
        return queued

    def start_event_pump(self, interval=0.005):
        """Drain the game-side ring independently of expensive unit scans."""
        if self._pump_thread is not None and self._pump_thread.is_alive():
            return
        self._pump_stop = threading.Event()

        def _run():
            while not self._pump_stop.is_set():
                with self._poll_lock:
                    events, self.read_index = self.poll_kill_events(self.read_index)
                if events:
                    with self._queue_lock:
                        self._event_queue.extend(events)
                self._pump_stop.wait(interval)

        self._pump_thread = threading.Thread(
            target=_run, name='DeathHookEventPump', daemon=True
        )
        self._pump_thread.start()

    def stop_event_pump(self):
        if self._pump_stop is None:
            return
        self._pump_stop.set()
        if self._pump_thread is not threading.current_thread():
            self._pump_thread.join(timeout=1.0)
        self._pump_stop = None
        self._pump_thread = None

    def _build_cave_code(self):
        """
        构建代码洞 Shellcode

        Hook 点状态（0x00B9DE10 处，CE 验证）：
          esi = 被杀单位（TechnoClass*）
          [esi+0x1A0] = 最后攻击者（动画伤害时为 null）

        Shellcode 逻辑（x86 汇编伪代码）：
          pushad
          mov eax, [esi+0x1A0]       ; 读取攻击者
          test eax, eax
          jnz @done                  ; 有攻击者 → 直接跳过

          inc [mem+4]                ; trigger_count++

          mov ecx, [mem]             ; unit_count
          test ecx, ecx
          jz @done                   ; 没有辐射工兵 → 跳过

          ; 读取被杀单位坐标
          mov eax, [esi+0x9C]        ; victim_x
          mov edx, [esi+0xA0]        ; victim_y

          ; 遍历辐射工兵表，用曼哈顿距离找最近的
          ; ebx = 循环计数 i
          ; ebp = 最小距离（初始化为 0x7FFFFFFF）
          ; edi = 最佳辐射工兵地址（初始化为 0）
          xor ebx, ebx               ; i = 0
          mov ebp, 0x7FFFFFFF        ; best_dist = MAX
          xor edi, edi               ; best_addr = 0

        @loop:
          cmp ebx, ecx
          jge @found

          ; 读取 unit_x[i]
          push ecx
          mov ecx, ebx
          shl ecx, 2                 ; i * 4
          add ecx, mem + DH_OFF_UNIT_X
          mov ecx, [ecx]             ; ux = unit_x[i]

          ; dx = |ux - victim_x|
          sub ecx, eax               ; ecx = ux - vx
          jns @dx_pos
          neg ecx                    ; ecx = |ux - vx|
        @dx_pos:

          ; 读取 unit_y[i]
          push eax
          mov eax, ebx
          shl eax, 2                 ; i * 4
          add eax, mem + DH_OFF_UNIT_Y
          mov eax, [eax]             ; uy = unit_y[i]

          ; dy = |uy - victim_y|
          sub eax, edx               ; eax = uy - vy
          jns @dy_pos
          neg eax                    ; eax = |uy - vy|
        @dy_pos:

          add ecx, eax               ; dist = |dx| + |dy|
          pop eax                    ; 恢复 victim_x
          pop ecx                    ; 恢复 unit_count

          cmp ecx_dist, ebp          ; dist < best_dist?
          jge @next

          ; 更新最佳
          mov ebp, ecx_dist
          push ecx
          mov ecx, ebx
          shl ecx, 2
          add ecx, mem + DH_OFF_UNIT_ADDRS
          mov edi, [ecx]             ; best_addr = unit_addrs[i]
          pop ecx

        @next:
          inc ebx
          jmp @loop

        @found:
          test edi, edi
          jz @done
          mov [esi+0x1A0], edi       ; 写入攻击者
          inc [mem+8]                ; patched_count++

        @done:
          popad
          mov edi, [esi+0x1A0]       ; 执行原始指令
          jmp return_addr

        注意：由于寄存器有限，使用栈来临时保存值。
        pushad 后 esi 仍然有效（pushad 只是压栈备份，不改变寄存器值）。
        """
        pm = self.mem_addr

        def and_ecx_ring_mask():
            """Encode ECX &= (slot_count - 1), supporting masks above 8 bits."""
            mask = DEATH_KILL_SLOTS - 1
            if mask <= 0xFF:
                return b'\x83\xE1' + bytes([mask])
            return b'\x81\xE1' + struct.pack('<I', mask)

        code = bytearray()

        # pushad（保存所有寄存器，esi 仍然有效）
        code += b'\x60'

        # mov eax, [esi+0x1A0]  ; 读取攻击者
        code += b'\x8B\x86\xA0\x01\x00\x00'

        # test eax, eax
        code += b'\x85\xC0'

        # jnz @direct_record（普通直接击杀已有攻击者地址）
        jnz_done_pos = len(code)
        code += b'\x0F\x85\x00\x00\x00\x00'
        skip_direct_pos = len(code)
        code += b'\xE9\x00\x00\x00\x00'
        direct_record_pos = len(code)
        code += b'\x51'
        code += b'\x8B\x0D' + struct.pack('<I', pm + DH_OFF_KILL_WRITE_IDX)
        code += and_ecx_ring_mask()
        code += b'\xC1\xE1\x03'
        code += b'\x81\xC1' + struct.pack('<I', pm + DH_OFF_KILL_BUF)
        code += b'\x89\x31'
        code += b'\x89\x41\x04'
        code += b'\xFF\x05' + struct.pack('<I', pm + DH_OFF_KILL_WRITE_IDX)
        code += b'\x59'
        direct_jmp_pos = len(code)
        code += b'\xE9\x00\x00\x00\x00'

        animation_pos = len(code)
        # inc dword [pm + DH_OFF_TRIGGER_COUNT]
        code += b'\xFF\x05' + struct.pack('<I', pm + DH_OFF_TRIGGER_COUNT)

        # mov [pm + DH_OFF_LAST_VICTIM], esi  ; 记录被杀单位地址（调试用）
        code += b'\x89\x35' + struct.pack('<I', pm + DH_OFF_LAST_VICTIM)

        # mov ecx, [pm + DH_OFF_UNIT_COUNT]  ; unit_count
        code += b'\x8B\x0D' + struct.pack('<I', pm + DH_OFF_UNIT_COUNT)

        # test ecx, ecx
        code += b'\x85\xC9'

        # jz @done（先占位）
        jz_done_pos = len(code)
        code += b'\x0F\x84\x00\x00\x00\x00'  # jz rel32

        # 读取被杀单位坐标到栈上（避免占用太多寄存器）
        # push [esi+0xA0]  ; victim_y → 压栈
        code += b'\xFF\xB6\xA0\x00\x00\x00'
        # push [esi+0x9C]  ; victim_x → 压栈
        code += b'\xFF\xB6\x9C\x00\x00\x00'
        # 此时栈：[esp+0]=victim_x, [esp+4]=victim_y, [esp+8..]=pushad备份

        # 初始化循环变量
        # xor ebx, ebx  ; i = 0
        code += b'\x33\xDB'
        # mov ebp, 0x7FFFFFFF  ; best_dist = MAX
        code += b'\xBD\xFF\xFF\xFF\x7F'
        # xor edi, edi  ; best_addr = 0
        code += b'\x33\xFF'

        # ── @loop 开始 ──
        loop_start = len(code)

        # cmp ebx, ecx  ; i < unit_count?
        code += b'\x3B\xD9'

        # jge @found（先占位）
        jge_found_pos = len(code)
        code += b'\x0F\x8D\x00\x00\x00\x00'  # jge rel32

        # ── 计算 unit_x[i] ──
        # push ecx  ; 保存 unit_count
        code += b'\x51'
        # mov ecx, ebx  ; ecx = i
        code += b'\x8B\xCB'
        # shl ecx, 2  ; ecx = i * 4
        code += b'\xC1\xE1\x02'
        # add ecx, pm + DH_OFF_UNIT_X
        code += b'\x81\xC1' + struct.pack('<I', pm + DH_OFF_UNIT_X)
        # mov ecx, [ecx]  ; ecx = unit_x[i]
        code += b'\x8B\x09'
        # sub ecx, [esp+4]  ; ecx = ux - victim_x（此时栈：[esp]=unit_count备份, [esp+4]=victim_x, [esp+8]=victim_y）
        # 注意：push ecx 后，esp 减了4，所以 victim_x 在 [esp+4]
        code += b'\x2B\x4C\x24\x04'
        # jns @dx_pos
        code += b'\x79\x02'
        # neg ecx  ; ecx = |dx|
        code += b'\xF7\xD9'
        # @dx_pos:

        # ── 计算 unit_y[i] ──
        # push ecx  ; 保存 |dx|（此时栈：[esp]=|dx|, [esp+4]=unit_count备份, [esp+8]=victim_x, [esp+12]=victim_y）
        code += b'\x51'
        # mov ecx, ebx  ; ecx = i
        code += b'\x8B\xCB'
        # shl ecx, 2
        code += b'\xC1\xE1\x02'
        # add ecx, pm + DH_OFF_UNIT_Y
        code += b'\x81\xC1' + struct.pack('<I', pm + DH_OFF_UNIT_Y)
        # mov ecx, [ecx]  ; ecx = unit_y[i]
        code += b'\x8B\x09'
        # sub ecx, [esp+12]  ; ecx = uy - victim_y（victim_y 在 [esp+12]）
        code += b'\x2B\x4C\x24\x0C'
        # jns @dy_pos
        code += b'\x79\x02'
        # neg ecx  ; ecx = |dy|
        code += b'\xF7\xD9'
        # @dy_pos:

        # pop eax  ; eax = |dx|
        code += b'\x58'
        # add eax, ecx  ; eax = |dx| + |dy| = dist
        code += b'\x03\xC1'
        # pop ecx  ; 恢复 unit_count
        code += b'\x59'

        # cmp eax, ebp  ; dist < best_dist?
        code += b'\x3B\xC5'
        # jge @next（先占位）
        jge_next_pos = len(code)
        code += b'\x7D\x00'  # jge rel8（占位）

        # ── 更新最佳 ──
        # mov ebp, eax  ; best_dist = dist
        code += b'\x8B\xE8'
        # push ecx  ; 保存 unit_count
        code += b'\x51'
        # mov ecx, ebx  ; ecx = i
        code += b'\x8B\xCB'
        # shl ecx, 2
        code += b'\xC1\xE1\x02'
        # add ecx, pm + DH_OFF_UNIT_ADDRS
        code += b'\x81\xC1' + struct.pack('<I', pm + DH_OFF_UNIT_ADDRS)
        # mov edi, [ecx]  ; best_addr = unit_addrs[i]
        code += b'\x8B\x39'
        # pop ecx  ; 恢复 unit_count
        code += b'\x59'

        # @next:
        next_pos = len(code)
        # 回填 jge @next 偏移
        code[jge_next_pos + 1] = next_pos - (jge_next_pos + 2)

        # inc ebx  ; i++
        code += b'\x43'
        # jmp @loop
        # JMP 指令在 code[len(code)] 处，长度5字节
        # 目标 = cave_addr + loop_start
        # JMP结束后 = cave_addr + len(code) + 5
        # offset = (cave_addr + loop_start) - (cave_addr + len(code) + 5) = loop_start - len(code) - 5
        loop_jmp_offset = loop_start - (len(code) + 5)
        code += b'\xE9' + struct.pack('<i', loop_jmp_offset)

        # ── @found ──
        found_pos = len(code)
        # 回填 jge @found 偏移
        struct.pack_into('<i', code, jge_found_pos + 2, found_pos - (jge_found_pos + 6))

        # pop eax  ; 弹出 victim_x（清栈）
        code += b'\x58'
        # pop eax  ; 弹出 victim_y（清栈）
        code += b'\x58'

        # test edi, edi  ; best_addr == 0?
        code += b'\x85\xFF'
        # jz @done_after_clean（先占位）
        jz_done2_pos = len(code)
        code += b'\x0F\x84\x00\x00\x00\x00'  # jz rel32

        # mov [esi+0x1A0], edi  ; 写入攻击者！
        code += b'\x89\xBE\xA0\x01\x00\x00'

        # inc dword [pm + DH_OFF_PATCHED_COUNT]
        code += b'\xFF\x05' + struct.pack('<I', pm + DH_OFF_PATCHED_COUNT)

        # ── 写入击杀环形缓冲区 (victim_addr=esi, attacker_addr=edi) ──
        # push ecx  ; 保存 ecx（unit_count 已经用完，但 ecx 可能被其他地方用到）
        code += b'\x51'
        # mov ecx, [pm + DH_OFF_KILL_WRITE_IDX]  ; ecx = write_idx
        code += b'\x8B\x0D' + struct.pack('<I', pm + DH_OFF_KILL_WRITE_IDX)
        # and ecx, DEATH_KILL_SLOTS-1  ; ring index mask
        code += and_ecx_ring_mask()
        # shl ecx, 3  ; ecx = slot_index * 8（每槽8字节）
        code += b'\xC1\xE1\x03'
        # add ecx, pm + DH_OFF_KILL_BUF  ; ecx = 槽位地址
        code += b'\x81\xC1' + struct.pack('<I', pm + DH_OFF_KILL_BUF)
        # mov [ecx], esi  ; 写入 victim_addr
        code += b'\x89\x31'
        # mov [ecx+4], edi  ; 写入 attacker_addr
        code += b'\x89\x79\x04'
        # inc dword [pm + DH_OFF_KILL_WRITE_IDX]  ; write_idx++
        code += b'\xFF\x05' + struct.pack('<I', pm + DH_OFF_KILL_WRITE_IDX)
        # pop ecx
        code += b'\x59'

        # ── @done_after_clean ──
        done_after_clean_pos = len(code)
        # 回填 jz @done_after_clean
        struct.pack_into('<i', code, jz_done2_pos + 2, done_after_clean_pos - (jz_done2_pos + 6))

        # ── @done（有攻击者时直接跳到这里）──
        done_pos = len(code)
        # 回填 jnz @direct_record，并让无攻击者分支跳过直接记录块
        struct.pack_into('<i', code, jnz_done_pos + 2, direct_record_pos - (jnz_done_pos + 6))
        struct.pack_into('<i', code, skip_direct_pos + 1, animation_pos - (skip_direct_pos + 5))
        struct.pack_into('<i', code, direct_jmp_pos + 1, done_pos - (direct_jmp_pos + 5))
        # 回填 jz @done（unit_count == 0）
        struct.pack_into('<i', code, jz_done_pos + 2, done_pos - (jz_done_pos + 6))

        # popad（恢复所有寄存器，esi 恢复为被杀单位地址）
        code += b'\x61'

        # ── 执行原始指令（被覆盖的7字节）──
        # 原始指令1：mov ecx, esi（2字节）
        code += b'\x8B\xCE'
        # 原始指令2：call DEATH_FUNC_ADDRESS（重建绝对 call，5字节）
        # call rel32 = 目标地址 - (当前指令地址 + 5)
        call_instr_addr = self.cave_addr + len(code)
        call_offset = DEATH_FUNC_ADDRESS - (call_instr_addr + 5)
        code += b'\xE8' + struct.pack('<i', call_offset)

        # jmp return_addr（返回 0x00B9DE17，即原始 call 之后）
        jmp_from = self.cave_addr + len(code) + 5
        jmp_offset = DEATH_HOOK_RETURN - jmp_from
        code += b'\xE9' + struct.pack('<i', jmp_offset)

        return bytes(code)

    def update_units(self, units):
        """
        更新共享内存中的辐射工兵地址表（Python 持续调用）

        参数:
            units: list of (addr, x, y)，辐射工兵的地址和坐标
                   addr: int，单位地址
                   x: int，X坐标（从 unit_addr+0x9C 读取）
                   y: int，Y坐标（从 unit_addr+0xA0 读取）
        """
        if not self.installed or not self.mem_addr:
            return

        count = min(len(units), DEATH_HOOK_MAX_UNITS)

        # Only rewrite the header and unit table.  The kill ring is produced
        # by the game thread; copying the whole (potentially large) ring on
        # every unit refresh adds latency and can race with new records.
        unit_table_size = DH_OFF_KILL_BUF
        data = bytearray(unit_table_size)

        # 先读取当前内存（保留 trigger_count 和 patched_count）
        current = read_mem(self.handle, self.mem_addr, unit_table_size)
        if current and len(current) == unit_table_size:
            data[:] = current

        # 写入 unit_count
        struct.pack_into('<I', data, DH_OFF_UNIT_COUNT, count)

        # 写入地址和坐标
        for i, (addr, x, y) in enumerate(units[:count]):
            struct.pack_into('<I', data, DH_OFF_UNIT_ADDRS + i * 4, addr)
            struct.pack_into('<i', data, DH_OFF_UNIT_X    + i * 4, x)
            struct.pack_into('<i', data, DH_OFF_UNIT_Y    + i * 4, y)

        write_mem(self.handle, self.mem_addr, bytes(data))

    def read_stats(self):
        """
        读取 Shellcode 写入的统计信息（调试用）

        返回:
            dict: {'trigger_count': int, 'patched_count': int, 'last_victim_addr': int, 'kill_write_idx': int}
        """
        if not self.mem_addr:
            return {'trigger_count': 0, 'patched_count': 0, 'last_victim_addr': 0, 'kill_write_idx': 0}
        data = read_mem(self.handle, self.mem_addr, 0x20)
        if not data or len(data) < 0x20:
            return {'trigger_count': 0, 'patched_count': 0, 'last_victim_addr': 0, 'kill_write_idx': 0}
        return {
            'trigger_count':   struct.unpack_from('<I', data, DH_OFF_TRIGGER_COUNT)[0],
            'patched_count':   struct.unpack_from('<I', data, DH_OFF_PATCHED_COUNT)[0],
            'last_victim_addr': struct.unpack_from('<I', data, DH_OFF_LAST_VICTIM)[0],
            'kill_write_idx':  struct.unpack_from('<I', data, DH_OFF_KILL_WRITE_IDX)[0],
        }

    def poll_kill_events(self, read_idx):
        """
        轮询击杀环形缓冲区，返回新的击杀事件列表

        参数:
            read_idx: Python 端的读取索引（上次读到的位置）

        返回:
            (events, new_read_idx)
            events: list of {'victim_addr': int, 'attacker_addr': int}
            new_read_idx: 更新后的读取索引
        """
        if not self.mem_addr:
            return [], read_idx

        # 读取当前写索引
        wi_data = read_mem(self.handle, self.mem_addr + DH_OFF_KILL_WRITE_IDX, 4)
        if not wi_data or len(wi_data) < 4:
            return [], read_idx
        write_idx = struct.unpack('<I', wi_data)[0]

        if write_idx == read_idx:
            return [], read_idx

        # 计算新事件数量（考虑环形溢出）
        if write_idx >= read_idx:
            count = write_idx - read_idx
        else:
            count = (0xFFFFFFFF - read_idx) + write_idx + 1  # 32位溢出

        # 防止读取超过缓冲区大小
        if count > DEATH_KILL_SLOTS:
            self.dropped_events += count - DEATH_KILL_SLOTS
            count = DEATH_KILL_SLOTS

        # 批量读取缓冲区
        buf_data = read_mem(self.handle, self.mem_addr + DH_OFF_KILL_BUF,
                            DEATH_KILL_SLOTS * DEATH_KILL_SLOT_SIZE)
        if not buf_data:
            return [], read_idx

        events = []
        for i in range(count):
            slot_idx = (read_idx + i) % DEATH_KILL_SLOTS
            offset = slot_idx * DEATH_KILL_SLOT_SIZE
            if offset + 8 > len(buf_data):
                break
            victim_addr   = struct.unpack_from('<I', buf_data, offset)[0]
            attacker_addr = struct.unpack_from('<I', buf_data, offset + 4)[0]
            if victim_addr > 0x10000 and attacker_addr > 0x10000:
                events.append({
                    'victim_addr':   victim_addr,
                    'attacker_addr': attacker_addr,
                })

        new_read_idx = write_idx
        return events, new_read_idx

    def uninstall(self, verbose=True):
        if not self.installed:
            return
        self.stop_event_pump()
        set_mem_protection(self.handle, DEATH_HOOK_ADDRESS, DEATH_HOOK_LEN, PAGE_EXECUTE_READWRITE)
        write_mem(self.handle, DEATH_HOOK_ADDRESS, self.original_bytes)
        if self.cave_addr:
            free_mem(self.handle, self.cave_addr)
            self.cave_addr = 0
        if self.mem_addr:
            free_mem(self.handle, self.mem_addr)
            self.mem_addr = 0
        self.installed = False
        if verbose:
            print("  [DeathHook] 已卸载，原始代码已恢复")


class KillValueMonitor:
    """
    击杀价值监控器（供外部模块调用）

    使用方法：
        monitor = KillValueMonitor(handle)
        monitor.install()

        # 注册要监控的单位（可以随时增删）
        monitor.register_unit(unit_address, unit_cost, unit_name)

        # 轮询获取新事件
        events = monitor.poll_events()
        for event in events:
            print(f"单位 {event['unit_name']} 击杀，价值 {event['kill_value']}")

        # 获取所有单位的统计
        stats = monitor.get_all_stats()

        monitor.uninstall()
    """

    def __init__(self, handle):
        self.handle = handle
        self.hook = RingBufferHook(handle)
        self.read_index = 0           # Python 端的读取索引
        self.units = {}               # vet_addr -> 单位信息字典
        self.installed = False
        self.dropped_events = 0

    def install(self, verbose=True):
        """安装 Hook 并检查/恢复残留 Hook"""
        # 先检查 Hook 点状态
        hook_bytes = read_mem(self.handle, HOOK_ADDRESS, ORIGINAL_BYTES_LEN)
        if hook_bytes is None:
            if verbose:
                print("  [Monitor] 错误：无法读取 Hook 点代码！")
            return False

        if hook_bytes != EXPECTED_ORIGINAL_BYTES:
            # 检测残留 Hook
            if hook_bytes[0:1] == b'\xE9' and hook_bytes[5:] == b'\x90' * (ORIGINAL_BYTES_LEN - 5):
                if verbose:
                    print("  [Monitor] 检测到残留 Hook，正在自动恢复...")
                old_protect = set_mem_protection(
                    self.handle, HOOK_ADDRESS, ORIGINAL_BYTES_LEN, PAGE_EXECUTE_READWRITE
                )
                if old_protect is not None:
                    write_mem(self.handle, HOOK_ADDRESS, EXPECTED_ORIGINAL_BYTES)
                    set_mem_protection(self.handle, HOOK_ADDRESS, ORIGINAL_BYTES_LEN, old_protect)
                    # 释放旧代码洞
                    old_jmp_offset = struct.unpack('<i', hook_bytes[1:5])[0]
                    old_cave_addr = HOOK_ADDRESS + 5 + old_jmp_offset
                    free_mem(self.handle, old_cave_addr)
                    if verbose:
                        print("  [Monitor] ✅ 残留 Hook 已清理")
                else:
                    if verbose:
                        print("  [Monitor] 错误：无法恢复原始代码！")
                    return False
            else:
                if verbose:
                    print(f"  [Monitor] ⚠ Hook 点代码异常: {' '.join(f'{b:02X}' for b in hook_bytes)}")
                return False

        # 安装新 Hook
        if not self.hook.install(verbose=verbose):
            return False

        self.read_index = self.hook.read_write_index()
        self.installed = True
        return True

    def register_unit(self, unit_address, unit_cost, unit_name="", unit_type=""):
        """
        注册一个要监控的单位

        参数:
            unit_address: 单位基址
            unit_cost: 单位造价
            unit_name: 单位名称（如 "GI", "MTNK"）
            unit_type: 单位类型（"infantry" 或 "vehicle"）
        """
        vet_addr = unit_address + VETERANCY_OFFSET
        self.units[vet_addr] = {
            'unit_address': unit_address,
            'vet_addr': vet_addr,
            'unit_cost': unit_cost,
            'unit_name': unit_name,
            'unit_type': unit_type,
            'kill_count': 0,
            'total_kill_value': 0.0,
            'real_total_vet': 0.0,  # 真实累计经验值
            'last_vet': 0.0,        # Hook 最后一次捕获的经验值（用于动画伤害补充轮询的基准）
            'kill_log': [],
        }

    def unregister_unit(self, unit_address):
        """取消注册一个单位"""
        vet_addr = unit_address + VETERANCY_OFFSET
        if vet_addr in self.units:
            del self.units[vet_addr]

    def clear_units(self):
        """清除所有注册的单位"""
        self.units.clear()

    def get_registered_addresses(self):
        """获取所有已注册单位的基址集合"""
        return set(unit['unit_address'] for unit in self.units.values())

    def poll_events(self):
        """
        轮询环形缓冲区，返回所有新的击杀事件列表

        返回: list of dict, 每个 dict 包含:
            - vet_addr: 经验值地址
            - unit_address: 单位基址
            - unit_name: 单位名称
            - unit_cost: 单位造价
            - delta: 经验增量
            - kill_value: 击杀价值
            - new_vet: 新经验值（Hook 捕获）
            - old_vet: 旧经验值（Hook 捕获）
            - total_kill_value: 该单位累计击杀价值
            - kill_count: 该单位累计击杀次数
        """
        import math
        if not self.installed:
            return []

        write_index = self.hook.read_write_index()

        # 计算有多少个新事件
        if write_index == self.read_index:
            return []

        # 计算需要读取的事件数（考虑环形溢出）
        if write_index >= self.read_index:
            count = write_index - self.read_index
        else:
            count = RING_BUFFER_SLOTS - self.read_index + write_index

        # 防止读取超过缓冲区大小（说明丢失了事件）
        if count > RING_BUFFER_SLOTS:
            self.dropped_events += count - RING_BUFFER_SLOTS
            count = RING_BUFFER_SLOTS

        # 批量读取所有新槽位
        slots = self.hook.read_slots_batch(self.read_index, count)

        events = []
        for slot in slots:
            if slot is None:
                continue

            vet_addr = slot['vet_addr']
            new_vet = slot['new_vet']
            old_vet = slot['old_vet']

            # 检查是否是 NaN 或无效值
            if math.isnan(new_vet) or math.isnan(old_vet) or math.isinf(new_vet) or math.isinf(old_vet):
                continue

            delta = new_vet - old_vet

            # 过滤无效增量
            if delta < 0.0001:
                continue

            # 查找是否是已注册的单位
            if vet_addr in self.units:
                unit = self.units[vet_addr]
                kill_value = delta * unit['unit_cost'] * VETERAN_RATIO
                unit['kill_count'] += 1
                unit['total_kill_value'] += kill_value
                unit['real_total_vet'] += delta
                unit['last_vet'] = new_vet  # 同步更新 Hook 捕获的最新经验值

                event = {
                    'vet_addr': vet_addr,
                    'unit_address': unit['unit_address'],
                    'unit_name': unit['unit_name'],
                    'unit_type': unit['unit_type'],
                    'unit_cost': unit['unit_cost'],
                    'delta': delta,
                    'kill_value': kill_value,
                    'new_vet': new_vet,
                    'old_vet': old_vet,
                    'total_kill_value': unit['total_kill_value'],
                    'kill_count': unit['kill_count'],
                    'real_total_vet': unit['real_total_vet'],
                    'victim_addr': slot.get('victim_addr', 0),  # 被杀单位地址（来自 [攻击者+0x1A0]）
                }
                unit['kill_log'].append(event)
                events.append(event)
            # 如果不是已注册的单位，忽略（不浪费资源处理）

        self.read_index = write_index
        return events

    def add_anim_kill_value(self, unit_address, delta_vet, kill_value):
        """补充动画伤害导致的经验增量（Hook 盲区补充）
        
        参数:
            unit_address: 单位基址
            delta_vet: 经验增量
            kill_value: 对应的击杀价值
        """
        vet_addr = unit_address + VETERANCY_OFFSET
        if vet_addr in self.units:
            unit = self.units[vet_addr]
            unit['kill_count'] += 1
            unit['total_kill_value'] += kill_value
            unit['real_total_vet'] += delta_vet
            # 不更新 last_vet，因为动画伤害的经验值已经在游戏内存中体现
            # last_vet 只由 Hook 事件更新，避免循环

    def get_unit_stats(self, unit_address):
        """获取指定单位的统计信息"""
        vet_addr = unit_address + VETERANCY_OFFSET
        return self.units.get(vet_addr, None)

    def get_all_stats(self):
        """获取所有已注册单位的统计信息"""
        return dict(self.units)

    def get_summary(self):
        """获取汇总统计"""
        total_kills = 0
        total_value = 0.0
        for unit in self.units.values():
            total_kills += unit['kill_count']
            total_value += unit['total_kill_value']
        return {
            'total_units': len(self.units),
            'total_kills': total_kills,
            'total_kill_value': total_value,
        }

    def uninstall(self, verbose=True):
        """卸载 Hook"""
        self.hook.uninstall(verbose=verbose)
        self.installed = False


# ============================================================
# 独立运行模式（向后兼容，监控单个单位）
# ============================================================

def main():
    print("=" * 70)
    print("  RA2/YR 单位击杀价值统计工具（环形缓冲区 Hook 版）")
    print("=" * 70)
    print()
    print(f"  监控单位地址: 0x{UNIT_ADDRESS:08X}")
    print(f"  单位造价: {UNIT_COST}")
    print(f"  Hook 地址: 0x{HOOK_ADDRESS:08X}")
    print(f"  轮询间隔: {POLL_INTERVAL}s")
    print(f"  环形缓冲区: {RING_BUFFER_SLOTS} 槽")
    print()
    print("  ★ 本工具不会修改单位的经验值，单位可以正常升级 ★")
    print("  ★ 精英后也能继续统计击杀价值 ★")
    print()

    # ── 1. 连接游戏进程 ──
    print(f"[1] 查找进程 {PROCESS_NAME}...")
    pid = get_process_id(PROCESS_NAME)
    if pid is None:
        print(f"    错误：找不到进程 {PROCESS_NAME}，请确保游戏正在运行！")
        input("按回车退出...")
        return
    print(f"    找到进程 PID: {pid}")

    handle = kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
    if handle == 0:
        print("    错误：无法打开进程，请以管理员身份运行此脚本！")
        input("按回车退出...")
        return
    print(f"    进程句柄: {handle}")

    monitor = KillValueMonitor(handle)

    try:
        # ── 2. 验证单位地址 ──
        print(f"\n[2] 验证单位地址...")
        hp = read_dword(handle, UNIT_ADDRESS + HEALTH_OFFSET)
        vet = read_float(handle, UNIT_ADDRESS + VETERANCY_OFFSET)

        if hp is None:
            print(f"    错误：无法读取血量，地址可能无效！")
            input("按回车退出...")
            return

        print(f"    血量(+0x{HEALTH_OFFSET:02X}): {hp}")
        print(f"    经验值(+0x{VETERANCY_OFFSET:03X}): {vet:.6f}" if vet is not None else "    经验值: 读取失败")
        print(f"    当前等级: {get_rank_name(vet or 0)}")

        # ── 3. 安装 Hook ──
        print(f"\n[3] 安装 Hook...")
        if not monitor.install():
            print("    Hook 安装失败！")
            input("按回车退出...")
            return

        # 注册要监控的单位
        monitor.register_unit(UNIT_ADDRESS, UNIT_COST, "目标单位")

        # ── 4. 开始监控 ──
        print(f"\n{'='*70}")
        print("  Hook 已安装，开始持续监控击杀...")
        print(f"{'='*70}")
        print()
        print("  提示：")
        print("  - 用该单位击杀敌方单位，脚本会自动检测并计算击杀价值")
        print("  - 精英后也能继续统计（不修改经验值）")
        print("  - 按 Ctrl+C 停止监控（会自动恢复原始代码）")
        print()

        start_time = time.time()
        last_status_time = start_time
        prev_vet = vet if vet is not None else 0.0

        print(f"  {'时间':<10} {'事件':<14} {'增量':<12} {'击杀价值':<12} {'累计价值':<12} {'真实经验':<12} {'游戏经验':<12} {'等级'}")
        print(f"  {'-'*100}")

        try:
            while True:
                time.sleep(POLL_INTERVAL)

                # 检查单位是否还活着
                hp = read_dword(handle, UNIT_ADDRESS + HEALTH_OFFSET)
                if hp is None or hp == 0:
                    elapsed = time.time() - start_time
                    print(f"\n  ⚠ 单位已被摧毁或地址失效！(运行 {elapsed:.0f}s)")
                    break

                # 轮询新事件
                events = monitor.poll_events()
                for event in events:
                    elapsed = time.time() - start_time
                    time_str = f"{elapsed:.1f}s"

                    game_vet = read_float(handle, event['vet_addr'])
                    game_vet_str = f"{game_vet:.6f}" if game_vet is not None else "?"
                    rank = get_rank_name(game_vet or event['new_vet'])

                    is_capped = (game_vet is not None and game_vet >= 2.0 and event['new_vet'] > 2.0)
                    cap_marker = " ⚠截断" if is_capped else ""

                    kill_label = f"击杀 #{event['kill_count']}"
                    print(f"  {time_str:<10} {kill_label:<14} +{event['delta']:<11.6f} {event['kill_value']:<12.0f} {event['total_kill_value']:<12.0f} {event['real_total_vet']:<12.6f} {game_vet_str:<12} {rank}{cap_marker}")

                    # 升级提示
                    if prev_vet < 1.0 and event['new_vet'] >= 1.0:
                        print(f"  {'':>10} {'⚡ 升级！':<14} {'':>12} {'':>12} {'':>12} {'':>12} {'':>12} → 老兵！")
                    if prev_vet < 2.0 and event['new_vet'] >= 2.0:
                        print(f"  {'':>10} {'⚡ 升级！':<14} {'':>12} {'':>12} {'':>12} {'':>12} {'':>12} → 精英！")

                    if is_capped:
                        print(f"  {'':>10} {'':>14} {'':>12} {'':>12} {'':>12} {'':>12} {'':>12} (真实经验{event['real_total_vet']:.2f}，游戏截断为{game_vet:.2f})")

                    prev_vet = event['new_vet']

                # 每 30 秒输出一次状态
                now = time.time()
                if now - last_status_time >= 30:
                    last_status_time = now
                    elapsed = now - start_time
                    game_vet = read_float(handle, UNIT_ADDRESS + VETERANCY_OFFSET)
                    game_vet_str = f"{game_vet:.6f}" if game_vet is not None else "?"
                    summary = monitor.get_summary()
                    print(f"  {elapsed:.0f}s{'':>5} {'... 监控中':<14} {'':>12} {'':>12} {summary['total_kill_value']:<12.0f} {'':>12} {game_vet_str:<12} {get_rank_name(game_vet or 0)}")

        except KeyboardInterrupt:
            pass

        # ── 5. 最终统计 ──
        elapsed = time.time() - start_time
        summary = monitor.get_summary()
        unit_stats = monitor.get_unit_stats(UNIT_ADDRESS)

        print(f"\n\n{'='*70}")
        print(f"  ★★★ 最终统计 ★★★")
        print(f"{'='*70}")
        print()
        print(f"  监控时长: {elapsed:.1f} 秒 ({elapsed/60:.1f} 分钟)")
        print(f"  监控单位: 0x{UNIT_ADDRESS:08X} (造价 {UNIT_COST})")
        print()

        if unit_stats:
            print(f"  ┌──────────────────────────────────────────┐")
            print(f"  │  击杀次数:       {unit_stats['kill_count']:>6} 次                  │")
            print(f"  │  累计击杀价值:   {unit_stats['total_kill_value']:>10.0f}                  │")
            if unit_stats['kill_count'] > 0:
                avg_value = unit_stats['total_kill_value'] / unit_stats['kill_count']
                print(f"  │  平均击杀价值:   {avg_value:>10.0f}                  │")
                kills_per_min = unit_stats['kill_count'] / (elapsed / 60) if elapsed > 0 else 0
                print(f"  │  击杀效率:       {kills_per_min:>6.1f} 次/分钟           │")
            print(f"  │  真实累计经验:   {unit_stats['real_total_vet']:>10.6f}                  │")
            game_vet = read_float(handle, UNIT_ADDRESS + VETERANCY_OFFSET)
            if game_vet is not None:
                print(f"  │  游戏显示经验:   {game_vet:>10.6f}                  │")
            print(f"  │  最终等级:       {get_rank_name(game_vet or prev_vet):<20}       │")
            print(f"  └──────────────────────────────────────────┘")

        print()

    finally:
        monitor.uninstall()
        kernel32.CloseHandle(handle)

    input("按回车退出...")


if __name__ == '__main__':
    main()
