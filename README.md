# PLCnext IoT Hub · 原生 ST Agent

![PLCnext IoT Hub](assets/brand/logo-full.svg)

客户请从 [通用工程与依赖安装手册](projects/customer/README.md) 选择 AXC F 2152 双库 2.2.12 或两个型号的单工程。下列历史开发包、现场示例与运行记录不属于客户交付。

## AXC F 2152 日志接入

[双库 2.2.10 开发包](projects/libraries/AXCF2152-2.2.10/README.md)提供默认关闭模拟采集的客户模板。[分钟日志实验](docs/verification/AXCF2152-minute01/README.md)要求写入器主动交接句柄，尚未纳入该发行包。

## AXC F 2152 通用双库 2.2.9

使用同一套 NG_Core 和 NG_HMI 接入采集与配置页面。请按工程起点选择示例。

| 场景 | 操作手册 | 工程 |
| --- | --- | --- |
| 新建工程，HMI 直接显示 Agent | [空工程指南](docs/guide-229/01-空项目接入Agent并启用HMI.html) | [AgentStarter 与两份库](docs/guide-229/AXCF2152-AgentStarter-2.2.9.zip) |
| 保留客户的定时写入程序与首页 | [已有工程指南](docs/guide-229/02-日志工程接入Agent并启用HMI.html) | [日志基线、接入示例与库](projects/libraries/AXCF2152-2.2.9/) |

下载 HTML 后可在浏览器离线阅读。客户样例默认关闭采集和维护。配置网关身份、独占存储、连接参数与权限后再启用。测试机的免登录维护策略仅供开发测试。

[库版本与接入说明](projects/libraries/AXCF2152-2.2.9/README.md) · [可复制的空项目工作单](docs/guide-229/empty/) · [已有工程工作单](docs/guide-229/logger/)

在仓库根目录执行 `python projects/libraries/AXCF2152-2.2.9/verify.py` 检查交付文件与库依赖，执行 `python tools/verify_project_catalog.py` 检查工程目录和手册同步。涉及旧版本对照或现场采样的专项脚本还需要相应的本地归档。MCP 服务单独安装。


跨项目协作入口：[六项目开发分工与全链路联调手册](../PLCnext-Hub-Backend/docs/architecture/six-project-integration-guide.md)。

> **当前主线（2026-10-28）：native-0.8.0已成为唯一正式入口。** 已完成同版本Hub自动授时、真实采集上传、普通断连与整机软件重启恢复、完整30分钟采集；当前boot84/配置19/250GOOD，0.5仅回退。正式文件和hash见[工程入口](projects/README.md)，实证见[发布验证](docs/主线0.8发布与同版本验证-20261028.md)，阶段后续见[MAINLINE/8](docs/三方主线开发与联调计划.md)。P06继续后置，全部阶段尚未完成。



AXC F 2152 的原生 IEC/ST + PLCnext Engineer Web HMI 网关，支持 Modbus TCP 只读采集、MQTT 全量与增量配置、数据组批/业务回执及配置双槽持久化。

- [完整项目说明](docs/NativeGateway-项目说明.md)：架构、字段、HMI 操作、通信协议、构建部署、恢复、实测和运行边界。
- [通信样例与使用顺序](docs/examples/README.txt)
- [可编辑架构图](docs/architecture.mmd)
- [Hub 无感接入对齐方案](docs/Hub-无感接入对齐方案.md)：真实后端行为差异、双管理模式及分阶段验收；含只读 Java 契约审计结果。
- [Hub 接入验收报告](docs/Hub-接入验收-20261023.md)：发布、删点、删设备、周期修改、50×5 入库与真实回执、重启恢复及最终资源指标。

- [双语 HMI 与自动恢复验证](docs/HMI与自动恢复-20261023.md)：新版界面、正确 Logo、配置操作流程、通信中断及系统重启实测。
- [管理模式与维护验收](docs/管理模式与维护-20261023.md)：同一网关标识接管、取消、保留点表、版本冲突、交还 Hub 和 50×5 实际入库；包含心跳滞后的排查结果。
- [PLC 持续校时与恢复](docs/PLC持续校时与恢复-20261023.md)：局域网 NTP、UTC 零偏移、整机重启恢复及 250 点短时验证。
- [Hub 问题交接](docs/Hub入库问题交接-20261023.md)：锁等待、快照查询放大、时间边界、实验补丁与本机运行版本；后续由 Hub 项目处理。
- [PLC 有界采样缓冲与补传方案](docs/PLC有界采样缓冲与补传方案.md)：5 分钟 RAM 缓冲目标、可选文件日志、容量淘汰、乱序回执、补传限速和时序完整性验收。
- [Hub、Python IoT、原生 PLC 协同实施计划](docs/Hub-IoT-PLC协同实施计划.md)：三方责任、报文前缓冲与持久化差异、两份方案优先级和分阶段验收。
- [MQTT 平台授时共同方案](docs/MQTT平台授时方案.md)：公共授时契约、启动及失效门槛、Python Outbox 重试/过期/重启恢复。
- [阶段 0 三方接口与验收定稿](docs/阶段0-三方接口与验收定稿.md)：P0/2 唯一共同规范，含启动门槛、报告网格、历史所有权、缺口计数及黄金样例；只完成设计，未实施。
- [阶段 1 三方实施任务与顺序](docs/阶段1-三方实施任务与顺序.md)：S1-PLAN/2，共同前置、Hub H01～H05 开发范围、Python I01～I06 及原生 P01～P05 分项功能验证已形成；PLC P06 性能未放行，新授时/诊断线上接入、长负载/物理存储及三方整体验收待推进。
- [原生 P01/P02 实现与验证](docs/阶段1-P01-P02实现与验证-20261024.md)：该分项完成时为 72 B 事件、28800 条固定池、512 条不可变入口；Engineer 编译和 AXC F 2152 的 22 项隔离断言通过，当时预算 4030279 B。P03/P04 后续结果见下方报告。
- [原生 P03/P04 实现与验证](docs/阶段1-P03-P04实现与验证-20261024.md)：事件报告选择、双 FIFO、公平组包/发送、冻结摘要和终态 ACK；41 项实机隔离断言通过，完整候选经真实 Hub 确认并释放 2500 条事件，随后恢复原运行工程。该归档预算 4106893 B；后续诊断与性能结果见下方 P05/P06 报告。

- [原生 P05/P06 实现、实机验证与待验项](docs/阶段1-P05-P06开发进度与待验-20261024.md)：本地诊断 16 项及并行流水线 41 项实机断言通过，23 项主机测试通过；完整候选编译 0 错误/0 警告，固定预算 4170829 B。两轮 83500 条/1311 批真实 STORED、本地释放及现有开发库收据/样本核对通过。P06 不放行：释放 57.559 条/秒低于 90，完整任务最大 23.515 ms、超 20 ms 一次；新增 <=1 ms、正常 30 分钟和 SDK 私有堆仍未证明。测试后已恢复原 native-0.5.0/boot34、配置 13/50 台/250 点及相同采样哈希，唯一后端 PID 34208、前端和旧记录器停用状态不变。

正式工程统一使用 `projects/releases/native-0.8.0/NativeGateway.pcwex`；根目录工程已同步为同一字节副本，0.5只作回退，0.7与审计/IEC变体仅保留历史。身份及校验见 [projects/README.md](projects/README.md)。

当前设备运行正式主线 `native-0.8.0`（boot84、配置19），同版本恢复和30分钟持续采集已通过；`native-0.5.0`仅作回退。以 Hub 管理模式为主。设备、点位和周期由 PLCnext-Hub-Backend 原有 IoT 发布接口管理；HMI 保留查看、诊断和 MQTT 维护，可保持同一网关标识手动进入本地维护，默认保留点表。维护期间平台下发返回冲突，本地修改不占用平台版本；交还时恢复平台备份，再在 Hub 重试受阻发布。Hub 和 Python Agent 业务代码无需为本网关增加专用协议分支。分包支持至 64 点并受 12 KB 值区限制，Hub 模式心跳周期为 30 秒。

原 v104 的 8 小时长测已按用户要求提前结束，实际有效观察 38 分 50.6 秒，不能算 8 小时通过。证据及当时 HMI 短暂不可用异常保留在 `tests/soak/segments/20261023-093205-v104-user-ended-101121`；结论见 `tests/soak/STABILITY-RESULTS.txt`。当前 Hub 联调使用独立身份 `NG-HUB-2152-01`，记录器只读，不模拟 STORED。

部署边界：配置使用 v4 双槽文件自动恢复（可迁移旧 v3/v2/v1）；遥测队列仍为 16 批 RAM，未交付断电遥测缓存。供应商库的 Will 消息容量为 80 字节，容纳不了完整 IoT JSON，因此当前离线判定依赖 Hub 心跳超时。此前 PDF 是 v0.2 历史说明，维护版以 Markdown 及 Hub 实测报告为准。

示例使用独立的 `PLC-DEMO-01`，离线校验不会发布任何消息。

## 从仓库开始

先按[统一工程入口](projects/README.md)选择正式0.8或仅用于回退的0.5，运行 `python tools/verify_project_catalog.py` 校验。物理联调通过公开 PLCnext MCP 的导入、冷编译、完整预检、审阅/授权及下载流程执行；本轮已完成0.8下载和同版本验证。使用 Engineer 打开时同样选固定归档文件，依赖 IIoT Library 5.3，见[构建依赖](reference/README.md)。`src/` 为当前主线源码；使用`tools/build_mainline.py`生成新的主线输入，不覆盖已冻结归档；`build_native.py`仅保留历史开发用途。

本仓库包含当前工程、源码、文档、测试程序、点表及精简验收结果。虚拟环境、供应商分发文件、持续日志、数据库和历史备份保留在本机，未上传；文档中原始证据路径指向原工作站。测试依赖及可能影响运行的脚本见 [测试说明](tests/README.md)。历史 PDF 不随仓库分发。

```powershell
python tools/validate_doc_examples.py
```
