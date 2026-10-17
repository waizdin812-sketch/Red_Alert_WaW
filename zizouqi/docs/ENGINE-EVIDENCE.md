# gamemd_359.exe MIX 读取证据

目标 SHA-256：`e438cd602f7ad03ea1bec4be9b9ae057766d14d168a6f69e869caed30b5dbf41`。
REA GNU objdump 证据见 `evidence/rea-headers.json`；目标为 PE i386，入口 RVA/地址记录为 `0x007cd80f`。

字符串证据来自 `strings -a gamemd_359.exe`：引擎启动阶段明确出现 `RULESMD.INI`、`ELOCAL*.MIX`、`ECACHE*.MIX`、`LOCAL.MIX`、`LOCALMD.MIX`、`CACHE.MIX`、`CACHEMD.MIX`、`RA2.MIX`、`RA2MD.MIX`、`EXPANDMD%02d.MIX`，并且还加载 `CAMEO.MIX`、`CAMEOMD.MIX`、`CONQUER.MIX`、`CONQMD.MIX`、`ISOGEN.MIX`、`ISOGENMD.MIX`、`GENERIC.MIX`、`GENERMD.MIX`、`NEUTRAL.MIX`、`NTRLMD.MIX`、`LANGUAGE.MIX` 和 `LANGMD.MIX`。这些是 shipped-artifact 观察，不代表每个包在当前目录存在。

`Ares/YRpp/MixFileClass.h` 是源码侧结构证据：`MixFileClass` 保存文件名、Blowfish/Encryption 标志、文件数、文件大小、起始偏移及头表；`Bootstrap()` 地址为 `0x5301A0`，构造入口为 `0x5B3C20`。对应原始反汇编保存在 `evidence/mix-bootstrap.asm` 和 `evidence/mix-constructor.asm`。

`evidence/mix-lookup.asm` 包含相邻的两种查找：0x5B40B0 查询资源缓存树 0xABF00C；0x5B4430 遍历 MIX 链表 0xABEFE0，在各包的 12 字节条目数组中按有符号键进行二分查找。0x7DCFC4 是大写转换，实际哈希调用为 0x4A1DE0。

当前 `zizouqi/assets.py` 是可运行的兼容层，复用了启动器的 MIX 解析器；它已经支持松散文件优先、多个顶层 MIX 和嵌套 MIX，但其完整优先级、加密键和所有启动阶段排序仍需继续从 EXE 调用点确认。不得把这份兼容层当作已完成的 1:1 引擎实现。

追加反汇编证据：`evidence/mix-hash.asm` 对应 `0x4A1DE0`、`0x4A1FB0`。代码使用表地址 `0x81F7B4` 的 256 项表，循环中执行 `~state`、低字节异或、右移 8 位、查表异或、最后再取反；这是 CRC32 风格的 Westwood 文件名键生成路径。`0x7DCFC4` 则负责将 ASCII 小写字母原地转换为大写；该处未观察到哈希表初始化，不能把它误认为主哈希函数。

`0x5B44xx` 的查找路径先复制请求名，调用 `0x7DCFC4`/`0x4A1DE0` 获得键，然后遍历全局 MIX 链表 `0xABEFE0`，比较条目键并返回文件偏移、大小和所属 MIX。当前实现应继续按“挂载顺序 + 首个命中”封装，直到获得完整启动排序证据。

`evidence/hash-vectors.json` 从目标 PE 的虚拟地址 `0x81F7B4` 提取了 256 项表：全部与 IEEE CRC32 多项式 `0xEDB88320` 一致。静态复现的关键步骤是 ASCII 文件名转大写、按长度余数追加一个长度字节和重复最后一个不完整四字节块的首字符至 4 字节边界、逐字节 CRC32；`rulesmd.ini`、`artmd.ini`、`ra2md.csf` 向量均与 `zlib.crc32` 结果一致。这一结论已替换此前“尚不能断言公开 CRC”的保守判断。

`evidence/bootstrap-strings.json` 将 `0x5301A0` 启动反汇编中的字符串操作数解析为可读文件名。它直接观察到启动顺序中的 `RA2MD.MIX`、`RA2.MIX`、`CACHE.MIX`/`CACHEMD.MIX`、`LOCALMD.MIX`/`LOCAL.MIX`、`CONQMD.MIX`、`GENERMD.MIX`/`GENERIC.MIX`、`ISOGENMD.MIX`/`ISOGEN.MIX`、`CONQUER.MIX`、`CAMEOMD.MIX`/`CAMEO.MIX` 和 `MAPSMD*.MIX`。`NPSE2.0.MIX`、`MMENU.MIX` 是本版本启动路径另外检查的包。该 JSON 保留了每个字符串的指令地址和 SHA-256。
