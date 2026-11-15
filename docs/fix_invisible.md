# fix_invisible 反隐残留修复

在 src/user_config.json 的 patch_list 中追加 fix_invisible：

    "patch_list": ["jump", "fix_rng", "ini_auto_loading", "fix_invisible"]

默认启用列表未变。单人与联机两方沿用既有 PatchExe 启动前注入入口。
这是持久写入 EXE 的补丁：移除配置项不会撤销已写入机器码；撤销需恢复干净的兼容 EXE。联机各方应使用相同补丁集合。

## 旧文件检查

用户提供的 waw_setup_test20260523/gamemd_反隐身.exe 的 SHA-256 是
34d9c064104940672d5a9d15005a41c6f07d93ce46afdf811815340f388720fa。
REA open_binary 确认 x86 PE；SHA 与 log/gamemd_357_vs_357_jump_diff.md 的 357 基准完全一致。
传感器函数与当前镜像一致。不能断言整个引擎从未修改，但该路径仍可复现位置变化后的反隐计数残留。

## 根因

AddSensorsAt (0x4DE7B0) 给范围内 Cell 的 SensorsOfHouses 计数加一。
RemoveSensorsAt (0x4DE940) 按调用者格子减一，空格坐标会改用当前位置。
FootClass::Limbo 的 0x4DB36C 恰好传空格坐标。因此离场时当前位置和最后添加的位置不一致时，可能漏清旧格子。
本地 Phobos/Phobos/src/Misc/Hooks.BugFixes.cpp 的 Sensors 区域也用 LastSensorsMapCoords 修复坐标不一致。

## 实现

Hook 0x4D345D 初始化 FootClass +0x574 的未使用 DWORD；0x4DE839 记录实际添加坐标；0x4DE9C9 清理时使用记录坐标并标记已清理。
重复清理跳到原函数尾 0x4DEAD3，避免扣掉其他反隐源的计数。
记录使用 0xA000A000 标记和 12-bit X/Y，已清理为 0xB000B000；引擎地图坐标范围小于 4096。
字段随原始对象内存流保存，不增加对象尺寸或存档格式。不带标记的旧对象回退原清理逻辑。
不会追溯修复旧存档已存在的幽灵计数；不会禁用正常反隐或改变半径。

独立 .invfix RX 节；校验 PE32、ImageBase、Timestamp、Hook 字节及两段完整传感器函数 SHA。
原子替换前核验完整 payload、跳转及函数体；未知或损坏镜像拒绝修改。
没有自动修改用户旧目标文件、当前配置或正在运行的游戏 EXE。

## 验证范围

tests/test_fix_invisible.py 用 Unicorn 执行真实 EXE 的添加/移除循环和补丁机器码；地图查找、Cell 计数和外部虚函数使用替身。
覆盖原版残留复现、死亡时位置变化、重复清理、重叠反隐源、移动、对象内存快照恢复、构造初始化、旧对象回退、损坏拒绝、重复注入、配置调度。
兼容实际用户旧文件、357 autoload 变体与当前镜像；测试 jump/fix_rng/ini_auto_loading/animation_repair 正反安装顺序。
命令：conda run --no-capture-output -n waw2 python -m pytest tests/test_fix_invisible.py -q -p no:faulthandler

机器码仿真不等同于完整游戏及双机长期实测。后续实测需覆盖狗移动/攻击/死亡、运输进出、真实存取档和联机同步。
