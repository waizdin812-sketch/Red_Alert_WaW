# 红警自走棋（独立程序）

当前代码提供首个可执行切片：通过现有 `MixReader` 读取 `expandmd99.mix`/`langmd.mix`，提取英雄与 Cameo；提供确定性的自动战斗核心；提供互联网可部署的双人房间 TCP/JSON 原型。运行 `python -m zizouqi.main assets` 或 `python -m zizouqi.main server --port 8765`。

联网采用出站连接到房间服务，玩家无需同一局域网。当前服务仍是开发原型，尚未完成 TLS、中继、认证、重连和公网部署；不能称为最终联网对战。
