# 可信独占写入通道示例

本目录只提供上位机侧授权适配和隔离用例。现场默认没有安装这项服务。真实 PLC 读写、身份目录、密钥托管与原生浏览器会话绑定需要按现场受信任系统实现。不得把本示例直接暴露为匿名网络服务。

## 为什么需要宿主授权

PLCnext 的 EHmiChanger 允许读写 HMI 数据，EHmiLevel1 等角色可限制页面或对象。控制器标签在客户端之间共享，StationID 是客户端本地值。尚未核实该机型存在可在 IEC 每个写请求上可靠提供已认证操作者及独占权的原生接口。仅在页面上隐藏按钮或从浏览器回写用户名都不能证明操作者身份。[厂家用户和角色说明](https://engineer.plcnext.help/2026.6_en/HMI_Security_PLCnext_UserRoles.htm) · [厂家本地与全局标签说明](https://engineer.plcnext.help/latest/HMI_Tags_Client.htm)

## 现场适配步骤

1. 每台网关只部署一个可信写入代理，按站点锁定控制器身份、连接和证书。由本机服务负责 TLS 客户端证书验证，要求 CERT_REQUIRED。管理员将证书 SHA-256 指纹映射到最小权限集合。拒绝过期、不受信任、已撤销或不在名单内的证书。名单更新先撤销活动租约。证书轮换和吊销策略由站点负责。
2. 首先关闭配置变量的其他写入路径。只有受控代理可写 HMI 与 GW_* 配置通道，其他浏览器只保留查看或独立的客户日志动作。若现场不能隔离直接写入，保持 AgentExclusiveSession、AgentSessionAuthorized、AgentMaintenancePermit 为 FALSE。认证角色控制和独占写通道必须同时生效。不要把 TLS 私钥或允许名单放到 PLC 页面。
3. 用站点受支持的私有通信接口实现 sink。revoke_and_confirm 必须关闭上个操作者的写入通道、清除所有许可与会话号、等待 PLC 至少一个扫描确认撤权，确保旧请求和密码不再可用。未确认必须抛出异常。grant_and_confirm 应把同一租约所有字段一次提交，待 PLC 连续两扫确认会话后才开放写流。任何超时均抛出异常并撤权。传输必须有界超时，不可长时间阻塞撤权处理。
4. 受信任程序从目标 PLC 读取与 AgentNowMs 同源的单调毫秒，禁止传入浏览器声明的时间或身份。创建 ExclusiveWriter(acl, sink, site=True) 适用于 .8，通用工程使用 site=False。仅在独占通道已建立时调用 acquire(已完成验证的服务端 TLS 连接, plc_ms, ttl_ms)。默认 30 秒，最长 300 秒。每个写请求传入由服务器实际接收的同一连接对象。主循环持续调用 tick(plc_ms)，连接断开执行 close(tls)，退出、吊销或通信异常执行 revoke()。通道停止心跳时 PLC 端也会按截止点自动撤权。
5. required_rights 从服务器解析过的操作和目标差异得出所需权限。必须使用固定命令类型、白名单和尺寸校验，不接受任意变量名或客户端自报权限。基础编辑需 maintenance；变更 Broker 需 broker，身份额外需 identity，清空需 clear，重置需 reset。专用模式禁用后三项。submit_and_read 负责在同一租约提交已校验草稿和命令，重新核对所有者、编号、期待代际与业务结果。返回的 owner 和 command_id 必须对应本次请求。禁止在超时后自动重发。
6. 真实启用前，用两个不同客户端抢占同一网关。只能有一个写者，访客和第二连接均应被拒绝。再核对超时、断开、撤销失败、权限越界、持久化失败和重新授权后的重新加载。使用普通账户验证不能直接写 PLC 全局配置标签。尚无隔离通道和实际 PLC 回执时，不得将模板标为现场已验收。

## 可复验边界

在 Python 3.11+ 安装 cryptography 后执行 python test_exclusive_writer.py。测试以临时 CA 和三个客户端证书在本机 socketpair 建立真实双向 TLS，不监听外部端口。并发竞争、证书名单、操作权限和两种到期计时使用实际适配代码。PLC 侧由内存替身提供确认和拒绝。该测试不能证明现场 eHMI、传输驱动或真实持久化已接通。
