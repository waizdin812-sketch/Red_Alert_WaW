# ini_auto_loading 与 1108/1111 事故的独立审计

日期：2026-11-11。当前样本 SHA256：`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`。未修改生产 EXE 或补丁源码。用户后续提供的前提是这些局没有生产配置 AutoLoad/AutoLoadInf 的载具；故启用分支缺陷不能直接解释这些事故。

## 样本与语义

`ini_auto_loading.is_applied()` 对当前样本返回真。Hook `004FB64B` 跳往 `.aloini` 的 `00C4B000`；929 字节实际 payload 与当前 `build_stub()` 逐字节相同。名字容易误解：这是在生产完成后读取单位段 `AutoLoad` / `AutoLoadInf` 并创建乘员的补丁，不是通用 INI 文件自动加载。

入口执行一次原函数 `004CA1A0`，之后才保存寄存器/标志、查询类型和 INI。原函数在生产进度为36h且Object非空时于`004CA1BA`清空Factory+58。因此看到空Object本身不能证明该补丁写坏了工厂。

## 与本次事故最相关：未配置分支原始机器码 A/B

`tools/probe_re_autoload_missing_equivalence.py`在仿真内分别运行原CALL和当前真实payload；只把类型虚函数返回值替换为受控类型，真实CompletedProduction、ReadString及实际到达子函数均执行。原CALL仅在仿真内恢复，磁盘无改动。

四组：缓存段缺键、空INI缺段、非空已排序段缺键、非空未排序段缺键，全部通过。每组两侧在`004FB650`比较全部通用寄存器、ESP、EFLAGS、Factory 128字节、transport 2048字节，均一致；Factory+58均由原函数清0。未到达所监控的随机函数入口65C780/65C7E0。

额外非栈写入边界：

- 缓存空段/已排序非空段缺键：两侧非栈写完全相同，仅正常Factory字段更新。
- 缺段：补丁额外清除INI+4/+8查询缓存。
- 未排序非空段：ReadString调用原排序函数，将INI索引项排序，并更新排序标记和查询缓存。

所以不能笼统称ReadString无副作用；已观察副作用属于INI查询索引/缓存，未观察Factory/transport差异或RNG调用。覆盖是受控INI形状，不是所有真实规则字典、哈希碰撞或历史损坏状态的证明。证据：`re_autoload_audit_20261111_missing_equivalence_final.json`。

## 启用分支存在的问题，不能移作事故结论

`tools/probe_re_autoload_contract.py`执行实际payload、真实CompletedProduction和真实AddPassenger，创建/INI/坐标/Remove使用明确桩。六组局部用例通过：未配置、禁用、正常混合列表、零容量、超容量、Remove失败。

1. 最大32人的限制不是载具容量限制。测试type+5E0设0仍装2人，设4而配置40个E1则装32人；payload未检查容量字段。字段名来自布局参考，实验直接证明该偏移不参与容量门控。
2. 乘员Remove返回false时仍加入Passenger链。
3. 每个新乘员Remove会调用两次：payload直接调用一次，真实`004733A0`在`004733B0`再调用一次。两次调用的生命周期副作用未完整实机验证，不能据此称必然失步。
4. 本轮未测试OpenTopped启用分支和所有乘员类型。

这些是启用功能的实现边界，不适用于用户明确未生产AutoLoad载具的事故。证据：`re_autoload_audit_20261111_contract_native_missing.json`，其中native_missing例使用真实ReadString，其他启用例INI返回为受控桩。

## 结论与下一步

当前证据不支持“ini_auto_loading必然制造Factory空对象”这一解释。原逻辑本就清空Factory.Object；该补丁在实际未配置早退的四组原生函数A/B中没有改变Factory、transport或返回现场。现有事实仍不能排除复杂真实INI状态或运行时组合问题，但不应把启用分支的容量/Remove问题当成这几场事故的原因。

应继续追查首次失步，并单独处理Factory诊断函数对合法空Object不检查的缺陷；两者是不同层面。进一步真实联机A/B必须确认各端EXE和规则身份、从干净源生成补丁开启/关闭副本并保存完整诊断，不能只从patch_list删名字：补丁管理器不会撤销磁盘上已有补丁。
