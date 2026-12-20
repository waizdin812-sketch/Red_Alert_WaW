# NP2Compiler 隔离游戏测试目录

此目录包含独立游戏副本。启动器使用 Windows 私有桌面运行 Syringe 和 gamemd.exe，不会把游戏窗口带到用户当前桌面。

## 当前测试镜像

- 基础镜像为 `../base/gamemd.exe`，NPSE 2.0 #359。
- `game/gamemd.exe` 是 5901 版本，启用 `equivalent_prerequisites`、`np2_long_ini`、`powers_up_multiple`、`cameo_change`、`only_show_cameo`、`building_unit_change`、`ai_trigger_modify` 和 `ai_traffic_jam`。
- 私有桌面启动检查已在 8 秒内发现 `game/gamemd.exe` 进程，之后由测试脚本结束进程。
- 当前检查确认组合镜像可以启动。单位转换、AI 选插件、侧栏交互和防堵车等场景尚未逐项实测。

`manifest.json` 记录当前基础镜像、测试镜像校验值、补丁列表和运行结果。`game/syringe.log` 与 `game/DEBUG.txt` 保存启动日志。

## 历史步兵切换验证

`type-switch-runtime.json` 和 `type-switch-reload-runtime.json` 记录此前使用 `jump` 与 `infantry_mobile_deploy` 镜像完成的测试。该历史镜像验证 E1 与 SHK 双向切换、移动、武器伤害和读档恢复。它不代表当前建筑转换补丁的验证结果。

## 测试规则

`fixture-rulesmd.ini` 和 `game/expandmd99.mix` 用于历史步兵切换用例。当前启动检查不会加载一个专门覆盖新补丁场景的地图。
