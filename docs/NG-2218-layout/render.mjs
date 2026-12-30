const task=await createTaskSpace('NG2218 offline sketch 20261229');
const page=task.page('p1'); await page.goto('about:blank');
const {readFile}=await import('node:fs/promises');
const read=async path=>JSON.parse(await readFile(path,'utf8'));
const root='D:/work/code/PLCnext-Engineer/projects/candidates/AXCF2152-2.2.18/';
const edit=await read(root+'OpenHome-edit.json');
const panels=[];
for (const path of ['CustomerHost~11@binary/RES_674E5B9F14AB4449B792E620EFFE5981','CustomerHost~10@binary/RES_08B266341F274C00A5C0D8AAD0A61CD2']) {
 const d=await read('C:/Users/windssea/Documents/PLCnext Engineer/Binaries/'+path+'/HMI/ehmi/ng_gatewaypanel.json');
 panels.push(Object.fromEntries(d.Objects.map(o=>[o.ID,o])));
}
await page.cdp('Emulation.setDeviceMetricsOverride',{width:1344,height:874,deviceScaleFactor:1,mobile:false});
console.log(await page.evaluate(({panels,edit})=>{
 document.title='NG 2.2.18 · 离线布局复核';
 document.body.style='margin:0;background:#f1f5f5;color:#243a41;font:15px "Microsoft YaHei"';
 const el=(parent,text,css)=>{const e=document.createElement('div');e.textContent=text;e.style.cssText=css;parent.append(e);return e};
 const rows=[];
 el(document.body,'NG 2.2.18　|　中英文控件边界复核','margin:22px 32px 5px;font-size:23px;font-weight:600');
 el(document.body,'离线视图。标题与版本卡按原生控件的字号和尺寸排布，页脚单独展示。虚线标记控件边界。','margin:0 32px 20px;color:#456');
 for (const [i,group] of panels.entries()) {
 const panel=el(document.body,'','position:relative;margin:0 32px 20px;height:300px;background:white;box-shadow:0 1px 4px #d4dfdf');
 el(panel,i?'AXC F 1252  ·  EN':'AXC F 2152  ·  中文','position:absolute;top:26px;left:24px;font-weight:600;color:#006c70');
 for (const id of [3,4,i?6:5,i?8:7,i?32:31,33]) {
 const o=group['NG4_'+id],r=o.Geometry.Rect,txt=o.Text||(id===4?(i?'native-0.8.11-dev.6cc275cd94d0a229':'native-0.8.11-dev.553b6f0654725991'):'61');
 const e=el(panel,txt,'position:absolute;display:flex;align-items:center;white-space:nowrap;outline:1px dashed #8fb8bb;left:'+o.Location.X+'px;top:'+(o.Location.Y-(id>30?70:0))+'px;width:'+r.Right+'px;height:'+r.Bottom+'px;font:'+o.FontSize+'px "'+o.FontFamily+'";'+(id===7||id===8?'background:#e0f1ee;justify-content:center;':''));
 const rge=document.createRange();rge.selectNodeContents(e);rows.push([i,id,rge.getBoundingClientRect().width,r.Right]);
 }
 el(panel,'配置版本卡  ·  x 324','position:absolute;left:24px;top:115px;color:#53707a');
 el(panel,'页脚  ·  y 1000–1068','position:absolute;left:24px;top:253px;color:#53707a');
 const b=i?{x:1088,y:1012,width:160,height:40,text:'Home'}:edit.after;
 el(panel,b.text,'position:absolute;display:grid;place-items:center;border:1px solid #ccd0d2;box-sizing:border-box;background:#eceded;left:'+b.x+'px;top:'+(b.y-1000+224)+'px;width:'+b.width+'px;height:'+b.height+'px;font:'+(i?'18px Arial':'16px "Microsoft YaHei"'));
 }
 el(document.body,'2152 Agent　返回按钮从 (370, 13) 移至 (1140, 1012)，保留 108 × 36 点击区。两型客户日志宿主沿用 Home；空宿主无返回按钮。','margin:0 32px 10px');
 el(document.body,'英文标题贴近 142 px 字段边缘，复测时检查最后一个字母。数值 61 仅作示例。','margin:0 32px;color:#885218');
 return rows
},{panels,edit}))
console.log(await page.screenshot({path:'D:/work/code/PLCnext-Engineer/docs/NG-2218-layout/caption-layout.png'}));

