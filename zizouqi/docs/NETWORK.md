# 互联网双人对战设计

状态（2026-10-18）：权威 WebSocket 服务与 Qt 客户端已实现；本机双客户端
对局/重连/连续回合和本地 TLS 证书验证通过。公网部署与跨公网验收尚未完成。

客户端 → HTTPS/WSS 公共入口 → 权威对局服务器。两名玩家均作为客户端建立出站连接，不进行玩家之间的直连。独立服务器提供房间服务和战斗计算；游戏资源和渲染在客户端，战斗规则版本在服务端固定。

## 房间与状态

房间状态：waiting → preparation → combat → results → preparation/finished。只有服务器可推进状态。房间最多两名玩家；加入凭据与随机恢复凭据分别管理，房间码不能替代玩家身份。断线保留席位一段可配置时间，超过期限由服务器结算弃权；恢复时发送完整状态快照。

## 协议约束

客户端命令包含协议版本、递增序号、操作类型与参数。允许创建房间、加入房间、选牌、部署、撤回、准备和恢复连接。服务器从连接绑定的身份确定玩家，不接受客户端指定自己的阵营或写入血量。对重复序号去重，对过期阶段的操作拒绝，对消息大小、频率、房间数和单位数设上限。

快照包含房间阶段、服务器 tick、准备结束时间、双方可公开的布阵、单位状态、战斗事件和结果。倒计时和结算服从服务器时间；客户端插值不改变判定。重连后快照覆盖本地预测。准备阶段的信息是否隐藏是可配置规则，私有手牌不向对手广播。

规则与资源兼容握手采用规则版本及规则摘要；具体资源摘要按实际使用的文件计算，不能仅用目录名判断兼容。服务器只接受内置规则白名单中的单位与卡牌。

## 部署与验收

交付服务器启动入口、依赖清单、TLS 反向代理示例、健康检查、配置说明。开发本机双客户端验证与实际跨公网验证分别记录。部署需要实际公共主机和域名；未获得这些条件时仍实现可部署服务，但不得称公网验收通过。

### 部署步骤

1. 在拥有完整 WAW 资源的开发机导出：

   `conda run -n waw2 python -m zizouqi.main export-rules --output zizouqi/server-rules.json`

   该 JSON 包含服务器可用卡牌与数值及资源摘要，不含 MIX/图片。素材或规则改变后，
   应重新导出并重启服务器；当前仅接受同一摘要客户端。

2. 将 zizouqi 源码（排除 build/evidence/tests）和 server-rules.json 放在服务器
   /srv/waw-chess 下，确保 /srv/waw-chess/zizouqi/__init__.py 存在。
   在服务器 waw2 环境安装 requirements-server.txt：

   `conda run -n waw2 python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple/ -r zizouqi/requirements-server.txt`

   使用导出目录启动，不需要 launcher_lib、MIX、Qt、numpy 或 OpenCV：

   `conda run -n waw2 python -m zizouqi.main server --catalog zizouqi/server-rules.json --host 127.0.0.1 --port 8765`

3. 将域名 DNS 指向该主机，用 deploy/Caddyfile 中的配置代理。
   替换示例域名，开放主机 80/443。Caddy 自动签发 HTTPS 证书并支持 WebSocket
   升级。8765 只监听服务器回环地址。
   可选 systemd 配置见 deploy/waw-chess.service，需修改 conda 路径、工作目录和账户。

4. 健康检查：`https://实际域名/health` 返回 `{"status":"ok"}`。
   两名客户端在“联机房间”填 `wss://实际域名`，创建或加入房间。
   客户端会验证服务器证书，不忽略 SSL 错误；非回环 ws:// 地址被拒绝。

也可直接使用 `server --cert /path/fullchain.pem --key /path/privkey.pem --host 0.0.0.0`
启用 TLS。证书续签和服务重载由运维负责。

### 当前实现边界

- 协议为 WebSocket JSON，版本 1，规则集 waw-autochess-4；旧规则目录需重新导出。
- 握手返回协议与摘要；create/join/resume 必须提供相同版本及 digest。
- room 返回房间码、slot 和随机恢复 token。token 不向对手广播，客户端只存内存。
- buy/deploy/withdraw/ready 包含 seq、round、phase。buy 只接受服务端生成的本轮 offer_id，不接受客户端价格或数量。seq 从 1 递增；失败命令也消耗序号，
  重复命令不再次执行。服务器根据连接绑定 slot，不读取客户端 owner/伤害字段。
- preparation 快照隐藏对方单位；combat 后公开双方战斗快照。商店、牌库、金币始终不向对手公开。购买重复请求不会重复扣款，跨轮旧 offer_id 被拒绝。胜者加钱，败者不扣款，牌库和余额跨轮保留。
- 最多 100 房，每房两席；单连接每秒最多 30 条，消息最大 16 KiB。
- 断线仍推进服务器回合，席位保留 60 秒；超期弃权。等待房间 5 分钟过期，
  结算房间保留 2 分钟。重启服务会丢失内存房间，尚未做持久化。
- 服务端只运行当前独立战斗规则，尚未包含原引擎特殊技能/弹道语义。

### 验证记录

已验证：真实 WebSocket 双连接、第三人满房拒绝、越界/越权操作拒绝、
重复命令去重、恶意 state 提交拒绝、握手摘要不匹配、凭据重连、
断线超时判负，以及验证证书的本地 WSS 握手。

`conda run -n waw2 python -m zizouqi.tools.network_check` 使用两个真实 Qt
客户端验证创建/加入、私有布阵、掉线自动恢复、双方一致的结算与下一回合。
这些是本机测试；不同外网客户端连接实际公网主机的验收仍未进行。
