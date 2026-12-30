# AXC F 1252、2152 · Home 2.2.19 离线复核交接

四套工程均在 PLCnext Project MCP 0.6.15 的新进程中冷编通过。226 件比较包文件全部通过逐件校验和总校验，166 件 HMI 与各自本次原生重建结果逐字节相同。状态均为 ng_offline_comparison，comparison_complete=true、package_complete=false、deployable=false。没有绑定 Home、连接控制器、执行下载或修改共存包。

|机型和宿主|冷编输入|宿主 POU|周期 / 监视时间 (ms)|HMI / 总件数|写根|相对 2.2.18 的同件 / 变更|
|---|---:|---:|---:|---:|---:|---:|
|1252 AgentStarter|290|1|20 / 500|35 / 50|10|43 / 7|
|1252 CustomerHost|309|2|20 / 500|48 / 63|12|59 / 4|
|2152 AgentStarter|297|1|20 / 500|35 / 50|6|43 / 7|
|2152 CustomerHost|315|2|100 / 100|48 / 63|8|59 / 4|

## 范围和差异

共复算 1,211 项编译输入及四个工程的所有非目录成员。两型各自使用同目录同版本的 NG_Core 和 NG_HMI，分别有 62 和 5 个 POU，接口为 22 和 21。编译采用现有库包，未使用缓存或先前 AST。工程、原生输入、展开的库、正式冷编镜像和收据按 SHA-256 交叉核对。每个输入仅有一项成功冷编和一项离线比较。1252 空宿主首次比较时遇到项目占用提示，未产生比较作业。锁自动释放后沿用首份冷编收据完成比较。

与同型 2.2.18 的 MCP 比较包相比，四套均变更 Libraries.crc、PCWE.manifest.config、PCWE.software-package-manifest.json 和 Plc/Eclr/eCLR.img。空宿主另变更语言字典及两份页面校验文件，519 个词条中 Login 的 10 条移至最前，按 ID 比对内容相同。日志宿主的 HMI 字节保持不变，四套路径均无增删。

与同次原生 PCWE 相比，每套有 8 件字节不同，涉及诊断数据库文件、两份清单、Domain、ECLR 镜像、ESM、GDS 和 PLM。逐项路径见 comparisons.json 的 native_differences。没有用原生镜像代替 MCP 镜像。原生总哈希顺序为 unknown_order，仅取组件和来源依据。MCP 比较包总哈希均为 verified，运行映射检查均通过。以上校验未证明实体设备上的扫描时间、日志写入或断电恢复。

四套首页均为 Home，HTTPS 443，认证协议及 HMI 访问权限均为 2。面板 509 个对象和 80 个绑定通过校验。CustomerHost 保留 Gateway 往返、原控制、目录选择、10 秒日志与互锁。详细接入说明见[中文补充](../NG-2219-接入补充.md)。

## 审核和命令

工作目录为 D:/work/code/PLCnext-Engineer，main，HEAD c0ccc51a14c330fc3d06d133b06e8e16c0b7df9f。两套既有独立版、五套原生工程及相关文件的 779 项清单复算通过。2152 既有共存包 package.json 的 SHA-256 仍为 ecb5afd48267936b06a1b2f3f83c2db78a267ad513fe576315570fbf65bd122a。

工具主目录 D:/work/code/PLCnext-Engineer-mcp，使用 .venv/Scripts/python.exe -I -B -m plcnext_mcp.server。逐套依次调用 project_import_copy、project_compile、ng_review_native_output、project_generate_ng_comparison 和 deployment_inspect_pcwe。独立审定前查重无匹配，审定后只导入各自同指纹原件。工程侧测量与独立候选和工具候选逐字节相同。

|证据|SHA-256|
|---|---|
|D:/work/code/PLCnext-Engineer/projects/validation/NG-2219-Home-review.json|547d59c88eb57159260fba5abdf8075cc0cc5b6221ac0b0c386d433b3b8e4e7e|
|D:/work/code/PLCnext-Engineer-mcp/artifacts/NG-2219-Home-candidate.json|41a459f63f9a1c8050eab15736ed375dbfca0d9c6c08f752c1199c99764416d8|
|D:/work/code/PLCnext-Engineer/docs/NG-2219-home-native/evidence.json|b7deaccd16ae0205337afb0ea9b05f10fe8f1a68c5ccfbea5543dff079c2185c|
|D:/work/code/PLCnext-Engineer/docs/NG-2219-home-offline/builds.json|c56ea345bf406df3fc7951a1ca86fffe78224f6a0b8e4eac0e807ae561552a84|
|D:/work/code/PLCnext-Engineer/docs/NG-2219-home-offline/comparisons.json|545ad24f128f0393dc9a86e4bc03b1a41ee024e54a93dd41e3e089289d0219c8|
|D:/work/code/PLCnext-Engineer/docs/NG-2219-home-offline/SHA256SUMS.txt|08c1c6ba4941dee85867aa954364690fd3f168851019fd0ca0bd3b9f54ef8540|

本次追加清单为 1,475 项，逐行复算通过。报告本身的指纹单独交回。以下路径均为原始文件。

## 1252 AgentStarter

项目 `d8fbea5fa588437d8e3542f87779f839`，冷编作业 `ab335b9ee4c64239848dcd3aa003d0b3`，比较作业 `7c7e29d00e28480195d1c95a0e87f18d`。

|项目|绝对路径|SHA-256 或库存|
|---|---|---|
|工程|`D:/work/code/PLCnext-Engineer/projects/candidates/AXCF1252-2.2.19/AgentStarter.pcwex`|`b3c4379f1aa80578f109204439a7cc87e66ac13a6b22235fb434dfa0da03b917`|
|冷编收据|`D:/PLCnext-MCP-Workspace/d8fbea5fa588437d8e3542f87779f839/builds/ab335b9ee4c64239848dcd3aa003d0b3/result.json`|`999b9a781f62789cc9e1bbd0f60f89c9807eb8675713098784e07cfdea60e1a3`|
|镜像|`D:\PLCnext-MCP-Workspace\d8fbea5fa588437d8e3542f87779f839\builds\ab335b9ee4c64239848dcd3aa003d0b3\generated\RES_08B266341F274C00A5C0D8AAD0A61CD2.img`|`cad7acb58c3ee959354f90838b8af046d6f9e75f6af68b7a32e1c036a8c2f2a7`|
|原生 CRC|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/AgentStarter~6@binary/LastBuild.crc.json`|`f15becd287ba7298f5400d6f7b5801ce4685b799932d78316d38d0b83d7f57ae`|
|组件|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/AgentStarter~6@binary/RES_08B266341F274C00A5C0D8AAD0A61CD2/HMI`|`feca4ce0eee77feaae8e16163a3ab8af3558f0a443f5bc4415f8de8d3eb32b4e`|
|原生核验|`D:/work/code/PLCnext-Engineer/docs/NG-2219-home-offline/1252-AgentStarter-review.json`|`a4977f38139a23d7fbf65a4a56311825fc316fe3485af7e12e7c1f6f1ddc8c73`|
|比较收据|`D:/PLCnext-MCP-Workspace/d8fbea5fa588437d8e3542f87779f839/ng-comparisons/7c7e29d00e28480195d1c95a0e87f18d/result.json`|`f986e2e8d826a2bc7b190d6ba5eda1edcb965260a0391f87f64ef66acffd7a8f`|
|比较目录|`D:/PLCnext-MCP-Workspace/d8fbea5fa588437d8e3542f87779f839/ng-comparisons/7c7e29d00e28480195d1c95a0e87f18d/PCWE`|`a426ca3ea37de6a4a4c6900a7e23a3d36f26746a3a4d9ba3228a09b62ff85b25`|
|清单|`D:/PLCnext-MCP-Workspace/d8fbea5fa588437d8e3542f87779f839/ng-comparisons/7c7e29d00e28480195d1c95a0e87f18d/PCWE/PCWE.manifest.config`|`e9db637187796525291c49f499447ed487f7733fa558458911204356d7dfb75a`|
|复查|`D:/work/code/PLCnext-Engineer/docs/NG-2219-home-offline/1252-AgentStarter-inspection.json`|`eabc58191650660b145e5cfd070b8ec9aafa942005244870fa08086c1905712c`|

## 1252 CustomerHost

项目 `87eeabb5e03a41f284d359376936d6aa`，冷编作业 `b738f8c8e1e24ad68052bc7516f7d32e`，比较作业 `69547c2548f1479691c0923d062555c6`。

|项目|绝对路径|SHA-256 或库存|
|---|---|---|
|工程|`D:/work/code/PLCnext-Engineer/projects/candidates/AXCF1252-2.2.19/CustomerHost.pcwex`|`4ac6b48babd2a69c53b88ec88eec630fb5446cb4041cca80b5cf7fbd0c12de10`|
|冷编收据|`D:/PLCnext-MCP-Workspace/87eeabb5e03a41f284d359376936d6aa/builds/b738f8c8e1e24ad68052bc7516f7d32e/result.json`|`d196d6c6b1c86646e765e622a0395a399f21e1d4a25674b061c17fc312983759`|
|镜像|`D:\PLCnext-MCP-Workspace\87eeabb5e03a41f284d359376936d6aa\builds\b738f8c8e1e24ad68052bc7516f7d32e\generated\RES_08B266341F274C00A5C0D8AAD0A61CD2.img`|`49ac48b5480a333f55e46b79747464776f80dde82c2b6a5d9d0a6adb9ea6ccde`|
|原生 CRC|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/CustomerHost~13@binary/LastBuild.crc.json`|`dbea8e1622753a6b2fcf3f706da22c266690ad3f2a4ef3c8c743f15fe24c692b`|
|组件|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/CustomerHost~13@binary/RES_08B266341F274C00A5C0D8AAD0A61CD2/HMI`|`482f7ccc2d9c3e14c3898b2a9c5519522ada04aefb9c4cbee3ab38c775421f85`|
|原生核验|`D:/work/code/PLCnext-Engineer/docs/NG-2219-home-offline/1252-CustomerHost-review.json`|`ba0826cc219b57a4dc6fd3ebe28a768589109437a3414afb73609d10a13ad5f9`|
|比较收据|`D:/PLCnext-MCP-Workspace/87eeabb5e03a41f284d359376936d6aa/ng-comparisons/69547c2548f1479691c0923d062555c6/result.json`|`6ec235f639f3d926477921a0e1e19d3c47b6d9a9e3462d3946c302d4792951e6`|
|比较目录|`D:/PLCnext-MCP-Workspace/87eeabb5e03a41f284d359376936d6aa/ng-comparisons/69547c2548f1479691c0923d062555c6/PCWE`|`ebf884ca961ba3513aba55e4bf63a8647e96d5c5f00425d4d36831a4c82edcdc`|
|清单|`D:/PLCnext-MCP-Workspace/87eeabb5e03a41f284d359376936d6aa/ng-comparisons/69547c2548f1479691c0923d062555c6/PCWE/PCWE.manifest.config`|`23fc338f272592c802c875f494eb55952de18629e77c956eabde0e17285f2b4e`|
|复查|`D:/work/code/PLCnext-Engineer/docs/NG-2219-home-offline/1252-CustomerHost-inspection.json`|`84ade00a9cee3968fae61bbe0d9874ae67fc27ebe06a70e902ba4cdcd810d24c`|

## 2152 AgentStarter

项目 `53db3b76a10d4ac695afeaeb80d75620`，冷编作业 `16c6bffa65464074ac3896c137a69012`，比较作业 `dcdbde6aa66c4f9780b6f1bdc243a50f`。

|项目|绝对路径|SHA-256 或库存|
|---|---|---|
|工程|`D:/work/code/PLCnext-Engineer/projects/candidates/AXCF2152-2.2.19/AgentStarter.pcwex`|`c97489d2513fe9faa610d5a35723ef997373dcc8d910678449eefeff54d6c7b5`|
|冷编收据|`D:/PLCnext-MCP-Workspace/53db3b76a10d4ac695afeaeb80d75620/builds/16c6bffa65464074ac3896c137a69012/result.json`|`c79ed484dd88fa536e7bd6f194ec08c1e5ee5652e177a954aa796e6297913b17`|
|镜像|`D:\PLCnext-MCP-Workspace\53db3b76a10d4ac695afeaeb80d75620\builds\16c6bffa65464074ac3896c137a69012\generated\RES_7881469E743D5D1F98D710C432CD7535.img`|`7707de559a0aa000975c6a10a35aa6eeb4c0ff8e8f77cc054ea35964acdf0e7c`|
|原生 CRC|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/AgentStarter~5@binary/LastBuild.crc.json`|`f9a2f436648fef000a2248cdb0f568eddd48ec2892dbd50530be108d6803f827`|
|组件|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/AgentStarter~5@binary/RES_7881469E743D5D1F98D710C432CD7535/HMI`|`06e756e727b48127888b69c0e5a172be7f7ed7ca3b43a5d3b8e7b8ed8b6fc7ed`|
|原生核验|`D:/work/code/PLCnext-Engineer/docs/NG-2219-home-offline/2152-AgentStarter-review.json`|`5e0d48067da6939f0bf8cdf649bd06a98dc713adee903d28109d5a3b2c6256e3`|
|比较收据|`D:/PLCnext-MCP-Workspace/53db3b76a10d4ac695afeaeb80d75620/ng-comparisons/dcdbde6aa66c4f9780b6f1bdc243a50f/result.json`|`b68de95753096ff69e0bddd9960ff01d5cc46b9a567ad71dba05d53a97900ec0`|
|比较目录|`D:/PLCnext-MCP-Workspace/53db3b76a10d4ac695afeaeb80d75620/ng-comparisons/dcdbde6aa66c4f9780b6f1bdc243a50f/PCWE`|`14dfdc0c8d0a2a45f135b77f204d7eb6f55da107b4980f37bdccc038f1c1f264`|
|清单|`D:/PLCnext-MCP-Workspace/53db3b76a10d4ac695afeaeb80d75620/ng-comparisons/dcdbde6aa66c4f9780b6f1bdc243a50f/PCWE/PCWE.manifest.config`|`c87579239fe2ebff8f52a8af924bc326db39908e51083a49ad4b22e832be22e6`|
|复查|`D:/work/code/PLCnext-Engineer/docs/NG-2219-home-offline/2152-AgentStarter-inspection.json`|`6a023663267410f569e2c1eb12b49a18667ac9e4dea48adbb0282146346e6848`|

## 2152 CustomerHost

项目 `a38682c837e34501a83f51e38366c5d7`，冷编作业 `f07cabec120c4c1fa18ac082508088d1`，比较作业 `ac84e3c65d7b409e8e292c85caaaf000`。

|项目|绝对路径|SHA-256 或库存|
|---|---|---|
|工程|`D:/work/code/PLCnext-Engineer/projects/candidates/AXCF2152-2.2.19/CustomerHost.pcwex`|`7ff3492aecc059412d765eac57d88a0d9c32605350b9faca4a66ec887b3e6d54`|
|冷编收据|`D:/PLCnext-MCP-Workspace/a38682c837e34501a83f51e38366c5d7/builds/f07cabec120c4c1fa18ac082508088d1/result.json`|`b78fa91a13bc8e9ae2d327635e98d2d18bf03c20bbd492f713aa42958c448e94`|
|镜像|`D:\PLCnext-MCP-Workspace\a38682c837e34501a83f51e38366c5d7\builds\f07cabec120c4c1fa18ac082508088d1\generated\RES_674E5B9F14AB4449B792E620EFFE5981.img`|`fe5479f2230503df7844cc947a788629bc2bf2e1372c71ab2ee9d721e3fb9ed7`|
|原生 CRC|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/CustomerHost~12@binary/LastBuild.crc.json`|`085b019760657692ae1bd5774d434dd4f14452860860434415117b7558d4ff6f`|
|组件|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/CustomerHost~12@binary/RES_674E5B9F14AB4449B792E620EFFE5981/HMI`|`953c91226d3408d2d1af82b9e9a02fe61269821b1cf9a2d37565e21bc7b64a6a`|
|原生核验|`D:/work/code/PLCnext-Engineer/docs/NG-2219-home-offline/2152-CustomerHost-review.json`|`62bda8949d7f56206efa52fed0b2cee57276e5ab65c4ad633e47000610424fe8`|
|比较收据|`D:/PLCnext-MCP-Workspace/a38682c837e34501a83f51e38366c5d7/ng-comparisons/ac84e3c65d7b409e8e292c85caaaf000/result.json`|`1204cbd78b57dcaaf33cfa5bf6bf0242e9b4b83c2ca67daecc036b115d0e0b67`|
|比较目录|`D:/PLCnext-MCP-Workspace/a38682c837e34501a83f51e38366c5d7/ng-comparisons/ac84e3c65d7b409e8e292c85caaaf000/PCWE`|`ac3b2b40edc2fa13d4c18b2beb71b10b87c5ecfb662220535dacbb308276cddf`|
|清单|`D:/PLCnext-MCP-Workspace/a38682c837e34501a83f51e38366c5d7/ng-comparisons/ac84e3c65d7b409e8e292c85caaaf000/PCWE/PCWE.manifest.config`|`e8763c6c1dfe53ceeea2962687f864d5d0b8cfee1ef9c8c16e467b02f1e97019`|
|复查|`D:/work/code/PLCnext-Engineer/docs/NG-2219-home-offline/2152-CustomerHost-inspection.json`|`3f2679024ab5f165de0b3aad0a0a951b5dd11740cc086016617fa8c207a0ae55`|
