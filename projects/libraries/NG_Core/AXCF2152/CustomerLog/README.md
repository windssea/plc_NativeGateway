# AXC F 2152 客户日志共存样例

本目录提供客户日志功能块、单任务共存入口和只读 HMI 状态类型。示例程序默认禁用文件写入，集成候选按项目配置启用。独立日志调用可将 `VerifiedUtcMs` 保持为 `0`。

## 日志和时间

独立客户任务周期为 10 ms，共存入口使用 20 ms 的 `Cyclic100`。日志启用时以单调时钟建立首个 10 秒截止点，此后按原截止点每次推进 10 秒。扫描跨过多个截止点时只处理最新节拍，先前节拍计为 `DEADLINE_SKIPPED`，并保留原调度相位。集成入口每扫描读取 NG_Core 本扫描有效的 Hub UTC 毫秒。有效 UTC 用于带 `Z` 的时间戳和同日的 `CustomerLog-YYYY-MM-DD.log`。时间失效时使用 `mono_ms` 和 `UNSYNCED` 写入 `CustomerLog-unsynced.log`。两种模式都保留会话号和递增序号，排队后固定该行的时间、质量和目标文件。[PLCnext 单调时钟](https://engineer.plcnext.help/2025.6_en/GET_MICROSECONDS.htm) · [PLCnext 日期加法](https://engineer.plcnext.help/latest/ADD_LDT_LTIME.htm)

写入按打开、定位末尾、查询长度、编码、写入、关闭推进，一次只持有一个日志句柄。每文件限额为 1 MiB，按最大行长保留余量。8 MiB 是跨两个目录的累计追加预算，发出请求前扣除当行空间。`RETAIN` 保存目录选择、会话编号和累计预约字节。写入结果不明确或关闭失败时，锁住后续写入。`MissedSamples` 累计漏记，`LastMissedSequence`、`LastMissedReason`、`LastMissedError` 保存当前会话最近漏记序号及其原因。随后成功追加只更新文件操作状态，保留最近漏记诊断。跨版本 RETAIN、真实文件权限和长期空间占用另行核验。[文件定位](https://engineer.plcnext.help/2024.6_en/FILE_SEEK.htm) · [文件长度](https://engineer.plcnext.help/2025.0_en/FILE_TELL.htm)

默认目录为 `/opt/plcnext/custom`，备用目录为事先准备和验证的 `/opt/plcnext/custom/customer-log`。仅允许双方核对过的这两个完整路径，保留 `CustomerLog-` 专用文件名，并与 NG_Core A/B 持久化文件区分。保存目录时先打开目标当日文件、检查长度并关闭，成功后才提交 `RETAIN` 选择。打开测试可能在目标目录产生空文件。非法路径、打开失败或空间不足继续使用原生效目录。

## 客户 HMI

| 控件 | 标签 | 行为 |
| --- | --- | --- |
| 日志目录输入 | `DirectoryDraft` | 维护角色编辑，显示时保留用户正在编辑的草稿。 |
| 保存目录 | `DirectoryAction` | HMI 写入 1。上一请求已确认后，PLC 读取草稿、递增内部请求号并清零命令。 |
| 恢复默认 | `DirectoryAction` | HMI 写入 2。程序用同样的流程校验默认目录。 |
| 请求确认 | `CustomerStatus.LogStatusSummary` | 显示最近的目录请求结果。`APPLIED` 表示生效目录和保留值已更新。冷启动的 RETAIN 恢复另验。 |
| 状态区 | `CustomerStatus.ActiveDirectory`、`CustomerStatus.LastWriteSummary`、`CustomerStatus.LogStatusSummary` | 实际 DataList 声明为只读。显示当前目录、最近成功写入时间和质量、序号、操作结果、错误码及漏记。 |

客户 `CustomerLogHome` 为启动页，与 `NG_Status` 双向导航。数采页显示运行、连接、授时、队列和业务 STORED 摘要。集成权限版使用 PLCnext 用户管理并保留 Login。目录草稿与目录命令是应用的两个 PLC 可写标签，只有获写权限的登录用户可修改。完整 `NG_HMI` 交付沿用双库验证规则。[HMI 接线](https://engineer.plcnext.help/2026.0_LTS_en/HMI_Quickstart.htm) · [HMI 角色](https://engineer.plcnext.help/2026.0_LTS_en/HMI_Security_PLCnext_UserRoles.htm)

现场比较使用同一日志程序、同一 HMI 与同一计时窗，分别检验独立日志、挂库禁用及串行启用。`CoexistenceMain` 使用单一任务串行调用日志和 NG_Core。日志持有文件操作时暂停网关调用，网关持有文件句柄时日志最多等待一条记录。日志可在网关逻辑时钟不可用时继续计时。真实控制器上的跨日记录、目录保留、文件权限和隔离补传仍待验。

## 已完成验证

可信 UTC 与固定截止点修订 `native-0.8.9-dev.2efc3ca952a54f55` 已通过 MCP 冷编译、48 文件封包、发布绑定和离线审阅。冻结源码在离线时间和文件替身中通过两小时 720 槽、扫描抖动、超期计数、UTC 校正、跨日与追加用例。现场运行版本仍为 `native-0.8.9-dev.d0c2ba51c3153b3f`。[现场取证、交付路径和阻塞](../../../../../docs/NG_Core-AXCF2152共存预检与客户日志-20261216.md)
