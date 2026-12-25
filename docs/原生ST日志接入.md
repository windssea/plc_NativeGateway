# PLCnext IoT Hub Agent 原生 ST 日志接入与离线核验

本页对应开发源码。2.2.10 原件保留在本地，含现场参数的宿主和收据不随源码分发。2152 的 2.2.10 客户与开发宿主均通过离线冷编译，客户默认关闭采集。持续写入由宿主决定，取消写入次数限制不改变库版本。旧 1252 工程模板与 2152 的 native-0.8.8 独立工程也分别通过冷编译，均不能据此认定已集成下列开发接口。

## 选择目标

|型号|供应工程基底|开发 Core 标记|日志边界|
|---|---|---|---|
|AXCF2152|NG_Core/AXCF2152/NG_Core_Supplier.pcwex|native-0.8.9-dev.6c1a93f137171b2b|sim02 自写文件，minute01 协作读取|
|AXCF1252|NG_Core/AXCF1252/NG_Core_Supplier.pcwex|native-0.8.9-dev.97bcecd343a14053|强制关闭 sim02，仅保留默认关闭的 minute01 开发接口，真实电表配置不变|

现有两份 Core 发行件哈希不同。新源码分别固定网关身份、MQTT 主题和回执身份，1252 还禁用模拟入口，不能交换二进制。1252 缺配套 NG_HMI 发行件。HMI 的 MinuteStatus.st 仅为只读显示片段。新版尚未发行，不能引用 2152 宿主或沿用旧版本号。保留 1252 的 Services/Ehmi 和认证协议 2。

## 生成与检查

1. 在仓库根目录用安装了 MCP 依赖的 Python 执行以下命令。输出必须是新目录，两个型号分开生成。参数依次是 MCP 仓库、新目录、已核对的厂商库、模式和型号。legacy 不加入日志，sim02 只加入登记通道，minute01 同时生成两套接口。

       python tools/ng_supplier_mcp.py MCP仓库 输出目录 厂商库路径 minute01 AXCF1252
       python tools/ng_supplier_mcp.py MCP仓库 另一输出目录 厂商库路径 minute01 AXCF2152

2. 生成的 NG_Core_Supplier.pcwex 供后续发行。将 compile-carrier.pcwex 通过 project_import_copy 导入，执行 project_release_prepare_dev，使用返回的 managed_project 调用 project_compile。此次两个禁用宿主均到达 native 阶段。1252 镜像 SHA256 为 60089d7620ea2c1c79f898be29a8eea716a807c55d349b1151b2503b0c6214a9，2152 为 c550497ec84a150a7aefd3dd08093dab1deecca2906d042d9d0013dc1db56cda。未生成下载包或操作控制器。
3. 获准发行后分别生成新版 Core，再让对应 HMI 引用同一 Core。核对 HMI 内层引用、独立与客户工程外层引用和实际文件 SHA256，逐工程重新编译。供应工程不能直接当作可运行宿主。旧库与新片段混用、依赖不一致或缺少发行件时停止交付。

## 接线与验收

- 每扫调用一次 AgentCore，所有写入器与 Store 互斥。客户默认关闭 LogSimEnable、MinuteEnable，文件名和句柄不得由网络或 HMI 指定。两种测试分开运行。
- 2152 自写程序追加关闭后登记三个完整路径。固定目录 /opt/plcnext/custom/，基名分别匹配 Sim02Run.log、Sim02Production-*.log、Sim02Alarm-?*.log。日期 YYYY-MM-DD 和小时 YYYY-MM-DD-HH 由写入器生成，未授时使用 UNSYNCED。轮转要登记新路径，旧路径仍轮询，每通道最多 30 条，无自动淘汰。禁止同名截断复用。没有任意目录枚举或通用时间模板展开。
- 通过 ng/<网关>/log/config 下发严格顺序的 gatewayId、version、profile、run、production、alarm 紧凑 JSON。profile 为 sim02，版本递增，周期为 0 停用或 1000 至 3600000 毫秒。核对 config/ack 的 READY 或 APPLIED、版本和三项周期。旧版或非法报文不能据周期性回执判为成功。STORED 与路径、代次和偏移一致后再提交 .sim02.ack 断点，观察 LogProgress。FILE_OPEN 可能创建文件，该模式禁止接入只读客户文件。
- 协作模式按 MinuteHost.st 接线，写入器独占创建和关闭，交接期间暂停使用句柄，收到 MinuteRelease 后收回并撤销 MinuteReady。仅接受 /opt/plcnext/custom/test_YYYYMMDD_HHmm.log 的数字形状，不校验日历。每次 1 至 160 字节，偏移必须连续。留尾等下一分钟键变化，超时约 6.5 秒。只借用定位、读取与查询位置，不能验证句柄实际对应路径。STORED 后推进内存偏移，无掉电续传。故障停留时先检查写入器交接和回执，不得假设自动恢复。
- 业务验收须另外核对运行镜像、网关、连续写入、跨日跨小时跨分钟、掉线重发、断点恢复、表满和拒绝路径。当前结果不覆盖现场运行、独立只读扫描或长期无限轮转。
