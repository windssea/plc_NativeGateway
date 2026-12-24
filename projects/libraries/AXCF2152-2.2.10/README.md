# AXCF2152 双库 2.2.10 开发验证包

从 CustomerHost.pcwex 开始，保持两份 pcwlx 与工程同目录。NG_HMI 引用 NG_Core，供应工程在 suppliers 下。运行 `python verify.py` 校验六份文件的 SHA-256、库标识与签名引用、客户模板开关和核心供应源码。该检查不证明设备运行状态。旧版接入说明见 [2.2.9](../AXCF2152-2.2.9/README.md)。

## 换机检查

原生归档保留厂商格式和原始字节。IIoT_Library 的 HintPath 含原开发机用户目录，供应工程含内部网络参数，HMI 类型有默认代理地址。仅供内部开发。重新解析 PLCnext Controller 和 IIoT_Library 并核对依赖哈希，单独配置身份和代理。不要把供应工程直接下载到设备。

## 接入约束

核心接口 22，桥接接口 21。每扫调用一次 AgentCore。FileTurnGranted 需排除普通日志及三个模拟写入器的 Busy，各写入器须检查 FileTurnBusy。客户模板保持 LogSimEnable 关闭，三个文件名为空。开发示例仅在追加与关闭成功后将 LastFile 传给 LogRunFile、LogProductionFile 和 LogAlarmFile。sim02 只筛选本机已登记的基名，禁止接入任意外部路径。身份限制仅适用于指定的 2152，不能复用到 1252。

host-source 为开发宿主的逻辑摘录，代理地址已替换为 broker.invalid。未提供现场宿主和现场回执。历史共存验证表明，需分别核对宿主和库心跳、任务周期、日志互斥、HMI 访问权限及持久化确认。离线引用成功不能推断现场续传或认证通过。
