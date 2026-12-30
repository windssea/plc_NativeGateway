# R02 独立版 0.8.17 和双库 2.2.19 源码复核交接

基线 main c0ccc51a14c330fc3d06d133b06e8e16c0b7df9f，加工作区已审输入。绝对路径及逐件 SHA-256 见同目录 SHA256SUMS.txt。evidence.json 中 builds 包含两台机型的 MCP 工程、作业、收据和镜像。changes.diff 逐成员比较两份独立版与各自 0.8.16，以及两份未发行 Core 与各自 2.2.18 实际发行前的审定源码。保留此前九库和原冻结件。复算既有 878、605、1251、271 项清单，均无差异。

|路径|本次输入与身份|验证范围|
|---|---|---|
|P3 1252 独立|native-0.8.17-dev.d152ad409e728e89|冷编 66 POU 成功，无 Core 排空字段|
|P4 1252 双库|AXCF1252-2.2.19/ReviewedCore.pcwex，心跳 native-0.8.11-dev.e4f4712c82427b4f|供应源码工作表回放，尚未发行|
|P5 2152 独立|native-0.8.17-dev.f32083166292ced3|冷编 67 POU 成功，无 Core 排空字段|
|P6 2152 双库|AXCF2152-2.2.19/ReviewedCore.pcwex，心跳 native-0.8.11-dev.163518b356f7dd7d|供应源码工作表回放，尚未发行|

## 排空证据的分层

项目根目录执行下列只读回归。需本机上表工程、历史原生库（含 D:/NG/2.2.15）和原始证据。脚本按受控摘要读件，运行原 test_ng_drain.py 九次，重算两型供应工程输入，并翻译归档内工作表做内存对照。比对输出 JSON 的 historical、candidate 与 evidence.json 同名字段。

```powershell
& D:/work/code/PLCnext-Engineer-mcp/.venv/Scripts/python.exe -I -B -X utf8 tools/test_ng_r02.py
```

- snapshot 每行依次为实际 ST 的 SnapshotDrainValid、原夹具 verified、离线 quiet、带冻结来源及独立收据的 drained。基线版本 45，其余消息 current。在扫描前拆开 Store.Active 与 Durable，单改 Store.Active.HubConfig 的消息为 other 或空、版本为 46、启用位为真。九库均为 [true,true,false,false]，新两型均为 [false,true,false,false]。verified 只核有效标志和 Config 的版本、消息、启用位。缺字段是外部证据不全，只有离线输入能缺字段。原夹具与 ng_drain.py 保持原样。
- NG_Store 在加载或写入成功后发布 Active。启动或保存成功时复制到 Durable，再取 Active 配置。平台配置提交同时填入 Pending.Config 和 Pending.HubConfig，本地编辑有独立标志。公共 outputs.st 经 build_ng_core.core 进入两型 NG_Core。排空标志要求两侧均有平台基线且无本地变更，非零版本和非空消息与内存、落盘配置、基线、快照一致，启用位相符。保留正常运行视图及本次启动诊断，判停增还需额外核对停采、队列、前后水位、历史未知与逐批账。正常对照通过，另复测每型 30 个既有负例、八条退出、千次稳定扫描和同步变化的水位。
- MCP 的 ng_snapshot.py 读取存储与活动快照，ng_universal.py 校验发布结构，ng_panel_delta.py、ng_home_reconciliation.py 消费排空标志。不得把快照有效、旧比较夹具成功、离线账实相符混同。缺账或前次启动损失未知时证据不足，本报告没有实际停增、恢复时间或损失测量。

## 整批释放

- batch 数组依次为批主 Count、OwnedCount、CaptureStopped、未发批数、未发事件数。两条冻结记录同槽，引用仅一份时，历史独立版为 [0,1,true,1,2]，九份 Core 为 [2,1,true,0,2]。重复引用 [1,1] 且配置引用数为 2 时，原两条路线都是 [0,1,true,1,2]。新四套这两例均为 [2,2,true,0,0]，保留批主、包、记录和引用，AccountingComplete 归假，Core 同步撤销本启动完整性。未发批数与事件数不增加。
- NG_CaptureCore 持有配置代次和引用，NG_ReportPolicy 分配非零记录代次，NG_BatchBuilder 从队头摘除并冻结记录，遇配置槽变化即封批。NG_BufferMaintenance 有两处终结调用，NG_Delivery 有三处，由 NG_DeliveryParallel 的确认和发送路径调用。超龄、满池、永久拒收、已存确认与载荷不符有正常入口。当前未发现正常生产链能构造重复记录或缺额引用，异常为 RAM 注入，未证实现场丢数。
- NG_EndBatch 在任何计数、Gap、终结索引和 Free 前检查整批。验证 1 至 64 条、索引在 HighSlot 和 28800 内、冻结或隔离状态正确、记录唯一、记录与配置代次、同一批主配置槽及足额引用。混槽即使两槽分别足额也拒绝。配置引用可以包括其他批或审计，检查下界，不要求恰好相等。NG_FreeRecord 保留原有单条防线。调用前 Delivery 对越界计数和索引防护，满池维护仅在成功清批后继续修剪。
- 覆盖 13 种异常、正常两条、64 条逆序及碎片顺序、已发、隔离与转存、已存确认、批数和事件数饱和，另经维护入口测 899999/900000/900001 ms、满池和异常闭锁。现有本地维护阈值不涉及平台判龄。预检新增五个私有标量，单调分配无需回查，任意顺序最多比较 2016 对，不扫描全池。未测目标机扫描时长、看门狗余量及独立终结表损坏场景。

## 构建和后续边界

新工具 prepare_ng_r02.py 的 project_stage_r02 沿用已审供方模板、慢链路差异和心跳算法，按型号只新建一次输入目录。独立版用 project_import_copy、project_release_prepare_dev（0.8.17，build_number 0）和返回的 managed_project 执行 project_compile。工程与实际输入逐字节一致，盖戳只改变 Main 版本。两份收据均为 cold，未用缓存或 AST 种子，IEC 已重建，whole_project_rebuilt_from_pcwex 与 deployable 均为 false。未组包、绑定、接入控制器或操作共享服务。

复核后才用 ReviewedCore 的另存副本发行本型真实 Core，重绑同型 HMI 同版发行，核 22/21、同目录依赖与新库 ID、指纹及心跳。Home 空宿主按已保存登录页输入，日志宿主保留控制和日志，共存宿主另审。MCP 须按新身份和宿主实物更新受控核验，不借用旧审定条目。原生 HMI、CRC、冷编和组包均须按新的输入取证。
