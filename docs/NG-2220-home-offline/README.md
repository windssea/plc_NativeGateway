# 2.2.20 Home · 两机型独立冷编和离线比较

四套 Home 均已完成冷编、原生组件审核、专用离线比较和回读。合计 1,211 项编译输入、740 项编译输出、226 件比较包文件已核验，其中 166 件 HMI 与各自原生组件逐字节相同。四包总哈希均为 verified。比较收据均为 ng_offline_comparison，comparison_complete=true、package_complete=false、deployable=false。未绑定 Home，未操作控制器。

|机型|宿主|输入 / 输出|HMI / 包内文件|周期 / 监视时间 (ms)|写根|相对 2.2.19 同 / 改|
|---|---|---:|---:|---:|---:|---:|
|1252|AgentStarter|290 / 184|35 / 50|20 / 500|10|42 / 8|
|1252|CustomerHost|309 / 186|48 / 63|20 / 500|12|55 / 8|
|2152|AgentStarter|297 / 184|35 / 50|20 / 500|6|42 / 8|
|2152|CustomerHost|315 / 186|48 / 63|100 / 100|8|55 / 8|

## 复核要点

四套均为同型号 NG_Core 2.2.19 与 NG_HMI 2.2.20。按库 ID、引用签章、版本、编译暂存字节及实际源路径核对。两库 POU 数为 62 和 5，接口 22 和 21，心跳沿用本型 Core。宿主程序、Home 首页、Login、443 和认证协议 2 保持不变。每套 509 个面板对象、80 个绑定通过校验。日志宿主的控制、目录、10 秒日志和互锁随原工程保留。

相对各自 2.2.19 比较包，每套均无路径增删，只有 Libraries.crc、两份清单、eCLR.img、语言字典、面板定义和两份页面校验文件变化。面板和字典的英文由 Awaiting storage / batches 改为 Pending batches，中文保留。原生组件见[本次四宿主源证据](../NG-2220-home-native/README.md)。

比较包对同次原生 PCWE 每套另有八项字节差异，分别为 ProfinetDiagnosticDatabase.db、两份清单、Domain、ECLR 镜像、ESM、GDS、PLM 配置或输出，详见 comparisons.json 的 native_differences。原生总哈希状态 unknown_order 仅作组件及来源依据。比较包镜像逐字节对应本次正式冷编，运行绑定检查通过。未验证现场时序、日志写入或显示。中英文版本卡、队列标题、刷新和导航仍按实机清单复测。

## 入口与审定

工程主目录 D:/work/code/PLCnext-Engineer，main，HEAD c0ccc51a14c330fc3d06d133b06e8e16c0b7df9f。固定的 MCP 0.6.15 入口经 --check 和 --test 验证，3 项暂存回归全过。按审定顺序启动四个独立 stdio 进程，查重后每套只导入一次、冷编一次、比较一次。依次使用 project_import_copy、project_compile、ng_review_native_output、project_generate_ng_comparison、deployment_inspect_pcwe。原生、已审源码和本次追加清单分别复验 432、29 和 2,214 项，均符合。

|索引|SHA-256|
|---|---|
|D:/work/code/PLCnext-Engineer-mcp/artifacts/home2220-08aba439/launch.py|09d96544589b8af835e68762f6c86c4248b35cbcb6eff72a2eda083880ee3805|
|D:/work/code/PLCnext-Engineer-mcp/artifacts/home2220-08aba439/manifest.json|407975d1e5004c1f934d8f73256989bbafd4af9b8f5dd23956e62e0339fcdc1b|
|D:/work/code/PLCnext-Engineer/projects/validation/NG-2220-Home-review.json|7497a1bf564df29cc1eb0776d4fb5554457fd9bf4771e6f141e4561b8bdfc64a|
|D:/work/code/PLCnext-Engineer/docs/NG-2220-home-native/evidence.json|f1078008f270fe19c328694bf68bc628952c8fb616ce88ea4113029c113fce54|
|D:/work/code/PLCnext-Engineer/docs/NG-2220-home-offline/builds.json|27778e2f4cdb249e1f8ca4dfd21ffa66cc219a3d02985508bac3fc2eb3b75816|
|D:/work/code/PLCnext-Engineer/docs/NG-2220-home-offline/comparisons.json|279ce07b0e377253a25810d2ee930819c076e9bbf2ae72a958386152157f0bca|
|D:/work/code/PLCnext-Engineer/docs/NG-2220-home-offline/SHA256SUMS.txt|18be5d3035763f1ca05ff9727d39a9996517ceaa4558970eb9986e1b965c0081|

十模块顺序摘要为 08aba4398707673c0484312a5561bd60d4fb13fbc0e860f2a48ee411eb802f01。完整文件指纹清单已包含索引，本文另计。

## 1252 AgentStarter

项目 967264356ebf46a49e40414020fcc669，冷编 d106b172dd01490fb441f209d0beecab，比较 b41764bad95c4da8b9e325b6e6c964fd。

|实物|绝对路径|SHA-256 或库存|
|---|---|---|
|源工程|`D:/work/code/PLCnext-Engineer/projects/candidates/AXCF1252-2.2.20/AgentStarter.pcwex`|`bfb53fc6ab25dd85579c2406dea83767f825c56c2d0490849433f041818e3a02`|
|构建收据|`D:/PLCnext-MCP-Workspace/967264356ebf46a49e40414020fcc669/builds/d106b172dd01490fb441f209d0beecab/result.json`|`f3357d4ac189214ea50174adc5e2cca43400e6ac0a6148de5f358acce6d67122`|
|冷编镜像|`D:\PLCnext-MCP-Workspace\967264356ebf46a49e40414020fcc669\builds\d106b172dd01490fb441f209d0beecab\generated\RES_08B266341F274C00A5C0D8AAD0A61CD2.img`|`7888407026a544f4def616a066e4828b7f2c32ff1b0fe1103300f555a8fbf356`|
|原生审核|`D:/work/code/PLCnext-Engineer/docs/NG-2220-home-offline/1252-AgentStarter-review.json`|`7494af4d1e1a6ed91dc32eaba54ba49970bfd65bbcbf9dac8df60a97e32b1cc3`|
|比较收据|`D:/PLCnext-MCP-Workspace/967264356ebf46a49e40414020fcc669/ng-comparisons/b41764bad95c4da8b9e325b6e6c964fd/result.json`|`1dd079179a588c161297f412250ed118aef5dd3695dda85214417d8cdbb1de09`|
|PCWE|`D:/PLCnext-MCP-Workspace/967264356ebf46a49e40414020fcc669/ng-comparisons/b41764bad95c4da8b9e325b6e6c964fd/PCWE`|`0d71846c8d360c41dff07248774dbde733c71f5b4638bf0ee55df87d5f0ec0ef`|
|清单|`D:/PLCnext-MCP-Workspace/967264356ebf46a49e40414020fcc669/ng-comparisons/b41764bad95c4da8b9e325b6e6c964fd/PCWE/PCWE.manifest.config`|`f03e98592c0cddbb506770e1172edcd4a916a3124c4d9e60cda87a06d287ecff`|
|回读|`D:/work/code/PLCnext-Engineer/docs/NG-2220-home-offline/1252-AgentStarter-inspection.json`|`cbfaf36105fb11dc31702e79cefbc72a36c91bd64f6d50363c456de1245559a1`|

## 1252 CustomerHost

项目 327b6dc3dbb84727a922ba000957aa26，冷编 3212ea6a30f341718be1c0426e4af548，比较 a61cb8b52c264e52921e5f1a50d5bad5。

|实物|绝对路径|SHA-256 或库存|
|---|---|---|
|源工程|`D:/work/code/PLCnext-Engineer/projects/candidates/AXCF1252-2.2.20/CustomerHost.pcwex`|`81c4095dd61f9bddc35ca8261079ad389657228eec836ce5d9c62d36e1528f1d`|
|构建收据|`D:/PLCnext-MCP-Workspace/327b6dc3dbb84727a922ba000957aa26/builds/3212ea6a30f341718be1c0426e4af548/result.json`|`d6c698880c1c4c11d6da8a4ef276fd98e2555703697d08447014b12c84fe72e9`|
|冷编镜像|`D:\PLCnext-MCP-Workspace\327b6dc3dbb84727a922ba000957aa26\builds\3212ea6a30f341718be1c0426e4af548\generated\RES_08B266341F274C00A5C0D8AAD0A61CD2.img`|`a1f261c3e6afce15191347a09618debe1e95400a7d6f3af0555e70ea367f4d48`|
|原生审核|`D:/work/code/PLCnext-Engineer/docs/NG-2220-home-offline/1252-CustomerHost-review.json`|`f1f844164d113068b32056bcdf3ed7a6d771b1a416c97eabfaf3dfe2e4980863`|
|比较收据|`D:/PLCnext-MCP-Workspace/327b6dc3dbb84727a922ba000957aa26/ng-comparisons/a61cb8b52c264e52921e5f1a50d5bad5/result.json`|`62e47bddfdc90742ed8ff6bb16fb3b25a2320deca5f40cddec14ccdb4022cf67`|
|PCWE|`D:/PLCnext-MCP-Workspace/327b6dc3dbb84727a922ba000957aa26/ng-comparisons/a61cb8b52c264e52921e5f1a50d5bad5/PCWE`|`a21532c40cbd0bd8b3febb4527d6b5e3a91d73a5d22f57d112b8d2c8682c7ec2`|
|清单|`D:/PLCnext-MCP-Workspace/327b6dc3dbb84727a922ba000957aa26/ng-comparisons/a61cb8b52c264e52921e5f1a50d5bad5/PCWE/PCWE.manifest.config`|`ac7a5bbf80fc24c1bb9c3119f4ef0242ac6195d5ae6b7c7901e0cb8fad2919bc`|
|回读|`D:/work/code/PLCnext-Engineer/docs/NG-2220-home-offline/1252-CustomerHost-inspection.json`|`0d32d481adb495acd1d0d2f5efef4a66ebfaad69e66444d76d1efd52bdecc07d`|

## 2152 AgentStarter

项目 f4cdf713dc4b4c9eae1a615693ca0623，冷编 3a423fd812bf4a00b876a40b07956a2e，比较 c8558e9aa0104c37b002b24599efcd07。

|实物|绝对路径|SHA-256 或库存|
|---|---|---|
|源工程|`D:/work/code/PLCnext-Engineer/projects/candidates/AXCF2152-2.2.20/AgentStarter.pcwex`|`83ec9e8b63c7423aa30db4781aacba980b5e6518271f0a29674dc14a5b001e4e`|
|构建收据|`D:/PLCnext-MCP-Workspace/f4cdf713dc4b4c9eae1a615693ca0623/builds/3a423fd812bf4a00b876a40b07956a2e/result.json`|`5cb84012dc5b4195f301d300c4bee34519cd181c134e5fa15ec5c5fe63cfb7c7`|
|冷编镜像|`D:\PLCnext-MCP-Workspace\f4cdf713dc4b4c9eae1a615693ca0623\builds\3a423fd812bf4a00b876a40b07956a2e\generated\RES_7881469E743D5D1F98D710C432CD7535.img`|`44505a125f5a0a710a8d40d3709e8445d86f7ca18a3adbac302a92e2978a43f1`|
|原生审核|`D:/work/code/PLCnext-Engineer/docs/NG-2220-home-offline/2152-AgentStarter-review.json`|`eefb519d8a1317dd0901f3950df035837db11780260b8b3222f52129120fcf2f`|
|比较收据|`D:/PLCnext-MCP-Workspace/f4cdf713dc4b4c9eae1a615693ca0623/ng-comparisons/c8558e9aa0104c37b002b24599efcd07/result.json`|`701c87f7eee6c1cd3d258548293d100f8ce7a566f61b9c21f33ee9db4cd4b593`|
|PCWE|`D:/PLCnext-MCP-Workspace/f4cdf713dc4b4c9eae1a615693ca0623/ng-comparisons/c8558e9aa0104c37b002b24599efcd07/PCWE`|`8c884be2e3505fa468f2581032ba48e29d7150c27ec15483647e81ff19829f9d`|
|清单|`D:/PLCnext-MCP-Workspace/f4cdf713dc4b4c9eae1a615693ca0623/ng-comparisons/c8558e9aa0104c37b002b24599efcd07/PCWE/PCWE.manifest.config`|`f2da6e6219c35cdb1679642640a019999ef02d9d21092690379e6100c8844d93`|
|回读|`D:/work/code/PLCnext-Engineer/docs/NG-2220-home-offline/2152-AgentStarter-inspection.json`|`ba594eb29e20bf2ba4bfd36f44249faccc12fa246818ffe69536d1e8e8ab33cf`|

## 2152 CustomerHost

项目 fc8c7e1e829c4de69bf99eabcacfeaa6，冷编 b48770d7ce3f4a768da39b28b12e07de，比较 e58c46e539fd4859b52891f5b179814f。

|实物|绝对路径|SHA-256 或库存|
|---|---|---|
|源工程|`D:/work/code/PLCnext-Engineer/projects/candidates/AXCF2152-2.2.20/CustomerHost.pcwex`|`70a35868d631b30070369fac5f6c3f1f60581da8fa2db70830631708705b2028`|
|构建收据|`D:/PLCnext-MCP-Workspace/fc8c7e1e829c4de69bf99eabcacfeaa6/builds/b48770d7ce3f4a768da39b28b12e07de/result.json`|`bd464377ed9c0f268629a7e9b10b8a348562d274f54a8f580b859d708ba07949`|
|冷编镜像|`D:\PLCnext-MCP-Workspace\fc8c7e1e829c4de69bf99eabcacfeaa6\builds\b48770d7ce3f4a768da39b28b12e07de\generated\RES_674E5B9F14AB4449B792E620EFFE5981.img`|`6eb4975709389e327b2b0011143c0bd0d39c7a90d4c3a390631dcb9bd2847a1d`|
|原生审核|`D:/work/code/PLCnext-Engineer/docs/NG-2220-home-offline/2152-CustomerHost-review.json`|`19bbabc7d06f73977fc50694ffda2c5d4ed7dd6f46d99d508a1ee6512df3080d`|
|比较收据|`D:/PLCnext-MCP-Workspace/fc8c7e1e829c4de69bf99eabcacfeaa6/ng-comparisons/e58c46e539fd4859b52891f5b179814f/result.json`|`551e0ef6881eb61f20f0cb2afa283bc970c1832e9f484ad1f6c9e08fd69a168f`|
|PCWE|`D:/PLCnext-MCP-Workspace/fc8c7e1e829c4de69bf99eabcacfeaa6/ng-comparisons/e58c46e539fd4859b52891f5b179814f/PCWE`|`e29093cf024b54ae2b3d25b6ef3450750da4c860d4093c103d32ae5c7e726f13`|
|清单|`D:/PLCnext-MCP-Workspace/fc8c7e1e829c4de69bf99eabcacfeaa6/ng-comparisons/e58c46e539fd4859b52891f5b179814f/PCWE/PCWE.manifest.config`|`dc58d61a0e312fe38ac8e4b255b3c8c46c4e462f4a6f14890831fa9bd6136086`|
|回读|`D:/work/code/PLCnext-Engineer/docs/NG-2220-home-offline/2152-CustomerHost-inspection.json`|`8717c22afe7ac342fe9d7748186911f2e90f59386308c501c2c62fc4d2cb3df4`|
