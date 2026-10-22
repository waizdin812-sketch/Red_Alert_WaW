# WAW 自走棋

独立桌面程序，不运行 gamemd.exe。资源来自玩家本地 WAW 目录。

## 启动

本机已生成 Windows 目录版，可双击 `zizouqi/play.cmd`。
可执行文件与旁边的 `_internal` 目录必须一起保留。

源码方式在仓库根目录运行：

```powershell
conda run -n waw2 python -m zizouqi.main play
```

VS Code 直接运行 `zizouqi/main.py` 也会打开桌面。
指定另一份游戏资源：`python -m zizouqi.main play --game-dir D:/Games/WAW`。

## 当前规则

- 上方每轮 5 张商店卡依次滑入翻转，下方为常驻玩家牌库；棋盘使用游戏 MIX 内的原版温带草坪纹理。窗口较窄时商店自动排成两行。
- 初始牌库为空；每回合商店抽出 5 张牌，购买价格直接读取单位 INI 的原版 `Cost`，不转换为 1-5 费用档。
- 从自己的牌库选择卡牌再部署；右键撤回只收回牌，不退购买费用。重复购买可获得多份同名单位。
- 初始金币为 12500，收入、利息、刷新和经验购买使用同一原版金额尺度；失败和平局按基地规则结算。未花金币和已购卡牌保留到下回合，阵亡不消耗卡牌。
- 初始人口 3、最高人口 8（经验升级决定当前上限）；准备阶段 30 秒，双方准备后可立即交战。商店包含 SHP 英雄步兵和有模型的陆地 VXL 车辆。
- 军备国家按启动器科技树的 `Countries` 与单位 `Owner` 字段筛选；开局确定首个国家，之后在第 3、5、7 等回合可追加国家军备，先前国家仍保留在随机池中。每个可选回合只能确认一次，不能借国家切换反复免费刷新商店。商店同时包含步兵和坦克等车辆单位。
- 牌库卡牌支持拖拽到己方格子，拖拽时显示半透明连线和落点虚影；松开鼠标才提交部署。
- 战场单位有地面阴影；单位死亡后立即移除实体并播放独立爆炸效果，不再逐渐淡出。
- 最多 18 回合或基地生命归零；战斗 25 秒进入决战加速，35 秒超时按平局处理。
- 基地伤害为 `2 + 存活单位威胁值`，威胁值根据原版 Cost 分为 1/2/3 三档并封顶 10 点。
- 素材来源沿用启动器链路：`ra2.mix/cache.mix` 调色板、`ra2.mix/local.mix` 原版 VXL/HVA、`ra2.mix/conquer.mix` 原版 SHP，以及 `ra2md.mix` 的扩展子包。运行 `python -m zizouqi.main assets` 可查看当前资源诊断。
- 回合结束后商店换新，可用已有卡牌重新布阵；单机对手同样从商店购买并保留牌库。
- 生命、武器 Damage、射程、ROF、Burst、弹体、弹头、基础及扩展护甲倍率均从 INI 读取。基础伤害辅助函数已对照当前 EXE 仿真，主副武器按可伤害目标的护甲选择。
- 已接入主副攻击动作、开火帧、SHP 开火/弹体/爆炸素材和 VXL/HVA 组合渲染；缺失素材仍有回退效果。技能事件也会在战场显示脉冲反馈。
- 美国灰熊 AGTNK 已读取 Weapon1–6 与循环盖特阶段：先四连发火箭，再切换坦克炮；伤害、连发、冷却与炮口均来自 INI。不可见占位武器不再绘制成激光。
- 开火音效读取武器和动画的 Report，移动及死亡读取单位音效；复用 launcher_lib 的 MIX 音频解析，右上角喇叭可静音。坦克移动遵守单格占用、最小间距并可绕过单位；这不是原引擎完整地图碰撞复现，详见 [COMBAT_FIXES.md](docs/COMBAT_FIXES.md)。
- 普通平地弧线弹已按 FLH 炮口、发射速度及重力逐帧飞行，按实际爆炸位置计算范围伤害；移动目标可以避开。联机同步实际弹体坐标。跟踪弹、特殊弹种、完整碰撞及伤害修正仍待还原，详见 [ARCING_RUNTIME.md](docs/ARCING_RUNTIME.md)。

## 双人联机

开发时先启动服务器：

```powershell
conda run -n waw2 python -m zizouqi.main server
```

打开两个游戏窗口，点击“联机房间”，服务器填 `ws://127.0.0.1:8765`；
一方创建房间，另一方用房间码加入。两方的兵力都显示在各自左侧。
服务器执行抽牌、购买、牌库/余额校验、布阵、倒计时、战斗和结算；商店、牌库、余额对对手保密，准备阵容也不公开。

公网使用 `wss://实际域名`，两名玩家均主动连接服务器，不需要玩家端口转发。
服务器保留掉线席位 60 秒，客户端自动重连；超过期限判负。
恢复凭据只保存在当前进程内，关闭程序后不会恢复旧席位。

部署步骤见 [NETWORK.md](docs/NETWORK.md)。
**已通过本机双 Qt 客户端和本地 TLS 验证；尚无实际公网部署，跨公网验收未完成。**

## 构建与验证

```powershell
conda run -n waw2 python -m PyInstaller --noconfirm --distpath zizouqi/build/dist --workpath zizouqi/build/work zizouqi/deploy/WAWAutoChess.spec
conda run -n waw2 python -m pytest zizouqi -q
conda run -n waw2 python -m zizouqi.tools.desktop_check
conda run -n waw2 python -m zizouqi.tools.network_check
```

构建输出：`zizouqi/build/dist/WAWAutoChess/WAWAutoChess.exe`。
游戏资源不随构建复制。服务器可使用导出的规则 JSON，不需要 MIX 或 Qt。

## 剩余目标

完整引擎逆向仍在进行：特殊弹头/技能、完整武器选择和连发、原引擎弹道、移动转向与特殊开火条件、
动画计时与粒子、受击对象的伤害修正，以及真实公网部署验收尚未完成。基础武器音效、移动音效和死亡音效已经接入。
REA 工具已运行检查并记录证据；本机尚未配置 Ghidra/IDA 后端，深度反编译尚不可用。
见 [ENGINE_RESEARCH.md](docs/ENGINE_RESEARCH.md)。现有实现不宣称与 WAW 原引擎等价。
