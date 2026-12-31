# 5903 时空目标修复版

使用本目录的 gamemd.exe，或在 [NP2Compiler.exe](../../NP2Compiler.exe) 的「查看版本」选择「5903 · 时空目标修复版 · 51 项 · b2c99978」。沿用基地回防版 50 项，增加「时空攻击目标失效修复」。默认勾选和历史样本保留。无需新增 INI。关闭游戏、备份原引擎后再替换。联机各端须统一引擎和规则，不能按版本号判断文件相同。

[原始异常分析](../../../docs/IE/5902-51BB7D.md) · [实战采样](frames.json) · [实现](../../patch/temporal_target_guard.py)

## 范围

针对栈顶 0051BB7D，对步兵、车辆、飞机、建筑的 TemporalTargetingMe 更新增加检查。空引用保持原流程。非空时先按活动数组查找，再确认虚表及目标反向引用，匹配时照常更新。失效时按原生 LetGo 的受击方分支解除冻结和刷新状态，不删除受击对象，不修改旧效果或协助者。保留 temporal_legionnaire_ie 处理开火方空引用。假设游戏活动数组自身完整。没有改变超时空移动、超武落点及其他释放流程。

## 验证

2026-12-31 Windows 本地目标机，基线 c14f3da5 含已有未提交改动。无远端队列。05:25 UTC 开始，05:34:50 UTC 校验交付文件。waw2 环境，任务目录 $d 为 .temp/red_alert_waw/temporal_guard_1231b。TEMP、TMP、TMPDIR 均指向该目录。

- 输入 NP2_compiler/base/gamemd.exe #359，从原根目录 85f506b7 的 50 项清单增加 temporal_target_guard。conda run -n waw2 python -B "$d/export.py" 调用 export_game，导出后逐项识别。注册预设前已核验 51 项。
- conda run -n waw2 python -B -m pytest -q -p no:cacheprovider -p no:faulthandler --basetemp="$d/reg" NP2_compiler/tests/test_temporal_target_guard.py NP2_compiler/tests/test_temporal_legionnaire_ie.py NP2_compiler/tests/test_sidebar_profiles.py NP2_compiler/test_compiler.py 通过 51 项，其中新增 37 项。模拟四类对象的空引用、正常效果、带协助者、已移除、类型错误、目标变化及列表边界，另测启停和冲突。
- conda run -n waw2 python -B -m PyInstaller --noconfirm --workpath "$d/build" --distpath "$d/dist" NP2_compiler/NP2Compiler.spec 成功。源码界面核对预设勾选，打包版在私有桌面检测到主窗口，正常关闭退出 0。
- conda run --no-capture-output -n waw2 python -B "$d/run.py" 用例名。初次旧测试环境未成功启动，换当前 Spawner 并延长等待后成功。使用 2barrel、800×600，Syringe -SPAWN -LOG，当前 Spawner BA482078，expandmd99.mix E6151AF6。第 60 帧布置载员与 E1，E1 当前生命提高到 3000。六场正常场景均观察到时空效果与目标匹配，包括四人要塞两场、卸载后再次装车、合攻中击毁要塞、CHURCH、SCLEG。达到 710 帧后结束测试进程，均无 except.txt。各场 UTC 见 frames.json。
- 第七场 recovery 人工将步兵与尚未锁定目标的活动效果关联，60 帧 member=true、bound=false，61 帧步兵仍在、冻结标志与引用清零，108 帧同一效果可正常绑定，265 帧目标离场。此场验证不匹配的恢复逻辑。未复现原联机时序，未进行多人同步、存读档和长局测试。建筑、飞机、车辆的异常恢复仅做模拟验证。

## SHA-256

- gamemd.exe  b2c99978eaca7ea695b9f703bd673731a5740ea69378ab4b5fba06d168893a9f
- NP2Compiler.exe  f229d7b6a269a21801f692e6d09157d3e392ca8f31b67e55215b6756d4e43f33
