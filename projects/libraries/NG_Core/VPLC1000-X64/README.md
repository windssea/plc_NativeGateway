# VPLCNEXT CONTROL 1000 x86 共存源码夹具

`Coexistence.xml` 和两个 `.pou` 目录提供独立客户任务及禁用态 NG_Core 宿主。当前交付为源码，两个 ST 正文已通过 MCP 语法检查。目标工程、客户 HMI 工程页和目标库待匹配 vPLC 工程及工具链后生成。源文件无凭据、Modbus 地址或 broker 地址。

| 程序 | 实例及配置 | 可观察量 |
| --- | --- | --- |
| `CustomerMain` | `CustomerMain1`，周期 10 ms、优先级 0 的独立任务。已有客户工程使用其原任务及绑定。 | `ScanCount` 为总扫描数。`Counter` 按 1–10000 循环。`Temperature` 等于 `20 + Counter MOD 60`。`HighTemperature` 在 65°C 及以上为真。所有变量均为程序内部变量。 |
| `NG_VplcTask` | `NG_VplcTask1`，同 ESM 的独立任务，建议周期 20 ms、优先级 10。 | `GatewayReady`、`GatewayRunning`、`GatewayConnected`、`GatewayTimeValid`、`GatewayState`、`PendingBatches`、`PublishedBatches`、`StoredBatches`。 |

客户 HMI 的既有主页、导航和认证由宿主工程持有。夹具的 `CustomerHome` 页绑定 `CustomerMain1` 的四个只读显示标签，依次显示总扫描数、循环计数、温度及告警状态。三组工程共用这四个标签和同一页面。任务间没有可变共享变量、物理 I/O 或 HMI 控制入口。

`NG-LAB-VPLC1000-01` 是本轮用于区分网关配置、MQTT 会话和文件前缀的拟用身份。现有源码固定 `EnableGateway := FALSE`。启用变体需要选定隔离 broker 和模拟 Modbus 负载，配置对应 Hub 网关身份、测试时基和漂移证据，使用独立的 `/opt/plcnext/custom/NG-LAB-VPLC1000-01` 前缀。首次启用前的静态配置和已配置的数据流必须经过同一候选审阅。

IEC 61131-10 XML 可从此目录重新导出，命令在仓库根目录运行，输出路径使用新文件。

```powershell
python tools/export_ng_core_iec.py projects/libraries/NG_Core/VPLC1000-X64 ./Coexistence.xml --name NG_VPLC1000_Coexistence --pous-only
```

设备身份、库 ABI、MCP 能力边界及验收矩阵见 [vPLC 共存预检](../../../../docs/NG_Core-vPLC共存预检-20261216.md)。
