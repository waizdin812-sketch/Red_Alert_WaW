import pymem
import string

PROCESS_NAME = "gamemd.exe"
HOUSE_PTR_OFFSET = 0x683D4C

SCAN_RANGE = 0x400


# ===== 判断ASCII字符串 =====
def is_printable(s):
    return all(c in string.printable for c in s)


# ===== 安全读字符串 =====
def try_read_string(pm, addr, max_len=32):
    try:
        s = pm.read_string(addr, max_len)
        if s and len(s) >= 3 and is_printable(s):
            return s
    except:
        pass
    return None


# ===== 尝试 UTF-16 =====
def try_read_utf16(pm, addr, max_len=32):
    try:
        raw = pm.read_bytes(addr, max_len)
        s = raw.decode("utf-16", errors="ignore").split("\x00")[0]
        if s and len(s) >= 3:
            return s
    except:
        pass
    return None


# ===== 获取 House 指针 =====
def get_house(pm):
    base = pm.base_address
    ptr = pm.read_int(base + HOUSE_PTR_OFFSET)
    print("House ptr:", hex(ptr))
    return ptr


def is_valid_ptr(val):
    # 典型32位游戏地址范围（红警2就是）
    return 0x10000 < val < 0x7FFFFFFF

def resolve_pointer_chain(pm, addr, max_depth=10):
    results = []
    current = addr

    for depth in range(max_depth):
        try:
            val = pm.read_int(current)

            if not is_valid_ptr(val):
                break

            results.append((depth, val))
            current = val

        except:
            break

    return results

# ===== 扫描（增强版）=====
def scan_candidates(pm, house_addr):
    result = {}

    for offset in range(0, SCAN_RANGE, 4):
        addr = house_addr + offset
        entry = {}

        # ---- 1. int ----
        try:
            val = pm.read_int(addr)
            entry["int"] = val
        except:
            continue

        # ---- 2. 直接字符串 ----
        s = try_read_string(pm, addr)
        if s:
            entry["str"] = s

        s16 = try_read_utf16(pm, addr)
        if s16:
            entry["utf16"] = s16

        # ---- 3. 指针解析（重点🔥）----
        if is_valid_ptr(entry["int"]):
            ptr = entry["int"]

            entry["ptr"] = hex(ptr)

            # 3.1 指针直接字符串
            s_ptr = try_read_string(pm, ptr)
            if s_ptr:
                entry["ptr_str"] = s_ptr

            s16_ptr = try_read_utf16(pm, ptr)
            if s16_ptr:
                entry["ptr_utf16"] = s16_ptr

            # 3.2 多级指针链
            chain = resolve_pointer_chain(pm, addr, max_depth=10)

            if chain:
                entry["chain"] = " -> ".join([hex(x[1]) for x in chain])

                # 尝试最终指向字符串
                final_ptr = chain[-1][1]

                final_str = try_read_string(pm, final_ptr)
                if final_str:
                    entry["chain_str"] = final_str

                final_str16 = try_read_utf16(pm, final_ptr)
                if final_str16:
                    entry["chain_utf16"] = final_str16

        result[offset] = entry

    return result


# ===== 打印 =====
def print_scan(data, title="扫描结果"):
    print(f"\n==== {title} ====")

    for offset, info in sorted(data.items()):
        line = f"offset: {hex(offset)}"

        if "int" in info:
            line += f" | int: {info['int']}"

        if "str" in info:
            line += f" | str: {info['str']}"

        if "utf16" in info:
            line += f" | utf16: {info['utf16']}"

        if "ptr" in info:
            line += f" | ptr: {info['ptr']}"

        if "ptr_str" in info:
            line += f" | ptr->str: {info['ptr_str']}"

        if "chain" in info:
            line += f" | chain: {info['chain']}"

        if "chain_str" in info:
            line += f" | chain->str: {info['chain_str']}"

        print(line)


# ===== 对比 =====
def compare_scan(data1, data2):
    print("\n==== 变化字段（重点看这里） ====")

    for offset in data1:
        if offset in data2:
            if data1[offset].get("int") != data2[offset].get("int"):
                print(
                    f"offset: {hex(offset)} | "
                    f"{data1[offset].get('int')} -> {data2[offset].get('int')}"
                )


# ===== 主流程 =====
def main():
    pm = pymem.Pymem(PROCESS_NAME)

    input(">>> 选国家A，然后回车...")
    house = get_house(pm)
    print(hex(house))
    # 开局部队数
    start_budui_number = pm.read_int(house + 0x17C)

    scan1 = scan_candidates(pm, house)
    print_scan(scan1, "第一次扫描")

    input("\n>>> 选国家B，然后回车...")
    house = get_house(pm)

    scan2 = scan_candidates(pm, house)
    print_scan(scan2, "第二次扫描")

    compare_scan(scan1, scan2)


if __name__ == "__main__":
    main()