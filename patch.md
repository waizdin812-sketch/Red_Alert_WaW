# 磁暴坦克载员射击修复：tesla_transport

适用当前 NPSE 2.0 #359。补丁通过 `patch_list` 注册，默认启用；旧配置升级到
`default_patch_revision=9` 时自动补入一次。此后移除 `tesla_transport`，
启动器恢复原始分支，再加入可重新启用。实现为
`launcher_lib/core/patch/tesla_transport.py`，总说明为同目录 `PATCHES.md`。

## 根因与修复

用户日志 `docs/IE/红堡磁暴坦克IE except.txt` 在 `004C2C19` 写入 `000006DD`，
栈返回 `007357B5`，对应 Unit 析构调用 EBolt 清理。`006FD600` 在坦克
`+0x6DC` 保存电弧，而 `004C2BFA` 因载员的 InLimbo 拒绝在电弧 `+0x20`
保存坦克。电弧到期释放时无法清掉反向引用，红堡被毁并析构乘员时访问已释放电弧。

修复把 VA `004C2BFA` 的 `75 0A` 改为 `90 90`，允许存活 Unit 在 InLimbo
状态建立关联，沿用原生发射点、寿命及双向清理。保留 Unit 类型与 IsAlive 检查，
不新增对象字段或存档数据。校验 PE32、基址、时间戳和创建/到期/析构上下文；
冲突拒绝写入。临时文件复核后原子替换并重算 checksum，无需新增 PE 节。

## 恢复规则

在实际加载的 rulesmd.ini/地图的**武器段**解除旧限制，不能写在 TTNK 单位段：

```ini
[TankBolt]
FireInTransport=yes
[TankBoltE]
FireInTransport=yes
[SuperTeslaTankBolt]
FireInTransport=yes
[SuperTeslaTankBoltE]
FireInTransport=yes
[AssaultBoltTank]
FireInTransport=yes
```

红堡仍须有 `OpenTopped=yes` 并满足自身载员限制。补丁不强制覆盖 INI。
资源工具 `tools/enable_tesla_transport_resources.py` 可备份并更新指定 MIX，
其他成员逐项验证保持不变。

## 验证

在 waw2 环境运行 `python -m pytest tests/test_tesla_transport.py
tests/test_default_patch_migration.py`，验证安装/撤销/重装、冲突拒绝、
原生 x86 SetOwner 与清理路径、配置迁移及用户关闭后的持久性。

隔离游戏副本执行 `tools/validate_tesla_transport.py`：创建 TTNK、SBFRT，
加入乘员后调用原生电弧创建入口 `006FD570`，检查关联、重复发射，到期后销毁红堡；
`--fixture validate_tesla_transport_early.js` 测试电弧存续时销毁红堡。
事件及新增 IE 检查保存在 `.temp/tesla-transport/`。未修复版本在载员电弧
到期后销毁红堡复现 `004C2C19`；修复后到期清理及存续时销毁路径均已通过。
旧存档若已经含有悬空电弧指针，此补丁不能恢复它；请从新局验证。

2026-11-21：30 项自动化测试通过，游戏副本的到期/重复发射/存续时销毁
路径通过，均未新增 IE，结果后继续观察 5 秒。完整武器 Fire 入口的手动
调用未生成电弧，不作为通过证据；游戏验证直接调用实际原生电弧路径。
当前工作目录 `gamemd.exe` 已安装补丁，`expandmd99.mix` 中五个武器限制
已解除。原文件备份见 `.temp/tesla-transport/exe-backup-*` 与
`resources-backup-*`；MIX 其余成员由重打包函数逐一校验未变。
