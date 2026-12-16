# 单人游戏窗口深度分析报告

> 分析日期：2026-08-10
> 分析范围：[singleplayer_window.py](../launcher_lib/ui/singleplayer_window.py)（2848行/120KB）、[game_mixin.py](../launcher_lib/core/game_mixin.py)、[WAWlauncher.py](../WAWlauncher.py) 等关联文件
> 总计发现 **23 个问题**，按严重程度分为三档

---

## 🔴 严重问题（会导致崩溃/逻辑错误/功能不可用）

### 1. `_render_full_map` 硬编码开发者本机绝对路径（已修复）

**位置**: `singleplayer_window.py` 第 ~1839 行

**问题描述**:
```python
renderer_paths = [
    os.path.join("D:\GAME\\redalert_tools\地图\FinalAlert2SP_1.4.0.1\工具教程\地图全息截图器", 'CNCMaps.Renderer.exe'),
    'CNCMaps.Renderer.exe',
    os.path.join('Tools', 'CNCMaps.Renderer.exe'),
]
```

- 第一条路径仅存在于开发者本机，其他用户点击"查看细节图"时外部渲染器永远不可用
- 路径中混用了 `/` 和 `\`，Windows 下虽能容错，但不符合规范

**修复方案**: 已改为优先从 `.temp/CNCMaps.Renderer.exe` 查找，不存在则从 Gitee 云端下载。

---

### 2. `_render_full_map` 的 `finally` 块引用未定义变量（已修复）

**位置**: `singleplayer_window.py` `_render_full_map` 方法

**问题描述**:
```python
try:
    tmp_dir = tempfile.mkdtemp(prefix='waw_map_')  # 可能抛异常，tmp_dir 未定义
    ...
finally:
    shutil.rmtree(tmp_dir, ignore_errors=True)  # ❌ tmp_dir 可能 NameError
```

如果 `tempfile.mkdtemp` 抛异常（如磁盘满），`tmp_dir` 未定义，`finally` 中引用会触发 `NameError`，吞掉原始异常信息。

**修复方案**: 已改为 `tmp_dir = None` 先声明，`finally` 中做 `if tmp_dir is not None` 保护。

---

### 3. `_on_singleplayer_start` 信号处理完全空实现

**位置**: `game_mixin.py`

**问题描述**:
```python
def _on_singleplayer_start(self, config):
    log_info(...)
    # TODO: 后续实现
    pass
```

- `singleplayer_window._on_start_game()` 自行调用 `subprocess.Popen` 启动游戏
- 父窗口完全不知道游戏已启动，无法做前置校验（如检查 `Syringe.exe` 是否存在、杀毒软件冲突提示等）
- 信号机制的 `game_start_requested` 信号被连接但从未被真正消费

**建议修复**:
- 在 `_on_singleplayer_start` 中实现前置检查逻辑
- 将 `_on_start_game` 中的 `subprocess.Popen` 移到父窗口统一管理
- 或者至少将 `_on_singleplayer_start` 中的 `pass` 改为调用 `_on_start_game`

---

### 4. AI 行 `slot` 切换触发 `_recompute_uniques` 的递归/死循环风险

**位置**: `singleplayer_window.py` `_create_ai_row` / `_recompute_uniques`

**问题描述**:

信号链：
```
slot_combo.currentIndexChanged → _on_slot_changed → _recompute_uniques()
  → _recompute_position_availability() → 修改 position/color combo
    → position/color combo 的 currentIndexChanged
      → 可能再次调用 _recompute_uniques()
```

虽然部分路径用了 `blockSignals`，但 `_recompute_uniques` 中对 color combo 的 `clear()` / `addItem()` 操作可能绕过阻塞，形成信号风暴。在极端情况下（如大量 AI 行同时触发），可能导致 CPU 占用飙升或栈溢出。

**建议修复**:
- 在 `_recompute_uniques` 入口增加重入保护标志（`if self._recomputing: return`）
- 使用 `QObject.blockSignals(True)` 在所有修改 combo 的操作前统一阻断信号

---

### 5. `_generate_spawn_ini` 中 Alliances 小队分配逻辑存在覆盖遗漏

**位置**: `singleplayer_window.py` `_generate_spawn_ini`

**问题描述**:
```python
# 玩家选了小队A，部分 AI 选 A，部分选 B，部分选"随机"
# teams 只被分为 [玩家+A-ally] 和 [B-ally]
others = [i for i in ai_indices if i not in player_allies]
# others 包含了 B 小队和"随机"的 AI，它们全部被归入一个队伍
```

选了"随机"小队的 AI 可能与选了 B 小队的 AI 被错误地归为同一阵营，导致游戏内实际对抗关系与用户预期不符。

**建议修复**:
- 在分配前先解析"随机"为具体的小队值
- 按解析后的小队值重新分组

---

## 🟠 中等问题（影响用户体验/性能/可维护性）

### 6. `_preview_cache` 无容量上限，持续增长导致内存泄漏

**位置**: `singleplayer_window.py` `__init__`

**问题描述**:
```python
self._preview_cache = {}  # 缓存已提取的预览图 {section_name: QPixmap}
```

每选一张新地图就缓存一张 `QPixmap`（可能数MB），永不清除。当地图数量较多（几十上百张）时，内存持续膨胀。

**建议修复**:
- 使用 LRU 缓存，限制最大缓存数量（如 20 张）
- 或使用 `functools.lru_cache` 装饰器

---

### 7. `_populate_country_combo` 每次调用创建新 Delegate，旧 Delegate 泄漏

**位置**: `singleplayer_window.py` `_populate_country_combo`

**问题描述**:

`CountryDelegate` 每次调用都会 `new` 并通过 `view.setItemDelegate()` 设置，但旧的 delegate 没有显式删除。该函数被调用 **1（玩家）+ 7（AI 行）= 8 次**，加上每次筛选模式变化时的重建，累积泄漏。

**建议修复**:
- 将 `CountryDelegate` 设为类级别单例
- 或在设置新 delegate 前先 `deleteLater()` 旧的

---

### 8. `participant_container.setFixedHeight` 高度计算不准确

**位置**: `singleplayer_window.py`

**问题描述**:
```python
row_height = COMBO_HEIGHT  # 48
total_rows = 1 + 1 + self.MAX_AI_COUNT  # = 10
self.participant_container.setFixedHeight(total_rows * row_height)  # 480
```

忽略了：
- grid 的 spacing（2px × 9 个间距 = 18px）
- header label 的实际高度（可能 > 48px）
- 各行的实际渲染高度

不同 DPI / 字体下可能出现内容被截断。

**建议修复**:
- 使用 `sizeHint()` 动态计算实际高度
- 或使用 `adjustSize()` + `updateGeometry()` 动态调整

---

### 9. 音效池 16 个 `QMediaPlayer` 窗口关闭时未释放

**位置**: `singleplayer_window.py`

**问题描述**:
```python
_POOL_SIZE = 4  # 每个音效 4 个播放器
# 4 个音效文件 × 4 = 16 个 QMediaPlayer
```

窗口 `closeEvent` 中没有 `stop()` + `deleteLater()` 这些 player。`QMediaPlayer` 会持有音频解码资源，反复打开/关闭窗口会累积资源。

**建议修复**:
- 在 `closeEvent` 中遍历播放器池，逐一 `stop()` 并 `deleteLater()`

---

### 10. 玩家颜色始终硬编码 `Color=0`

**位置**: `singleplayer_window.py` `_generate_spawn_ini`

**问题描述**:
```python
lines.append('Color=0')
```

UI 中用户可以选颜色（`player_color_combo`），但 `spawn.ini` 中 `Color` 始终为 0。虽然 `HouseColors` section 写了正确的颜色分配，但 `[Settings]` 中的 `Color=0` 可能与 Syringe/游戏引擎的行为冲突。

**建议修复**:
- 根据 `player_color_combo` 当前选择动态写入 `Color` 值

---

### 11. `_render_terrain_map` 纯启发式地形颜色映射

**位置**: `singleplayer_window.py` `_render_terrain_map`

**问题描述**:
```python
if tile_set == 0:
    if tile_in_set < 20:   # "可能是"基础陆地
    elif tile_in_set < 50:  # "可能是"沙地
```

完全基于猜测，没有读取 theater 的 `.ini` 文件来获取真实的 tile set 定义。渲染出的地图颜色与实际地形几乎必然不匹配。

**建议修复**:
- 读取对应 theater 的 `.ini` 配置获取 `TileSet` 定义
- 根据真实定义进行颜色映射

---

### 12. 窗口预加载时 `_center_on_screen()` 可能产生异常的初始位置

**位置**: `singleplayer_window.py` `_init_ui`

**问题描述**:

预加载窗口在后台创建时 `_center_on_screen()` 会计算屏幕中心，但此时窗口可能尚未获得正确的屏幕信息（`self.screen()` 在窗口未 show 时可能返回 None 或错误的 screen），导致位置异常。

**建议修复**:
- 预加载模式跳过 `_center_on_screen()`
- 首次 `show()` 时再居中

---

### 13. 启动逻辑重复：子窗口和父窗口职责不清

**位置**: 跨文件

**问题描述**:
- `singleplayer_window._on_start_game()` 直接调 `subprocess.Popen` 启动游戏
- `game_mixin._on_singleplayer_start()` 空实现写着 `# TODO`

游戏启动逻辑完全在子窗口中，父窗口无法集中管理（如记录启动时间、设置全局状态、统一异常处理等）。

**建议修复**:
- 明确启动职责归属：子窗口只负责收集配置，通过信号传递给父窗口统一启动
- 或完全由子窗口负责，但移除父窗口中的空信号处理

---

## 🟡 轻微问题（代码质量/健壮性/边界情况）

### 14. `_color_icon_for_name` 中 Painter 异常处理过于复杂

**位置**: `singleplayer_window.py`

**问题描述**:

`QPainter` 构造失败时会抛异常，后续对 `painter` 的引用可能仍指向一个无效对象。`isActive()` 在某些异常状态下也可能抛异常。整体逻辑（先画圆角再 fallback 画纯色）过于冗长，效果差异极小。

**建议修复**:
- 简化为统一的纯色图标绘制
- 或使用 `QPixmap` + `QPainter` 的 `try/except` 简化版本

---

### 15. `_get_mix_maps` 加载 expandmd96.mix 可能阻塞 UI 线程

**位置**: `singleplayer_window.py`

**问题描述**:

首次选图时触发 `_get_map_preview` → `_get_mix_maps` → `MixReader(open('expandmd96.mix','rb').read())`，读取整个 MIX 文件（可能数十MB）。这是在 UI 线程中同步执行的，会导致窗口卡顿。

**建议修复**:
- 将 MIX 加载移到后台线程
- 或在窗口初始化时预加载

---

### 16. `closeEvent` 未断开信号连接

**位置**: `WAWlauncher.py` `closeEvent`

**问题描述**:
```python
if self._singleplayer_window is not None:
    self._singleplayer_window.close()
```

没有先 `disconnect(self._singleplayer_window.game_start_requested)`。虽然 Qt 在对象销毁时会自动处理，但显式断开是更安全的最佳实践。

**建议修复**:
- `close()` 前先 `disconnect()` 信号

---

### 17. `_on_mode_filter_changed` 切换筛选时强制跳回第一张地图

**位置**: `singleplayer_window.py`

**问题描述**:
```python
self.map_list_widget.setCurrentRow(0)
self._on_map_selected(0)
```

即使用户之前浏览到了第 20 张地图，切换筛选模式后总是跳回第一张，并且触发预览重新加载。

**建议修复**:
- 切换筛选后保持当前地图不变（如果仍在列表中）
- 或记录用户上次选择，筛选后再恢复

---

### 18. `_resolve_player_name` 解析逻辑在 3 处重复

**位置**: 跨文件

**问题描述**:

同一个"从 `RA2MD.INI` 的 Handle 字段解码玩家名"的逻辑被写了 3 次：
- `singleplayer_window._init_ui` 中的 `_resolve_player_name()` 闭包
- `game_mixin._get_player_id()`
- 隐式的 `player_id` 属性传递

**建议修复**:
- 抽取为 `helpers.py` 中的公共函数，3 处统一调用

---

### 19. `_generate_spawn_ini` 中 `player_country_name` 在"随机"分支的索引越界风险

**位置**: `singleplayer_window.py` `_generate_spawn_ini`

**问题描述**:
```python
if player_country_name == '随机':
    player_country_name = self.country_list[player_country_id + 1]
```

`country_id('随机')` 返回 `random.randint(0, 30)`，而 `country_list` 长度为 `1（随机）+ 31（国家）= 32`。`player_country_id + 1` 范围为 `1~31`，理论不越界，但若 `country_mapping` 中 id 超过 30，则可能 `IndexError`。

**建议修复**:
- 添加边界检查 `min(player_country_id + 1, len(self.country_list) - 1)`

---

### 20. `_render_full_map` 中成功路径和 finally 双重清理不干净（已随 #1 #2 修复）

**位置**: `singleplayer_window.py`

**问题描述**:

`try` 块成功时已用 `os.rmdir(tmp_dir)` 删除目录，但 `finally` 中又尝试 `shutil.rmtree`，虽然是 `ignore_errors`，但逻辑混乱。

**已修复**: 随 #1 #2 一同重构。

---

### 21. `_on_ai_count_changed` 方法完全未被使用（死代码）

**位置**: `singleplayer_window.py`

**问题描述**:
```python
def _on_ai_count_changed(self, index):
    """AI 数量改变时，显示/隐藏对应行"""
```

这个方法定义后从未被连接或调用。实际的 AI 行控制由 `_set_ai_count` 完成。

**建议修复**:
- 删除死代码，或确认是否需要连接

---

### 22. `_render_terrain_map` 中 IsoMapPack5 cell 数量计算假设特定地图格式

**位置**: `singleplayer_window.py`

**问题描述**:
```python
total_cells = (map_width * 2) * (map_height + map_width)
```

这是 RA2/YR 等距地图的标准公式，但没有错误处理——如果地图使用不同的编码方式，`decode_format5` 可能返回不完整数据，后续的 `int.from_bytes` 会抛 `IndexError`。

**建议修复**:
- 添加 `try/except` 包裹整个解析逻辑
- 解析失败时返回 `None` 而非崩溃

---

### 23. `SinglePlayerWindow` 没有设置 `WA_DeleteOnClose`

**位置**: `singleplayer_window.py`

**问题描述**:

窗口关闭后实例保存在 `self._singleplayer_window` 中复用。但如果用户期望"关闭即销毁"的行为，当前设计可能导致上一次配置残留（如 AI 的国家/颜色选择在"预加载窗口"中未被重置）。

**建议修复**:
- 如果复用，在 `show()` 时增加重置逻辑
- 如果不复用，设置 `WA_DeleteOnClose` 并置 `self._singleplayer_window = None`

---

## 📊 总结

| 严重度 | 数量 | 典型问题 |
|--------|------|---------|
| 🔴 严重 | 5 | 硬编码路径、变量未定义、信号空实现、递归风险、小队分配 bug |
| 🟠 中等 | 8 | 内存泄漏、资源未释放、硬编码 Color、预览阻塞 UI、职责不清 |
| 🟡 轻微 | 10 | 死代码、代码重复、边界越界、双重清理、体验细节 |

**最迫切需要修复的**:
1. ~~#1 硬编码路径~~ ✅ 已修复
2. ~~#2 `NameError` 崩溃风险~~ ✅ 已修复
3. #4 信号递归/死循环风险
4. #5 小队分配逻辑 bug
5. #6 预览缓存内存泄漏

---

## 修复记录

| 日期 | 问题编号 | 状态 | 说明 |
|------|---------|------|------|
| 2026-08-10 | #1 #2 #20 | ✅ 已修复 | 硬编码路径改为 `.temp` 目录 + Gitee 云端下载；修复 `finally` 中 `NameError`；清理双重清理逻辑 |
| 2026-08-10 | #3 | ✅ 已修复 | `_on_singleplayer_start` 不再空实现，改为以一次性模式启动 `GameDetectThread`；线程在游戏进程退出后自动停止，不再永久后台轮询 |
| 2026-08-10 | - | ✅ 已修复 | 多人游戏同样接入一次性战绩监控：`MultiPlayerWindow` 新增 `game_start_requested` 信号 → `_on_multiplayer_start` 启动 `GameDetectThread`（one-shot）；与多人窗口自有的简易进程监控并行不冲突 |
| 2026-08-10 | #24 | ✅ 已修复 | 国家下拉框闪烁：`SoundComboBox.showPopup()` 先播放音效再 `super().showPopup()`，音效播放时 Qt 处理事件 → `_recompute_uniques()` 的 `clear()` 调用关闭 popup → popup 再被打开，造成闪烁。修复为 `super().showPopup()` 先打开 popup，用 `QTimer.singleShot(0, ...)` 延迟音效 |
| 2026-08-10 | #4 | ✅ 已修复 | 重构参与者表格：新增 `_populate_color_combo` / `_populate_position_combo` 两个 helper 方法消除 ~200 行重复代码；`_recompute_uniques` 加 `_recomputing` 防重入守卫阻断信号风暴；`_recompute_position_availability` / `_update_position_options` 统一使用 helper；文件从 2848 行减至 2737 行 |
| 2026-08-11 | #5 | ✅ 已修复 | Alliance 小队分配 bug：将"随机"小队标签先解析为具体值再按标签分组，每个唯一标签 = 一个独立联盟，不再将不同小队的 AI 误归入同一阵营。多人窗口不需要修复——其 `player_teams` 仅用于 UI 展示，`spawn.ini` 走 `[OtherN]` 直连模式不生成 Alliance 段 |
| 2026-08-11 | #6 | ✅ 已修复 | 预览缓存内存泄漏：`_preview_cache` 从 `dict` 改为 `OrderedDict`，插入时检查长度超过 30 则 `popitem(last=False)` 淘汰最早项，避免无限增长 |
| 2026-08-11 | #7 | ✅ 已修复 | CountryDelegate 泄漏：`_populate_country_combo` 中在设置新 delegate 前对旧 delegate 做 `isinstance(old, CountryDelegate)` 检查并 `deleteLater()`，避免每次 `_recompute_uniques` 重建时累计泄漏 |
| 2026-08-11 | #9 | ✅ 已修复 | 音效池 QMediaPlayer 未释放：新增 `closeEvent`，遍历 `_sound_pools` 逐一 `stop()` + `deleteLater()` 后清空池子，避免反复开关窗口累积音频资源 |
| 2026-08-11 | #10 | ✅ 已修复 | 玩家颜色硬编码 Color=0：Settings 段写入时记录占位行索引，在 HouseColors 解析完成后用 `participants_color_resolved[1][1]`（玩家配色索引）回写替换 |
| 2026-08-11 | #16 | ✅ 已修复 | closeEvent 未断开信号连接：关闭 `_singleplayer_window` 和 `_multiplayer_window` 前先 `disconnect()` 各自的 `game_start_requested` 信号，用 `try/except TypeError` 兜底 |
| 2026-08-11 | #17 | ✅ 已修复 | 切换筛选跳回第一张地图：`_on_mode_filter_changed` 和 `_on_player_filter_changed` 在 repopulate 前保存当前地图 section，筛选后在列表中查找并恢复选中；找不到则回退第一项 |
| 2026-08-11 | #18 | ✅ 已修复 | 玩家名解析逻辑 3 处重复 → 最终统一为从 `user_config.display_name` 获取（参见下方 RA2MD.INI 解耦） |
| 2026-08-11 | #19 | ✅ 已修复 | `_generate_spawn_ini` 索引越界风险 + 隐藏国家：`_build_country_list` 构建 `_country_id_to_name` 反向映射，id 最大国家（如 ID 31）从下拉框排除仅可通过随机获取；`country_id` 随机范围改用 `self._max_country_id`；名称解析统一走 `country_name_for_id()` 反向查找替代 `country_list[x+1]` 硬索引；AI 行消除 `country_id` 重复调用 |
| 2026-08-11 | #21 | ✅ 已修复 | `_on_ai_count_changed` 死代码删除：该方法定义后从未被连接或调用（实际 AI 行控制由 `_set_ai_count` 完成），已移除 |
| 2026-08-11 | #23 | ✅ 已修复 | 窗口复用未重置 UI：新增 `_has_been_shown` 标志位 + `show()` 重写，重新打开时自动调用 `_reset_ui_to_defaults()` 将筛选器、玩家配置、滑动条、复选框、AI 行全部恢复为初始默认值；首次 show（含预加载）不触发重置 |
| 2026-08-11 | - | ✅ 已修复 | **RA2MD.INI 解耦**：spawn 直启游戏后不再经过游戏菜单，玩家无法自行修改名字。`get_player_id()` 改为从 `user_config.display_name` 获取，未注册默认 `'World at War'`；删除 `_sync_display_name_to_handle()`（57行）、threads 中暱称一致性检查（20行）、`resolve_player_name_from_ini()`（42行），4 个文件共移除 ~120 行死代码 |
| 2026-11-25 | 单人对局期间锁定菜单 | 已修改源码 | 遭遇战、载入存档和每日挑战从启动准备起锁定整页。切回启动器或重进页面仍保持锁定，游戏进程退出或启动失败后恢复。保留参战 AI、队伍和原先禁用的空槽位。离屏 Qt 测试模拟进程状态，单人及共享启动相关 51 项通过，未启动游戏。另查多人路径测试，其客户端准备测试桩缺少 `_wait_for_page_patch`，该用例失败。 |
