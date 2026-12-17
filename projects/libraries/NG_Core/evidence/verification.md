# NG_Core 离线验证记录

验证日期为 2026-12-16。PLCnext MCP 使用 0.6.15 与本机 Engineer 2026.0.4（9.0.373.0）。未连接控制器、下载、启停或推送。

| 检查 | 观察 |
| --- | --- |
| AXCF2152 0.8.8 冻结原工程 | MCP 冷编译通过，项目哈希 `1f8bf97af809fa4b03fa65a08796512df475eba2f17e16e962d120ac5ab516fb`，job `675c02a06c864829b2f23cdd097f8b3a`。 |
| AXCF1252 0.8.8 冻结原工程 | MCP 冷编译通过，项目哈希 `2a8e39fd179f494cf60f2da6099716aab2a55623d8ff3f26cc17c1093a96c2bf`，job `004aa77bdb6442679e35d4302fbf2c9f`。 |
| AXCF2152 NG_Core 载体 | 经 `project_release_prepare_dev` 生成 `native-0.8.9-dev.9f740af9f7da750e` 后冷编译通过。MCP 项目 `0e67dffd83c74e7dbbb2f0ed1bc38040`，job `64ff73bd377e43a589965f5e0f293b69`，armthumb2。库心跳源版本是 `native-0.8.9-dev.25a646ff54a79b6a`。 |
| AXCF1252 NG_Core 载体 | 经 `project_release_prepare_dev` 生成 `native-0.8.9-dev.9fd3013c17c64b6a` 后冷编译通过。MCP 项目 `66f150e3ef2f46768350a3721215eaeb`，job `d8d7615a31cc45da9633b7f55662c31b`，aarch64。库心跳源版本是 `native-0.8.9-dev.30830184d3ea4e0e`。 |
| 用户库发布 | 两个无设备 Supplier 工程均由 Engineer 打开、重建，并用“作为库发布”生成真实的 `.pcwlx`。重建各 0 错误、63 警告，界面所示警告包括无宿主任务时的未使用 POU（SEM2004/SEM2005）。库各有 62 个 ST 正文，逐一核对与生成 IEC 源一致。数据类型和变量声明也一致，归档中的格式变化是 Engineer 的注释、布局及同类型字面量重写。两包均无 Main 或 HMI 工件。两库 ID 分别是 `6bcdac53-f073-4bdd-a46c-bddd459e205c`（2152）和 `ffdbc8b4-7976-43e0-834c-4459c8d20e84`（1252）。[1252 Supplier 构建](supplier-1252-build.png) |
| 2152 样例零库基线 | Engineer 离线重建 0 错误、0 警告。基线为此前独立实验的厂商 HMI 样例。现有数据不能代表现场客户应用。 |
| 2152 样例集成 | 先验证撤下外部库时报 `SEM1013`、`SEM1041`，共 5 个预期错误。通过 Engineer “添加用户库”重新加入实际 `NG_Core.pcwlx`，归档写入相对路径、LibraryId 和库签名。最终工程本地 POU 只有原 Main 和新增 NG_Client。原 Main 和全部 HMI 应用成员逐字节等于零库基线。 |
| 2152 样例保存往返 | 保存重建、关闭重开重建、复制进交付目录后重建均为 `MSG_GEN0024`，0 错误、0 警告。重开前后工程哈希均为 `aace1b6a2e78ea23afa64d182aaa7f4cdb95e8a3eb2ca746f7d30d80e72efad1`。[重开前](native-build-before-reopen.png) [重开后](native-build-after-reopen.png) [交付目录](relocated-client-build.png) |
| 2152 源任务复核 | MCP 项目 `b58c2c95b5f841ccbc376c6b648f9ad0` 读到原 `Cyclic100/MainInstance`（100 ms、优先级 0）和 `NG_Cyclic20/NG_Client1`（20 ms、优先级 10）。MCP 冷编译保留原厂商 Main 的样例时遇到图形工作表边界，最终客户样例的构建来自 Engineer。 |
| 已有业务离线回归 | `test_ng_modbus_slow_link.py` 8 项与 `test_dual_target_2152_1252_scale.py` 6 项通过。覆盖既有 Modbus 合并、失败退回、延时处理和两型工程尺度。两型原工程冻结哈希保持一致。 |
| 运行边界 | 本机安装登记仅核实了 Engineer，未确认符合两型号的标准本机仿真目标、镜像和许可。没有运行 IEC 核心实例，未验收时钟收敛、MQTT 重连、业务 ACK、补传、启动恢复、现场 HMI 或运行抖动。1252 已验收库归档和 ST 冷编译，尚无 1252 客户宿主往返记录。 |

MCP 冷编译报告位于 `D:\PLCnext-MCP-Workspace\<项目ID>\builds\<job>`。载体使用项目级 dev 登记验证 IEC 源，未生成或登记控制器 PCWE 包。用户库的心跳版本由对应核心输入计算。

## 交付 SHA-256

| 文件 | SHA-256 |
| --- | --- |
| AXCF2152/NG_Core.pcwlx | `8ef71eb02a42dd07311359bbaa5ba24dbfb0afa2794ed8081e966f340742e19e` |
| AXCF2152/NG_Core_Supplier.pcwex | `520728c5baef5fa116b470a7028b6fc603e21d549c9b2373c193746aea0178f9` |
| AXCF2152/NG_Core_Client.pcwex | `aace1b6a2e78ea23afa64d182aaa7f4cdb95e8a3eb2ca746f7d30d80e72efad1` |
| AXCF1252/NG_Core.pcwlx | `296f99b8c7e1d3c193fbd94400a79958b203e626eca341867e293922a29f058a` |
| AXCF1252/NG_Core_Supplier.pcwex | `a4ad012f698eba5f159463b1e9f87d2ce6263631b129372ef61acaac8ae653b4` |
| fixtures/CustomerBaseline.pcwex | `286f61aad65440719692a4b2b3e3ee491a3a72d24af885584b987fee5dc9b3b0` |
