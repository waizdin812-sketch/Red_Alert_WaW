# NP2 Seed 读取链（静态证据）

对象：CnCNet-Spawner-NP2.dll，SHA-256
a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a。

当前已经确认一段具体的配置读取过程：

1. NP2 配置加载函数从 EBX+0x1F4 取默认值，把字符串 Seed（DLL RVA
   0x26E84）和字符串 Settings（RVA 0x26B7C）压栈。
2. 在 RVA 0x687D（VA 0x1000687D）调用 NP2 的整数读取包装；调用前把
   EBX+0x1F4 的旧值作为默认值压栈。该包装在 RVA 0x19B0 跳转到游戏的
   0x5276D0，与 CCINIClass::ReadInteger 的公开接口地址一致。
3. 返回的 EAX 写回 EBX+0x1F4，因此 EBX+0x1F4 是 NP2 配置对象中的 Seed 字段。
4. 配置交接函数 RVA 0xA160 读取该字段；RVA 0xA167 取数据表
   [0x100321C8]，该槽在当前 NP2 中保存目标 gamemd VA 0xA8ED94；RVA
   0xA16C 执行 [目标]=Seed。链条是：
   spawn.ini Settings.Seed → NP2 EBX+0x1F4 → gamemd.exe A8ED94。
   线性候选报告见 docs/np2-seed-candidates.json。

这已经把 spawn.ini 的 Seed 读取和写入 gamemd.exe A8ED94 锚定到了具体指令。
仍需核对其他地图、读档、随机地图或启动器路径是否会再次写入它，并在实际
多玩家故障中记录这些写入。不能把一次成功的启动链直接当成历史 RE 的根因。

本证据来自静态反汇编和公开 YRpp 接口对照；没有声称观察了运行时写入。
