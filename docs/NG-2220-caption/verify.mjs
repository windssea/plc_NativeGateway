const task=await useTaskSpace('NG2220 queue label offline 20261230');
const page=task.page('p1');
const fs=await import('node:fs/promises');
const dir='D:/work/code/PLCnext-Engineer/docs/NG-2220-caption/';
const {cases}=JSON.parse(await fs.readFile(dir+'paths.json','utf8'));
const measured=JSON.parse(await fs.readFile(dir+'measurement.json','utf8'));
const scale=measured.rows[1].scale;
await page.cdp('Emulation.setDeviceMetricsOverride',{width:1344,height:610,deviceScaleFactor:1,mobile:false});
async function render(){
 return page.evaluate(async ({cases,scale})=>{
  document.title='2.2.20 · Offline batch caption checks';
  document.body.replaceChildren();
  document.body.style='margin:24px 32px;background:#f2f5f4;font:15px "Microsoft YaHei";color:#30484a';
  function add(parent,content,style){
   const el=document.createElement('div');el.textContent=content;el.style.cssText=style;parent.append(el);return el;
  }
  add(document.body,'待入库确认 / 批　·　中英文离线排版验证','font-size:25px;font-weight:600;color:#00676a');
  add(document.body,'按原生页面标题栏重排，虚线为有效文字边界。英文仅更换队列标题。','margin:8px 0 24px;color:#526365');
  const context=document.createElement('canvas').getContext('2d');
  await document.fonts.ready;
  const stats=[];
  for(const c of cases){
   for(const lang of ['old','en','zh']){
    const headers=c.headings.filter((o,i)=>i%2===(lang==='zh'?0:1));
    for(const s of [1,Math.min(1380/c.size.Width,739/c.size.Height)]){
     const show=c.host==='NativeGateway';
     if(show)add(document.body,({old:'2.2.19　原英文',en:'候选　新英文',zh:'候选　中文'})[lang]+'　·　'+(s===1?'100%':'实机截图比例 '+(s*100).toFixed(2)+'%'),'font-weight:600;margin:8px 0 3px');
     const wrap=add(document.body,'','height:'+54*s+'px;'+(show?'':'display:none'));
     const strip=add(wrap,'','position:relative;transform-origin:top left;transform:scale('+s+');width:1280px;height:54px');
     const widths=[];
     for(const o of headers){
      const txt=lang==='en'&&o.ID===c.title?c.after:o.Text;
      const w=o.Geometry.Rect.Right;
      const font=o.FontWeight+' '+o.FontSize+'px "'+o.FontFamily+'"';
      context.font=font;
      const measured=context.measureText(txt);
      const selected=o.Location.X===802;
      const card=add(strip,'','position:absolute;left:'+(o.Location.X-14)+'px;top:0;width:'+(w+28)+'px;height:48px;background:#fff');
      add(card,txt,'position:absolute;left:14px;top:12px;height:24px;width:'+w+'px;white-space:nowrap;overflow:hidden;font:'+font+';line-height:24px;color:#526365;'+(selected?'outline:1px dashed '+(lang==='old'?'#bb604a':'#007d80'):''));
      widths.push({id:o.ID,text:txt,x:o.Location.X,available:w,advance:measured.width,ink:measured.actualBoundingBoxRight,spare:(w-measured.width)*s});
     }
     stats.push({model:c.model,host:c.host,lang,scale:s,widths});
    }
   }
  }
  return stats;
 },{cases,scale});
}
const rows=await render();
await page.reload();
const fresh=await render();
if(JSON.stringify(rows)!==JSON.stringify(fresh)||rows.length!==42)throw Error('Reload mismatch');
for(const row of rows){
 const focus=row.widths.find(w=>w.x===802);
 if((focus.spare<0)!==(row.lang==='old'))throw Error('Unexpected caption measurement');
}
console.log(rows.length,'layout cases match after reload');
await fs.writeFile(dir+'layout.json',JSON.stringify({offline:true,reloadEqual:true,rows},null,2),{flag:'wx'});
console.log(await page.screenshot({path:dir+'comparison.png'}));
