# 移除六组混淆 Hook 的测试版本

工作区根目录的 CnCNet-Spawner-NP2.dll 已替换为移除注册后的版本。

## 改了什么

移除之前分析的 6 个混淆函数对应的全部 15 条 Syringe 注册：命令来源记录、来源一致性检查、10 处控制权检查、伊万炸弹引爆检查、生产许可检查、读档后的建筑类型参数保存。

具体做法是清空这 15 个注册表项，并移除它们对应的 15 条指针重定位，重新计算 PE 校验和。注入器读取注册表时会跳过没有函数名的表项。因此这些位置不再通过注册表挂接到游戏。

这是移除挂接注册，不是把 DLL 里函数机器码剪掉。函数体仍保留，其他动态安装的辅助校验没有删除；例如辅助入口也能调用建筑类型快照函数，因此不能说整个建筑参数校验系统已经关闭。

其余 149 条注册逐项与原文件一致，代码段、只读数据段、数据段逐字节未改，gamemd.exe 未改。没有对这个版本作联机实测，也没有据此确认 RE 已修复。

## 原文件在哪里

[原 DLL 备份](CnCNet-Spawner-NP2.original-a0c23ecf.dll.bak)。

恢复方式，在仓库根目录运行：

    cp docs/RE/1117/CnCNet-Spawner-NP2.original-a0c23ecf.dll.bak CnCNet-Spawner-NP2.dll

备份后缀为 .bak，不作为根目录可注入 DLL 的副本。

## 校验结果

- 原 SHA256：a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a
- 新 SHA256：ec771f15e4ad59c01347a30d1f561a77e96fe6a941a925887abc36a40945df5a
- 文件长度不变，实际变化 152 字节。
- 保留注册：149；移除注册：15。
- PE 校验和正确；模拟两个非首选加载地址，移除表项仍为零，保留的函数名指针正确重定位。
- 原文件自身另有五个零填充表项包含重定位，此次未改；不声称整个原始表在任意地址映射后的扫描都已验证通过。

复现脚本：[remove_obfuscated_spawner_hooks.py](../../../tools/remove_obfuscated_spawner_hooks.py)。脚本仅接受指定哈希的原文件，不会对修改后的文件重复打补丁。

详细记录：[obfuscated_hooks_removal_report.json](obfuscated_hooks_removal_report.json)。

本目录之前的 Hook 分析和 inventory 是原 DLL 的证据，不能将其哈希和 164 条注册数量当作改后 DLL 的状态。
