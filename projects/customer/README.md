# PLCnext IoT Hub Agent 接入手册

![PLCnext IoT Hub](../../assets/brand/logo-full.svg)

此手册用于在 PLCnext Engineer 中配置原生 ST Agent、NG_Core 和 NG_HMI。

## 选择入口

- AXC F 1252 双库使用 [2.2.12 CustomerHost](AXCF1252-2.2.12/CustomerHost.pcwex)。仅使用同目录两份原生库。按真实电表资料配置地址、站号和寄存器。不要接模拟负载。
- AXC F 2152 的仓库示例使用 [2.2.12 CustomerHost](AXCF2152-2.2.12/CustomerHost.pcwex) 和同目录的 NG_Core、NG_HMI。两份 Supplier 工程仅供维护者重新发行，不下载到控制器。使用独立签发的 2.2.15 时，按[版本与部署范围](#版本与部署范围)核对整套文件。

- AXC F 1252 单工程使用 [Customer.pcwex](standalone/AXCF1252/Customer.pcwex)，保留 HMI 和认证设置。按实际电表资料配置 Modbus TCP 参数，不提供模拟电表。
- AXC F 2152 单工程使用 [Customer.pcwex](standalone/AXCF2152/Customer.pcwex)。两个单工程分别源于 1252 工程模板和 2152 根目录兼容工程，功能水平不同于双库。
- 历史版本、现场发布记录、2.2.9 示例及 2.2.10 开发验证包均不属于此目录。不要用旧库替代客户库。

## 安装依赖

验证环境为 PLCnext Engineer 2026.0。先安装对应控制器的设备描述和系统库。在 Engineer 库目录安装合法取得的 IIoT_Library。同一库只安装一份。重开工程后检查消息窗口，发现 LIB0007 或 MQTT 类型无效时停止构建。许可库未随包分发。

| 文件 | 来源 | 验证用 SHA-256 |
|---|---|---|
| PLCnext Controller.pcwlx | Engineer 系统库 | 6871db126a070a324c427cafefa5c7c88d2d12ff00c6049d346ec543d304079d |
| IIoT_Library.pcwlx | Phoenix Contact 授权库 | aa1f8b047d28c5211bb46da0c5739debe76931108c1cb51831e981399afa4b77 |

## 单工程配置与验证

先执行 python standalone/verify.py 校验原始文件。复制对应型号目录后再编辑。工程网络中的文档示例网段只作占位，须重新配置控制器、子网及连接目标。不要在已有现场配置的设备上试运行，持久化配置可能恢复旧连接。

首次配置通过受控 HMI 的代理设置录入唯一网关 ID、客户端 ID、代理 URI 和认证信息，保存并核对持久化结果。三个连接字段为空时 MQTT 和电表调用均禁止启用。设备与点位须逐项配置并确认后启用。不要将实际凭据写进工程。时间响应检查中的 CHECK-ID 只用于离线断言。

两个单工程均已从新目录经 MCP 导入并冷编译，各 66 个 POU。无现场身份的源码使用离线输入哈希标识，标准发布登记要求匹配目标设备，因此未登记、打包或下载。客户部署前仍须绑定独立设备身份、复核访问权限和证书、重新构建、完成发布预检及现场验收。

## 双库 2.2.12 接入

1. 在原始目录运行 python -B verify.py，核对 12 个归档的 SHA-256、依赖、签名引用和禁用开关。测试匹配发行文件中的签名字段，不替代厂商签章验证。
2. 关闭 Engineer。把 CustomerHost.pcwex、NG_Core.pcwlx、NG_HMI.pcwlx 放入已安装 IIoT_Library.pcwlx 的同一个 Engineer 用户库目录（LibrariesPath）。如有同名旧库先单独备份，避免混用。通过“文件 → 打开项目”打开 CustomerHost。2152 在该布局实测 0 错误、0 警告。将依赖拆到不同目录可能导致 LIB0007，多放一份许可库或同时加载不同路径的同 ID 库可能导致 LIB0004。先关闭工程、统一目录和版本，再重开。
3. 在 Main 中为 AgentInitial 配置 GatewayId、ClientId、BrokerUri 和授权信息，按客户存储策略配置 AgentStorageStem。核对配置有效后才置 AgentEnable。LogEnabled 默认关闭，LogSimEnable 为 FALSE，三类模拟日志文件名为空。保持每扫调用一次 AgentCore，普通写入器与核心互锁。默认不授予维护或重置权限。不要把供应工程或历史 host-source 当作客户入口。
4. 核心接口 22，桥接接口 21。2152 内嵌版本 native-0.8.10-dev.6b5708045a0abf9c，1252 为 native-0.8.10-dev.be67a36670d6fd0a。sim02 字符串用于日志协议兼容，模板不启用模拟采集。签章库的 ReleaseMixedData.LibraryName 记录原生发行输出位置，Engineer 会自动写入绝对路径，客户无需创建该目录。工程内 XSD 的 file URI 是厂商 XML 架构注释，不用于引用库。所有实际 HintPath 均使用库变量或同目录文件名。

## 2152 慢链路与十秒日志共存

### 版本与部署范围

| 版本或用途 | 选择与核对 |
|---|---|
| 仓库内 2.2.12 | 本目录的客户工程、双库和校验清单保留原版内容，未包含下述接收修正。 |
| 独立签发的 2.2.15 | 使用单独交付的 `AXCF2152-2.2.15.zip`。解压后在含 `SHA256SUMS.txt` 的目录运行 `python -B verify.py`，按随包的《接入与验证》使用同版 CustomerHost、NG_Core 和 NG_HMI。通用示例默认关闭采集，勿与 2.2.12 混用。 |
| 2152 测试机部署 | 已部署包含 2.2.15 双库、HMI、十秒日志和三路写入互锁的独立共存宿主，完整包 53 项回读一致。宿主 BuildMarker 为 `native-0.8.11-dev.aba5d5ada01c40aa`，核心心跳为 `native-0.8.11-dev.3f6da96cdc7dbe0a`。现场仍记录到通信异常，运行日志分卷也有容量限制。 |

### 慢链路核对

适用于通过串口网关或 LoRa 透传的 Modbus TCP 只读设备。先记录宿主 BuildMarker、核心心跳 agentVersion、启动标识、活动配置版本和两份库的哈希。不同宿主可以共用同一核心心跳。

1. 按设备资料逐项核对站号、功能码、零基地址、数据类型与字节序。例如输入寄存器偏移 0 的 float32 ABCD 用功能码 04 连读两个寄存器。确认有无其他设备共用同一转换器。保留原有超时、重试、报告策略和告警阈值。
2. 采集按固定周期推进。连接超时与单次请求超时分开计算。接收超时后，未超过重试上限且连接仍活动时，核心在原连接上换事务号重试。2.2.15 按 MBAP 长度拼帧，保留跨重试的半帧，只丢弃同一连接中已登记超时事务的迟到响应。断开后清空记录。旧值不能补作本轮读数。
3. 排查时对照采样时间、Hub 接收时间和已有诊断中的请求事务号、返回事务号、功能码、异常码及分段顺序。正常入库的 BAD_TIMEOUT 仍表示读取失败。BAD_PROTOCOL 也可能来自设备异常响应。仅凭这两个质量码不能判断无线丢包。不要为排障额外轮询现场设备。
4. 在隔离环境运行 `python -B tools/test_ng_modbus_stream.py` 和 `python -B tests/test_ng_modbus_slow_link.py`。分别验证跨周期迟到、半帧、粘帧、真实无响应和异常响应。保持每扫调用 AgentCore 一次、日志句柄互锁和宿主十秒写入周期。验收时单独核对日志序号、时间差、漏采及文件错误。

### 维护者离线构建下一版 2152 通用双库

在工程仓库根目录运行以下 PowerShell，按提示输入 MCP 仓库目录和许可库文件的绝对路径。输出目录由工具新建。每条命令须成功才继续。此流程生成新的签发输入，不覆盖独立发行件。

```powershell
$mcp = Read-Host 'PLCnext-Engineer-mcp 仓库目录'
$python = Join-Path $mcp '.venv/Scripts/python.exe'
$vendor = Read-Host 'IIoT_Library.pcwlx 文件路径'
$out = Join-Path $env:TEMP ('AXCF2152-Core-' + [guid]::NewGuid().ToString('N'))
& $python -B tools/ng_supplier_mcp.py $mcp $out $vendor sim02-stream AXCF2152
& $python -B tools/verify_ng_stream.py $out
& $python -B tools/test_verify_ng_stream.py $out
& $python -B tools/test_ng_modbus_stream.py
& $python -B tools/test_ng_writer_stall.py
& $python -B tests/test_ng_modbus_slow_link.py
& $python -B tools/test_verify_ng_guide.py
& $python -B tools/verify_project_catalog.py
& $python -B projects/customer/verify.py
```

- `sim02-stream` 以 2152 客户供应工程 2.2.12 为基准，接入 `src/NG_Modbus.st`。网关标识和日志主题取自宿主配置，日志客户端 ID 使用配置的 ClientId 加 `-log`。切换旧宿主前核对客户端 ID 的唯一性、长度和代理权限。保留原日志互锁、签章库与客户模板的禁用默认值。不要用旧开发模式 `sim02` 替代此入口。
- 也可在 `tools/customer_stage_mcp.py` 扩展调用 `project_customer_pair(component="Core", model="2152", stream_revision=True, folder=新目录, vendor_path=许可库绝对路径)`。两入口使用同一生成器。保留原始 `NG_Core_Supplier.pcwex` 供比对。用 MCP 导入 `compile-carrier.pcwex`，按发布流程核对身份。该载体故意留空网关、关闭采集，只作离线语法和冷编译检查。不能补填现场身份来通过登记。若持有冻结的共存宿主目录，可给 `verify_ng_stream.py` 追加 `--coexist 目录`，目录须有 `project.pcwex` 和原配两份库。
- 预检比对供应工程、编译载体、旧库引用及宿主调用。结果中的 `new_pair_verified=false` 和 `controller_verified=false` 表示尚未验证新签章组合与现场。取得发行授权后，从隔离副本发行新版本 NG_Core，将原生输出放到同一输出目录。再用上述 `project_customer_pair` 保持同一目录、型号和 `stream_revision=True`，依次准备 Panel、发行匹配的 NG_HMI、准备 Host。后两步会核对新核心工作表和面板依赖。签名字段一致性检查不能代替厂商签章验证。
- 共存工程须在独立宿主副本上同步更新两库引用、AgentVersion、启动配置和日志写入器接线，保留原 HMI 导航与权限。按 [MCP 发布流程](../../docs/PLC发布管理与MCP流程.md) 冻结新宿主、构建、绑定并验收。供应工程、禁用载体、客户示例和单工程回归包均不能替代共存宿主。

## 1252 资源与验收

1252 使用 AXCF1252-2026-v1 配置，单 ESM1，CPU 亲和掩码为 1。MainInstance 运行于 Cyclic100，名称沿用模板，实际周期 20 ms，看门狗 500 ms。保留 HMI 和 AccessRights=2，部署时须核对认证协议 2。不可套用 2152 的第二个 ESM、库或设备身份。首次启动前核查持久化目录，未配置时保持 AgentEnable、LogEnabled 关闭。启用前在隔离环境测量任务最坏执行时间、内存余量和存储写入负载，并验证 HMI 登录、网关身份及电表实读。

两个型号使用同名文件，切换前关闭 Engineer 并分离库目录。1252 的 HMI 发行元数据保留 Engineer 写入的构建位置，实际 Core 引用仅为 NG_Core.pcwlx。发行 HMI 时将输出与 Core 放在同一目录，否则 Engineer 可能生成跨目录引用。

## 维护与复验

新版 Agent HMI 使用 [同源 SVG 与配色](../../assets/brand/)，原生 Engineer 图像槽使用独立图标的透明 PNG。通用面板随下一版 NG_HMI 发行，已有客户首页仍由宿主管理。此页链接的 2.2.12 双库和兼容单工程对应各自原始发行版本。

## 品牌面板的开发复验

1. 在独立目录保存可编辑供应工程和同型号的 `NG_Core.pcwlx`。用 PLCnext Engineer 选择“文件 → 作为库发布”，勾选“编程”和“HMI”后发行 NG_HMI。保留 Engineer 写回发行身份的供应工程、原生库、库 ID、签章、文件哈希和 Core 依赖，供后续维护。
2. 从现场宿主的冻结文件建立隔离副本。将宿主、配套的 NG_Core 和新版 NG_HMI 放在同一目录，再用单实例 Engineer 对 NG_HMI 执行“替换库”。保存后复核宿主对两份库的实际引用、任务、日志程序及 HMI 导航。2.2.12 客户工程继续按本页的对应型号和依赖组合安装。
3. 在嵌入新版通用面板的 1280 像素宽宿主中，将 `OpenHome` 放在 Agent 页头的专用留白区。坐标为 X=370、Y=13，宽 108、高 36。沿用原点击返回动作，按钮显示“返回 / Back”。此区域位于产品全称与版本号之间、副标题上方。其他布局尺寸需分别检查返回按钮与中英文标题、副标题、版本号和语言切换控件的边界。
4. 按 [MCP 发布流程](../../docs/PLC发布管理与MCP流程.md) 冻结 dev 工程。使用冻结工程及同目录库生成独立的 Engineer HMI 组件和构建记录，再由 MCP 冷编译、检查组件、生成并绑定 PCWE。实机刷新后，切换中文和英文，进入设备与点位、连接设置、使用说明、管理与维护各页，点击“返回 / Back”确认回到客户首页。检查英文状态卡的 `Config version`（活动配置版本）和 `Pending batches`（待入库确认批数）是否完整显示。核对 Logo 比例、完整名称、校时后的十秒日志、既有配置与点位，以及 Hub 心跳和入库。

## 客户包重建与跨目录复验

在安装 plcnext_mcp 的 Python 环境运行 tools/customer_stage_mcp.py 可重建离线单工程及未绑定的中间文件。双库通过该扩展的 project_customer_pair 传入 model="1252" 或 model="2152"，依次生成 Core、Panel 和 Host，每一步都使用同一空起始目录。生成 Core 后在 Engineer 以 IEC 发行 NG_Core，生成 Panel 后以 IEC 和 HMI 发行 NG_HMI，再生成 Host。重发必须用新版本并重新测量标识、哈希、签名，不得改写已签库。

跨目录复验时，将 PLCNEXT_LIBRARIES_DIRECTORY 设置为许可库所在绝对目录，配置 MCP 工作区与 Engineer 安装目录，再运行 python tools/customer_compile_mcp.py <客户工程路径>。扩展仅在该进程内为 2.2.12 按型号匹配两组精确库指纹，并校验控制器与库 ID 组合，原版 MCP 未登记时会拒绝。本次 1252 换目录冷编译镜像 SHA-256 为 fcae7adfa9f1ee714fa15e987408cadc10790027d0c5eadf2c055eafb4d90e03，2152 回归冷编译也通过。镜像哈希仅记录本次构建。冷编译只验证离线工程，未验证 PLC 运行或现场业务。
