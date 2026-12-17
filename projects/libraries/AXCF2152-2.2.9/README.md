# NG_Core 与 NG_HMI 2.2.9 接入手册

适用于 AXCF2152 和 PLCnext Engineer 2026.0。核心接口 22，桥接接口 21。运行心跳应为 native-0.8.9-dev.165feb3a5fb2b4f6。两种启动方式使用同一个 NG_Core 实例类型。现场身份、Broker 和存储选择均由宿主传入。

## 先验证文件

在解压目录运行以下命令。第二条使用支持 dual229 的 PLCnext Project MCP 源码和配套 Python 环境。输出目录须为新路径。

~~~powershell
python verify.py
python verify.py --mcp D:/work/code/PLCnext-Engineer-mcp-ng229 --output D:/PLCnext-MCP-Workspace/customer-reproduction-229
~~~

第一条检查交付文件摘要、双库引用、内层依赖及心跳。第二条从 NativeLogger.pcwex 导入，按 ReferenceSeed 和 PageSource 合并、重复验证、换目录并冷编译，比较随包 CustomerHost.pcwex。自动接入仅接受已核验的基线。客户项目结构有差异时，先按下节在副本内手工合并。

## 在客户工程中接入

1. 先保全原项目、在跑版本及回退包。独立重建原工程，记录任务、看门狗、客户页面、HMI 权限、目录与文件所有权。使用本包 CustomerHost 对照接入顺序。它是默认关闭的样例，禁止直接下载到客户设备。
2. 在副本同目录放 NG_Core.pcwlx、NG_HMI.pcwlx。组件 → 库 → 添加用户库，同时选中两库。检查 NG_HMI 引用相邻 NG_Core。核对 PLCnext Controller 和 IIoT_Library 已安装且版本一致。遇到重复库 ID 时先关闭工程，在全新 Engineer 进程仅打开一份副本，检查引用路径和签名。
3. 从 CustomerHost 导入 Gateway 页面及其标签和页面资源。保留客户 Home 和 Main，合并 Main 中的声明、单实例调用和状态显示。在首页设置显眼的“Agent 配置”入口，Gateway 提供返回首页动作。NG_GatewayPanel 的六个参数依次绑定 HMI、GW_Nav、GW_SaveDevice、GW_RemoveDevice、GW_SavePoint、GW_RemovePoint。导航参数同时携带编辑动作，不能用单个页面权限代替 PLC 端命令检查。
4. 同一周期只调用一个核心实例。每扫传 FileTurnGranted := NOT Logger.Busy，随后向客户日志传 FileTurnGranted := NOT AgentCore.FileTurnBusy。保持客户目录草稿与提交动作，检查十秒日志的序号、UTC 质量、漏记与文件错误。不要用 Logger.Busy 跳过核心扫描。
5. 在副本保存、关闭、换目录、重开和重建。核对库版本、库 ID、签名、SHA-256、页面和标签权限。新源码须重新 prepare_dev、冷编译、生成、绑定和预检，禁止直接复用现场授权。

## 初始参数和迁移

- 新建时设 RequireExistingStore 为 FALSE，MinimumStoredVersion 为 0，StorageStem 为 /opt/plcnext/custom/ 后接独立合法 ID。使用未占用的文件名前缀。初始化 InitialBootstrap 的 GatewayId、BrokerUri、ClientId 和 UTC 偏移。ClientId 与网关 ID 一致。校验时间源、时基与漂移证据后才启用 AgentEnable。
- 迁移原生存储时设 RequireExistingStore 为 TRUE，StorageStem 为 /opt/plcnext/NativeGateway，MinimumStoredVersion 为已独立核实的非零版本下限。存储须有有效代际，网关身份和 Broker 地址应与宿主一致。检查 StartupFault、StateText、StorageFault、StoreNeedsMigration。出现 EXISTING_CONFIG_NOT_VERIFIED 时先查原盘及备份，禁止切换为新建覆盖。迁移模式拒绝重置和身份变更。
- 快照必须在同一有效读窗核对启动号、活动和持久版本、消息 ID、采集开关、设备数和点数。SnapshotDrainValid 还要求存储、采集、代际与消息一致。另核对停采状态、PendingBatches、两次稳定水位和同一启动的全部 Hub 收据。断电和切换可能损失内存数据。

## 管理与连接

客户模板默认关闭维护。由宿主提供授权、独占会话、会话 ID 和过期时间，按需开放维护与 Broker 权限。不得把这些许可直接映射到可写标签。用户名和密码输入已从面板移除。首次凭据和受控变更由受保护的宿主参数提供，同身份密码留空沿用原值。禁止在截图或日志中记录密钥。

在本地管理下先保留现值和平台备份，再编辑设备和点位，保存草稿并应用。检查回执、持久代际、刷新读回及实际采集。交还 Hub 前先恢复本轮修改并保存证据，交还会恢复平台备份，舍弃本地维护副本。等待新心跳与 config/get，核对绑定和基准后再预览下发。APPLIED 表示配置生效，STORED 表示数据入库，两者应分别核对。

免登录测试宿主的 LocalTestEnabled 只用于授权开发测试。它限制既有设备和点位的编辑，锁定设备端点、网关身份及 Broker 地址，仅允许同地址保存 UTC 偏移和保留配置的管理切换，禁止重置和清空。匿名访问者在该测试网络内仍能触发获准操作，生产接入不得沿用该开关。

## 文件竞争和排空核对

核心的 FileBusy 覆盖完整存储事务，仍用于阻止重入及显示保存进度。客户文件互锁单独使用 FileTurnBusy。先调用核心并传入 NOT Logger.Busy，再调用 Logger 并传入 NOT AgentCore.FileTurnBusy。文件打开前预留，直至关闭扫描结束。摘要和复制期间允许日志单独使用文件。不要把 FileTurnBusy 当作保存完成，仍须核对持久代际、消息和回执。Logger 保留一个待写槽，若真实文件操作长期阻塞仍可能出现 WAITING_FILE_TURN。请同时记录序号、原采样时间、LastMissedSequence、LastMissedReason、MissedSamples 和 LastFileError。

SnapshotRestartLossUnknown 单独表示历史重启的不确定性。SnapshotBootAccountingComplete 表示当前启动的事件记账状态，已发生的记账异常保持到下次启动。SnapshotDrainValid 是核验前提，不能单独证明排空。还需暂停采集，在同一启动号分别核实入口、归属、ACK 和待发为零，确认序号、采样代际和各损失水位在两次完整读窗及末次复读间稳定，按同一启动核对 Hub 全段持久收据。保留历史风险说明。

## 同版本实测记录

两份库在客户样例和 20 ms 测试宿主中的原生重建输入摘要见 evidence/native-inputs.json。两者入口、权限、周期和启动参数有区别。客户交付只附默认关闭的接入样例。现场切换的是含外部库的编译包，设备不直接运行 pcwlx 文件。核验链包括两侧库 SHA-256、原生 CRC、MCP 冻结绑定、实机 53 文件读回与运行心跳。

- [免登录首页](evidence/home-small.png) 中点顶部“Agent 配置”，打开 [设备与点位](evidence/panel.png)。进入“管理与维护”，选择保留点表并进入维护。
- [本地编辑后刷新](evidence/reopened.png) 可见设备名、点名和 4000 ms 轮询已保存。本次恢复到原名和 5000 ms，再在 [连接设置](evidence/advanced.png) 中同地址验证 UTC 偏移 0 → 1 → 0。用户名及密码无动态绑定。
- 确认无须保留的本地改动后交还 Hub。只变更网关批次间隔，1000 → 1200 → 1000 ms。最终 [平台管理状态](evidence/hub55.png) 对应 v55，三点最新质量 GOOD。切换过程有 UNKNOWN 及 LoRa 超时。测试窗口内序号 5 至 79 的 75 条日志状态覆盖 74 个十秒间隔，漏记和文件错误均为 0。该记录不证明掉电恢复、长期无丢失或磁盘逐字节内容。
