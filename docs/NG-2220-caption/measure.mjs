const task=await createTaskSpace('NG2220 queue label offline 20261230');
const page=task.page('p1');
await page.goto('about:blank');
const {readFile,writeFile}=await import('node:fs/promises');
const root="D:/work/code/PLCnext-Engineer/";
const index=JSON.parse(await readFile("C:/Users/windssea/ego/AXCF2152-2219-20261230-0119-2be042/observation-index.json","utf8"));
const frames=[];
for(const entry of index.screenshots.filter(e=>e.path.includes('/Agent-'))){
 frames.push({name:entry.path.split('/').pop(),png:(await readFile(entry.path)).toString("base64")});
}
const read=async name=>JSON.parse(await readFile(root+"projects/releases/AXCF2152/native-0.8.11-dev.d5a632e443479893/PCWE/Services/Ehmi/ehmi/"+name+".json","utf8"));
const agent=await read("agent"), panel=await read("ng_gatewaypanel");
const labels=panel.Objects.filter(o=>['NG4_32','NG4_40','NG4_43','NG4_44','NG4_48'].includes(o.ID));
const result=await page.evaluate(async({frames,labels,size})=>{
 document.title='Queue caption · offline measurement';
 const o=labels.find(o=>o.ID==='NG4_44'), rect=o.Geometry.Rect;
 const length=rect.Right-rect.Left-o.TextMarginLeft-o.TextMarginRight;
 const font=o.FontWeight+' '+o.FontSize+'px "'+o.FontFamily+'"';
 const sample=document.createElement('span');
 sample.id="measure";sample.style.font=font;
 sample.textContent=o.Text; document.body.append(sample);
 await document.fonts.ready;
 const c=document.createElement('canvas'), ctx=c.getContext('2d',{willReadFrequently:true});
 ctx.font=font;
 const widths={};
 for(const t of [...labels.map(o=>o.Text),'Awaiting storage / batc','Awaiting storage / batch','Pending batches']){
  sample.textContent=t;
  const m=ctx.measureText(t);
  widths[t]={canvas:m.width,dom:sample.getBoundingClientRect().width,rightInk:m.actualBoundingBoxRight,spare:length-m.width};
 }
 sample.textContent=o.Text;
 const rows=[];
 for(const frame of frames){
  const im=new Image();im.src='data:image/png;base64,'+frame.png; await im.decode();
  c.width=im.width;c.height=im.height;ctx.drawImage(im,0,0);
  const scale=Math.min(im.width/size.Width,im.height/size.Height);
  const left=(im.width-size.Width*scale)/2;
  const x=left+scale*(o.Location.X+o.TextMarginLeft), right=x+scale*length;
  const y=scale*o.Location.Y,bottom=y+scale*rect.Bottom;
  const pixels=ctx.getImageData(0,0,c.width,c.height).data;
  const ink=[];
  for(let i=Math.floor(x)-3;i<=Math.ceil(right)+7;i++){
    const col=[];
    for(let j=Math.ceil(y);j<Math.floor(bottom);j++)if(pixels[4*(j*c.width+i)]<220)col.push(j);
    if(col.length)ink.push([i,col]);
  }
  rows.push({name:frame.name,width:im.width,height:im.height,scale,left,x,right,y,bottom,inkStart:ink[0][0],inkEnd:ink.at(-1)[0],tail:ink.slice(-6),
    oldEnd:x+widths[o.Text].canvas*scale,newEnd:x+widths['Pending batches'].canvas*scale});
 }
 return {font,length,widths,rows};
},{frames,labels,size:agent.Size});
await page.cdp('DOM.enable');await page.cdp('CSS.enable');
const {root:doc}=await page.cdp('DOM.getDocument',{depth:1});
const node=await page.cdp('DOM.querySelector',{nodeId:doc.nodeId,selector:'#measure'});
result.fonts=(await page.cdp('CSS.getPlatformFontsForNode',{nodeId:node.nodeId})).fonts;
console.log(result.fonts,result.widths,result.rows.map(({name,x,right,inkEnd,oldEnd,newEnd})=>({name,x,right,inkEnd,oldEnd,newEnd})));
await writeFile(root+'docs/NG-2220-caption/measurement.json',JSON.stringify(result,null,2),{flag:'wx'});
