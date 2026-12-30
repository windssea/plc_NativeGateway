# Home 2.2.20 原生复核入口

两型各自沿用 2.2.19 Core 和既有心跳，仅将 NG_HMI 重绑至本型原生 2.2.20。保留 Login、Home 首页、443、认证及 HMI 访问权限 2，客户日志保留原控制、目录、授权、互锁和 10 秒周期。四个项目与各自上版逐成员比对，仅 PROJECT/PROJECT.proj 的 HMI ID、签章值变化。

Engineer 2026.0 在各自新目录重建，均 0 错误、0 警告。52 个输入 CRC 逐项相符，166 件 HMI 与本次原生 PCWE 的 Services/Ehmi 同字节。226 件原生包文件逐件核对，总校验顺序为 unknown_order，仅作组件与来源证据。未向设备下发。

四套与各自 2.2.19 对比，无路径增删。HMI 变化仅 ng_gatewaypanel.json、languages-static.dictionary.json 及两份项目校验文件。对前两项解析并用 Pending batches 替换上版唯一原文 Awaiting storage / batches，逐对象比较相同。PCWE 另变更 Libraries.crc、PCWE.manifest.config、PCWE.software-package-manifest.json 和 Plc/Eclr/eCLR.img。详见 [证据索引](evidence.json)。

复测时检查中英文批数、语言切换、刷新、客户日志宿主 Home 与 Gateway 往返。另查 Local config version 和现场配置版本末字，英文原版宽 142.84 px 对可用 142 px，本轮不改。

## AXC F 1252 · AgentStarter

心跳 native-0.8.11-dev.e4f4712c82427b4f，周期与监视时间 20 / 500 ms，HMI 35 件，PCWE 50 件。

|实物|绝对路径|SHA-256 或库存|
|---|---|---|
|源|`D:/work/code/PLCnext-Engineer/projects/candidates/AXCF1252-2.2.20/AgentStarter.pcwex`|`bfb53fc6ab25dd85579c2406dea83767f825c56c2d0490849433f041818e3a02`|
|CRC|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/AgentStarter~8@binary/LastBuild.crc.json`|`0a7189ddc4fe29e22bca62e7d57d84c73bb088cf8833b4f2d73fcb4857931a47`|
|HMI|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/AgentStarter~8@binary/RES_08B266341F274C00A5C0D8AAD0A61CD2/HMI`|`375bf2b980b37bdf64b8c9edd6047706619774e75dc638e4cda34aa92ce323ca`|
|PCWE|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/AgentStarter~8@binary/RES_08B266341F274C00A5C0D8AAD0A61CD2/Configuration/Projects/PCWE`|`e6d13e25bf6c4030c0f02afcd8bbef0c77d569d91bc44e0b963214fff3584624`|

## AXC F 1252 · CustomerHost

心跳 native-0.8.11-dev.e4f4712c82427b4f，周期与监视时间 20 / 500 ms，HMI 48 件，PCWE 63 件。

|实物|绝对路径|SHA-256 或库存|
|---|---|---|
|源|`D:/work/code/PLCnext-Engineer/projects/candidates/AXCF1252-2.2.20/CustomerHost.pcwex`|`81c4095dd61f9bddc35ca8261079ad389657228eec836ce5d9c62d36e1528f1d`|
|CRC|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/CustomerHost~15@binary/LastBuild.crc.json`|`d17643cdfb61e5aee27d562f228fe5ea8edbafd86c9e20b5045bda710752dd49`|
|HMI|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/CustomerHost~15@binary/RES_08B266341F274C00A5C0D8AAD0A61CD2/HMI`|`2342856c77184b4cfad3088be5e7a0fc00b9938be701f2bdb9a96a2395ec40ba`|
|PCWE|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/CustomerHost~15@binary/RES_08B266341F274C00A5C0D8AAD0A61CD2/Configuration/Projects/PCWE`|`fdce424ad0ea89abd0ee19758bc89ac23904d5f781b84e1b133006e5bbb117d0`|

## AXC F 2152 · AgentStarter

心跳 native-0.8.11-dev.163518b356f7dd7d，周期与监视时间 20 / 500 ms，HMI 35 件，PCWE 50 件。

|实物|绝对路径|SHA-256 或库存|
|---|---|---|
|源|`D:/work/code/PLCnext-Engineer/projects/candidates/AXCF2152-2.2.20/AgentStarter.pcwex`|`83ec9e8b63c7423aa30db4781aacba980b5e6518271f0a29674dc14a5b001e4e`|
|CRC|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/AgentStarter~7@binary/LastBuild.crc.json`|`cbcb5d72ffa69c3e291f05cf272e79abbcb96ec36fcd72a65b6d84f69b107dd9`|
|HMI|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/AgentStarter~7@binary/RES_7881469E743D5D1F98D710C432CD7535/HMI`|`abc0b81a08c70cbddbc22ce261fbb482c41d2e09d619c1de32c9ea4d2f301265`|
|PCWE|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/AgentStarter~7@binary/RES_7881469E743D5D1F98D710C432CD7535/Configuration/Projects/PCWE`|`f6668d5b6e9a48083e09b0a6d3a55285726e08cb88fea6ca977062e8120ffd92`|

## AXC F 2152 · CustomerHost

心跳 native-0.8.11-dev.163518b356f7dd7d，周期与监视时间 100 / 100 ms，HMI 48 件，PCWE 63 件。

|实物|绝对路径|SHA-256 或库存|
|---|---|---|
|源|`D:/work/code/PLCnext-Engineer/projects/candidates/AXCF2152-2.2.20/CustomerHost.pcwex`|`70a35868d631b30070369fac5f6c3f1f60581da8fa2db70830631708705b2028`|
|CRC|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/CustomerHost~14@binary/LastBuild.crc.json`|`84ee31465bb0b41d3b4efcbe4ea48800bd3e802a35346c8f812a390ec8d2ac64`|
|HMI|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/CustomerHost~14@binary/RES_674E5B9F14AB4449B792E620EFFE5981/HMI`|`ad7d911d4a66224455fa6030afd05520321c19d01cb1696576b676872b3dee2b`|
|PCWE|`C:/Users/windssea/Documents/PLCnext Engineer/Binaries/CustomerHost~14@binary/RES_674E5B9F14AB4449B792E620EFFE5981/Configuration/Projects/PCWE`|`f31f0248509cd435648e34158617a530a6e5114a828d0e8e41808ad23d3588a3`|
