# 双端原生网络攻击进展（2026-10-28）

任务保持active。已从单端原生命令推进到双端回环网络：仅client0通过EXE359的0x646E90入队六条攻击，client1只观察。构造/打包/入队函数导出见mission-network-ghidra.txt；re_network_fixture.py逐条校验导出字节及完整三个函数，运行时再次预检。尚未证明真实多人RE根因，尚未实现生产C++和完整房主收集。

## 第一轮失败条件

re-network-combat-baseline.json，capture-af425812bcca：机场归REProbe1，client0创建成功、client1在owner lookup返回1后跳过建筑，CRC从第0帧不同，早于第60帧攻击。当前EXE的0x44F8D5比较owner与CurrentPlayer，0x44F8DB相等则跳过；不能当作玩家机场战斗RE复现。原始失败记录保留。

另发现seed探针误报：0x52FC68的JNE直达0x52FDF9，绕过0x52FDF4写入；后者不能一概当成写入确认。新增实际bypass入口与join只读事件，不伪造seed-write。此处为采集器修正，不代表seed造成普通RE。

## 修正归属后的双端记录

re-network-combat-neutral.json，capture-61dd246c7b1b，位于既有waw-re-pair-20261027-seed-restored/client0及client1。机场改为Neutral以避免本端owner跳过；两端相同地图与seed。

- client0六条原生入队命令，在两端均执行六次相同语义/时序的MegaMission事件。只有sender发送。
- 两端63次机场伤害序列一致，第一击81帧，致命伤736帧；来源对象、伤害输入、父area、返回和对象候选ID一致。此场景无飞机。
- 共同CRC帧0至1424，共1425帧全部一致。采集82040/82195条，均0 dropped/probe_errors、status=stopped。
- 但双方Syringe日志在21:55:10记录0xC0000005 at 0x00000000；发生阶段与原因仍待验证，不可把整轮宣称为成功。输入恢复、进程清理通过。
- validate_re_network_fixture将trace_validated与experiment_validated区分；提供--run-report时需检查运行异常、capture身份、配置恢复及进程清理。不能只凭CRC一致掩盖异常。

下一步先定位此运行异常是否与退出/探针卸载有关，保留时间和调用栈证据，完成无异常双端基线；随后加入真正通过网络建立的飞机关联，并比较AOE/非AOE、致命/非致命及起降状态，寻找真实跨端首个分叉。
