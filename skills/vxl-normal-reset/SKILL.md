---
name: vxl-normal-reset
description: Reset or transfer Red Alert 2 VXL voxel normals by matching a target VXL or folder of VXLs to official reference units, then export corrected VXLs, eight-direction renders, before/after comparisons, and a machine-readable report.
metadata:
  short-description: Reference-based VXL normal reset and comparison export
---

# VXL 法线重置

用于处理一个 `.vxl`，或递归遍历文件夹中的 `.vxl`：保留模型几何、体素占用、颜色、肢体结构和 HVA，只根据原版单位的法线风格修正目标体素的 normal index，并输出可审阅的 VXL 与八方向对比图。

## 输入约定

- `target`: 单个 VXL 或包含 VXL 的目录；目录模式递归查找 `*.vxl`，跳过 `original_backup`、输出目录和临时目录。
- `reference`: 原版参考 VXL 目录，最好同时提供对应 `.hva`、`unittem.pal`、`voxels.vpl`。参考目录应有 `sources.json` 记录来源（例如 `ra2.mix/local.mix`）。
- `mapping`: 可选 JSON，把目标文件名/前缀映射到参考单位；若没有映射，按几何尺寸、体素数量和用户指定单位候选匹配。不要仅按文件名猜测。
- `output`: 每个目标建立独立输出目录，保存修正后的 VXL、原始备份、八方向 PNG、before/after 合成图和报告 JSON。

常用参考：光棱坦克用 `fv.vxl`/`fvtur.vxl`，多功能步兵车用 `mtnk.vxl`/炮塔件，幻影坦克用 `sref.vxl`/`sreftur.vxl`；实际项目应以用户指定的原版文件为准。

## 必须遵守的处理原则

1. 先复制目标 VXL 到 `original_backup`，解析前后都保留原始字节哈希。
2. 使用仓库的 `launcher_lib.utils.formats.vxl.parse_vxl` 解析；使用 `launcher_lib.utils.render.vxl_render.VxlRenderer` 渲染。法线候选必须来自渲染器的 `_GAME_NORMALS`（RA2 256 方向表），或来自官方参考体素中的已验证 normal index；不可随机生成法线。
3. 只修改体素记录的 `normal` 字节。保持 `color`、`z`、列跨度、肢体头尾、尺寸、缩放、变换、palette 和 HVA 不变。写回后重新解析，断言几何/颜色/体素数量完全一致。
4. 目标与参考应按肢体分别处理。对于能在参考模型中找到相同坐标/表面区域的体素，优先复制参考法线；对新增或坐标不一致的表面，依据目标体素邻域的暴露面计算方向，再量化到 `_GAME_NORMALS` 最近向量。内部面、接缝、机械件和炮管不要套用主体平滑场。
5. 法线风格应连续但保留棱角：主体装甲使用参考模型的局部法线分布，平面/边缘使用稳定的单一或少量方向；避免逐体素随机抖动和跨部件传播。
6. 发现 `norm_type == 2` 时先确认目标是 TS/36-normal 编码；不要把 256-normal RA2 索引直接写入 TS 模型。除非用户明确要求转换，否则保持原 norm_type。

## 推荐实现流程

1. 扫描输入并生成清单：路径、SHA-256、肢体数、每肢体尺寸/`norm_type`、体素数、是否有 HVA。
2. 读取参考模型及 `sources.json`；渲染参考的八个角度，确认朝向、比例、炮塔/炮管部件对应关系。
3. 为每个目标建立体素字典 `(limb_index, x, y, z) -> (color, normal)`。建立参考法线样本：精确坐标样本优先；否则按表面方向、相邻暴露体素和局部装甲区域筛选。使用 `scipy.spatial.cKDTree` 将归一化方向量化到官方法线表。
4. 生成新字节流并写出；重新 `parse_vxl`，验证：文件可解析、长度合理、体素坐标集合相同、颜色相同、仅 normal 改变。记录变更体素数、法线索引前后分布、未改动体素数和哈希。
5. 使用目标 `.hva`（没有则使用空/单位变换）按 `0,45,90,135,180,225,270,315` 度渲染。每个角度输出 `*_before.png` 与 `*_after.png`，再生成 2x8 或 4x4 的带角度标签合成图。渲染时固定 palette/VPL、画布尺寸、颜色 remap 和裁剪设置，保证前后可比。
6. 输出 `report.json`，至少包含输入/参考路径、映射、角度列表、修改统计、几何保持断言、源文件哈希、输出哈希、警告和失败项。任何一个目标失败时继续处理其余文件，并在最终报告中标红/列出失败。

## 质量检查

- 八方向中主体明暗应接近参考单位：正面/侧面/背面没有突然反转，平面装甲不出现椒盐噪声。
- 对比图必须能看出 before/after；若差异很小仍保留图和统计，不要凭肉眼跳过。
- 对每个输出重新解析并渲染至少一次；删除临时文件前先确认最终 VXL、PNG 和报告均存在。
- 若目标是多肢体模型，分别输出主身、炮塔、炮管的统计；不要把炮塔法线污染到主体。

## 可复用代码位置

- VXL 解析：`launcher_lib/utils/formats/vxl.py`
- RA2 法线表与渲染：`launcher_lib/utils/render/vxl_render.py`
- 现有法线迁移实例：`tools/vxl/build_zep3_normals.py`
- 八方向对比渲染实例：`tools/vxl/add_zep6_rhino_horn.py`、`tools/vxl/add_zep6_front_rim.py`
- 参考案例：`extracted_mix/北欧三坦克法线重置/`，其中 `official_reference/`、`original_backup/`、三个 `*_八方向/` 目录和汇总 PNG 可作为验收样例。

## 交付格式

默认交付一个输出目录：

```text
output/<name>/
  <name>.vxl
  <name>.hva                 # 若输入存在则原样复制
  original_backup/<name>.vxl
  eight_directions/<name>_000_before.png ... <name>_315_after.png
  <name>_八方向法线重置对比.png
  report.json
```

向用户说明：处理了哪些文件、使用了哪些参考单位、修改了多少体素、几何是否保持、输出文件和对比图的路径，以及任何无法可靠匹配的部件。
