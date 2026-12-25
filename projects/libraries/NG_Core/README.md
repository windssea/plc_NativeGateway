# PLCnext IoT Hub Agent · NG_Core 1.0 离线开发候选

NG_Core 封装原生 ST Agent 的 MQTT、IoT Hub 逻辑授时、Modbus、配置恢复、业务 ACK、缓存补传和诊断。宿主调用一个周期性 FB。宿主负责客户程序、HMI、凭据、身份和任务调度。库不需要网关页面、HMI 全局变量或 NG_HMI。

- AXCF2152 [用户库](AXCF2152/NG_Core.pcwlx)、[Supplier 工程](AXCF2152/NG_Core_Supplier.pcwex)、[客户样例](AXCF2152/NG_Core_Client.pcwex) 和 [宿主 IEC XML](AXCF2152/NG_Client.xml)
- AXCF1252 [用户库](AXCF1252/NG_Core.pcwlx) 和 [Supplier 工程](AXCF1252/NG_Core_Supplier.pcwex)
- [离线验证记录](evidence/verification.md)

可编辑输入由两部分组成。各型号的原业务工作表取自各自的 `projects/releases/<型号>/native-0.8.8/project.pcwex`，生成器校验 SHA-256。新增接口、启停和本地维护入口位于 [source](source)。仓库根目录 `NativeGateway.pcwex` 是旧 0.8.0 兼容副本。`src/` 与 `tools/build_mainline.py` 对应旧 0.8.1 可编辑入口，本次封装以两型 0.8.8 工作表为协议和配置布局基准。

## 接入

1. 备份客户工程和身份对应的持久化文件。在副本中先重建，确认已有任务、程序与 HMI 的基线。使用 PLCnext Engineer 2026.0.4。对应型号的 `NG_Core.pcwlx` 放在客户项目旁，展开“组件 > 库”，右击内层“库”节点，选择“添加用户库”，让 Engineer 从实际库写入引用信息。供应商 IIoT Library 5.3 由客户从正式渠道取得。测试依赖 SHA-256 为 `aa1f8b047d28c5211bb46da0c5739debe76931108c1cb51831e981399afa4b77`。固件 `PLCnext Controller` 库来自 Engineer。若供应商库参考路径在客户机上变化，使用 Engineer 核对并重定位依赖，再重建并检查签名和版本。
2. 客户原任务和 HMI 保持原所有权。把 [宿主程序](source/NG_Client.pou) 导入为单独的 `NG_Client` 并实例化在 `NG_Cyclic20` 中。同一 ESM 中优先级 10，周期 20 ms。客户样例保留模板的 `Cyclic100/MainInstance`、原周期 100 ms 和优先级 0，以及原 `Home`、`Login` 与 HMI 应用。样例在代码中固定 `Enable:=FALSE`，启动配置为空，便于离线编译。
3. 每个应用只放一个核心实例，保持生命周期内周期调用。配置唯一 `InitialBootstrap.GatewayId`、MQTT 地址和凭据，以及各实例专用的 `StorageStem`，如 `/opt/plcnext/custom/NG-HUB-1252-01`。库将 MQTT Client ID 与 Gateway ID 对齐。1252 使用自身身份及既有 Hub 配置内的真实电表 `.7:502`。2152 的 Mock 与 IoT 虚拟设备继续独立。两个型号的工程、运行库和现场身份各自验收。
4. 开启 `Enable` 后核心读取并校验持久化配置，完成授时启动断言，以原 A/B 文件格式写入新启动计数，随后进入采集和 MQTT。已有文件的身份须与宿主匹配。新安装使用空的独立路径。已有应用迁移需要先备份，再将同一身份的一组槽文件复制到对应的新文件前缀。保留 `-A/-B.bin` 和 `-v2` 至 `-v5` 的命名后缀。配置可从持久化恢复，缓存补传依赖实例 RAM，整机断电会丢失 RAM 中等待业务 ACK 的数据。
5. 配置、命令、读取和将来的 HMI 网桥，应由同一个网关任务拥有。可选 HMI 可从该任务发布只读标量快照。写入由宿主角色和单写者邮箱管理，核心以 `AllowMaintenance`、配置代数和请求 ID 进行第二层检查。当前样例未引入跨任务共享可变区。

### 周期与运行边界

生产基线周期是 20 ms，任务名 `Cyclic100` 与实际周期无关。当前保持两次新连接和两次新读请求的每扫描上限，20 ms 时各为理论 100 次/秒。候选的 50 ms 会降至 40 次/秒，同时降低报告、解析和补传分片推进频率。网关主线有 50 点事件/秒工作负荷，故样例采用 20 ms，优先级仍低于客户任务。实际调度、抢占、客户端扫描抖动、CPU 和高负荷队列水位需要运行测量。825 µs 的内部预算沿用原计算，覆盖被计时的流水线部分。

### 接口

| 接口 | 语义 |
| --- | --- |
| `Enable`、`Ready`、`Running` | 启用门控制采集和 MQTT。首次调用禁用时没有文件或网络 I/O。运行中暂停时继续周期调用，网络和采集关闭，已开始的持久化可结束，缓存保留于实例。恢复复用当前实例状态与原重连、业务 ACK 机制。Ready 表示启动身份已持久化，Connected 和 TimeValid 分别报告连接和授时结果。 |
| `InitialBootstrap`、`StorageStem` | 首次有效启用时锁存配置。已有磁盘配置优先。返回身份不匹配时停止启动。更换网关身份使用独立文件前缀和新实例。 |
| `UseHubTime`、`TimeBasisRef`、`DriftBoundPpm`、`DriftEvidence`、`SystemUtcMs` | 默认 Hub 逻辑授时，时基配置首次启用锁存。宿主可显式提供毫秒 Unix UTC 以使用原 RTC 兼容路径，RTC 路径保留原兼容验证限制。 |
| `CommandId`、`Opcode`、`ExpectedGeneration`、`AllowMaintenance` | 每次冷启动后使用严格递增的非零 ID，参数保持稳定直至 `CommandAckId` 返回。操作 1 提交 `RequestedConfig`，要求本地维护模式且通过原有配置校验。操作 2 切换管理归属，使用 `ManagedRequest` 与 `ClearLocalOnSwitch`。操作 3 提交 `RequestedBroker`，保留网关身份。新的 ID 才能重试 BUSY。协定单写者，ID 去重范围是一次实例启动。 |
| `CommandResult`、`ActiveVersion`、`StorageGeneration`、`Managed` | `APPLIED` 表示已持久化。配置、忙、权限、版本冲突、资源及持久化错误有各自反馈。宿主制作下一次请求时使用最新 `StorageGeneration`。 |
| `StateText`、`StartupFault`、`StorageFault`、`CaptureFault`、`LinkFault` | 单独报告各层故障及状态。队列、业务存储确认和传输完成分别读取 `PendingBatches`、`StoredBatches`、`PublishedBatches`，MQTT 完成量不能作为业务入库量。 |

### 回退

停止调用该网关前先用启停入口关闭通信，继续运行宿主任务直至存储写入结束。在离线副本撤下 `NG_Client` 程序实例、独立任务与库引用，重建并与基线核对。若恢复生产旧网关，使用同型号原工程和同身份的持久化备份，避免两个网关同时占用同一 MQTT 身份或文件。现场操作按发布管理流程单独审批和验收。

## 重建

在仓库根目录执行以下命令，输出目录必须是新路径。重建 1252 时，同时将型号参数和 Supplier 骨架路径改为 `AXCF1252`。

```powershell
python tools/build_ng_core.py AXCF2152 .\ng-core-build `
  --supplier-base projects/libraries/NG_Core/AXCF2152/NG_Core_Supplier.pcwex `
  --vendor-library "$env:USERPROFILE\Documents\PLCnext Engineer\Libraries\IIoT_Library.pcwlx"
python tools/export_ng_core_iec.py projects/libraries/NG_Core/source .\ng-core-build\NG_Client.xml --name NG_Core_Client
```

生成物 `iec/` 为完整 IEC 工作表。MCP 导入 `compile-carrier.pcwex` 后调用 `project_release_prepare_dev`，再冷编译其返回的工程。载体用于独立验证 ST 类型和型号编译后端，里面的网关调用固定禁用。它保留了原工程的辅助 HMI 工作表以满足原工程模型，真实用户库由无设备、无 HMI 的 Supplier 工程发布。Supplier 中使用 Engineer 的原生工作表结构，IEC 61131-10 可以导入独立宿主程序。完整核心 XML 的导入在本机返回 `MSG_PRG0114`，因此用于源交换检查。

打开生成的 `NG_Core_Supplier.pcwex`，用“项目 > 重建”，再用“文件 > 作为库发布”，仅选择 IEC 类别，写至一个新的 `NG_Core.pcwlx`。重建脚本从 Supplier 保留 Engineer 目录和工作表元数据，IEC 实现仍取所选型号的冻结版本及源文件。保存归档和 SHA-256，更新候选需要重新生成分析和构建收据。样例重建时从 [零库基线](fixtures/CustomerBaseline.pcwex) 建立副本，引用实际库，导入宿主 XML，再在 Engineer 分配新任务。若选用脚本，可将 Engineer 已保存的单任务宿主传入 `tools/build_ng_core_client.py` 生成双任务副本，再在 Engineer 保存、关闭、重开和重建。
