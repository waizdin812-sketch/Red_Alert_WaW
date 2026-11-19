# 武器动画生成步兵的所属传递

目标：修复弹头 AnimList 创建的 MakeInfantry 动画缺少触发者阵营的问题，囚徒卡车是应用点，默认启用且支持撤销。

证据：extracted_mix/rulesmd.ini 的 YRTRK / ReleasePrisoner / ReleasePrisonerWH，artmd.ini 的 RELEASEYC1..4；当前 EXE 469C93 创建弹头动画；421FBC 清空 Anim.Owner；424988..424A19 空所属回退 Civilian 并将所属作为 CreateObject 参数。真正突变 518A96..518AFF 已原生设置攻击者或 SourceHouse，不能误称为突变 bug。Ares Hooks.MakeInf.cpp 在相同弹头路径补全所属。

实现约束：只修复武器弹头直接生成的 MakeInfantry 动画；不按单位名称匹配，不改变兵种、数量、落点、伤害及真正突变的所有权。保留已有动画所属，无有效来源则保留原生回退。使用已有 Anim.Owner，无新增存档布局。基础仿真、PE 生命周期、默认组合与迁移验证；用户明确不要求实际游戏测试。原始 gamemd.exe 不可改写。

顺序：
1. pytest + Unicorn 执行原生创建/所属选择路径，先复现回退并使修复断言失败。
2. launcher_lib/core/patch/animation_infantry_owner.py：校验版本/上下文，调用原生构造函数后传递来源，原子安装/撤销/复核。
3. patch_exe 注册及撤销；两个默认列表、迁移 revision 5，保留升级后的用户关闭。
4. PATCHES.md 记录根因、配置链、行为边界及基础验证。

命令：python -m pytest tests/test_animation_infantry_owner.py tests/test_default_patch_migration.py -q；按更改范围补跑现有默认补丁组合测试。Python 命名和 PE 写入风格沿用 ai_superweapon_targeting.py。

## 验证结果

最终名称：`animation_infantry_owner`，默认列表两处一致，迁移 revision 5。

`python -m pytest tests/test_animation_infantry_owner.py tests/test_default_patch_migration.py tests/test_ai_superweapon_targeting.py tests/test_ai_ignore_neutral.py -q`：35 passed。
覆盖实际 x86 弹头动画所属传递/原生 Civilian 回退/CreateObject 所属参数，真正突变攻击者及 SourceHouse 两条原生路径，默认组合与关闭恢复、损坏拒绝和配置迁移。动画构造的内存分配脚手架在测试中模拟，非游戏实测。
Python compileall 及变更范围 git diff --check 通过。仓库原始 gamemd.exe SHA256 保持 e438cd602f7ad03ea1bec4be9b9ae057766d14d168a6f69e869caed30b5dbf41。
