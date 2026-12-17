/** Exercise the exact Engineer visibility functions offline. This does not run a PLC or a browser. */
const fs = require("node:fs"), vm=require("node:vm"), path=require("node:path"), crypto=require("node:crypto");
const dir=process.argv[2];
const read=name=>fs.readFileSync(path.join(dir,name),"utf8").replace(/^\uFEFF/,"");
const panel=JSON.parse(read("ng_gatewaypanel.json"));
const js=read("ng_gatewaypanelModule.js");
const ctx={importGlobal(name) {
  if(name!=="g_EH") throw Error(name);
  return {toBoolean:Boolean,equals:(x,y)=>x===y,notEquals:(x,y)=>x!==y};
}};
vm.runInNewContext(js,ctx,{timeout:1500,codeGeneration:{strings:false,wasm:false}});
const native=ctx.symnG_GatewayPanelModule;
function visible(obj,values) {
 const get=k=>{if(!Object.hasOwn(values,k))throw Error(k);return values[k]};
 for(const d of obj.Dynamics||[]) {
   if(d.Type!=="VisibilityDynamic")continue;
   if(!d.IsEnabled||d.ChangeWhen!=="True") throw Error("unknown condition");
   const hide=d.Script?native[d.Script.Name](...d.Script.Parameters.map(p=>get(p.Variable))):get(d.Variable);
   if(hide)return false;
 }
 return true;
}
const result={nativeModuleSha256:crypto.createHash("sha256").update(js).digest("hex"),
  objects:panel.Objects.length,actions:panel.Objects.flatMap(o=>o.Actions||[]).length,
  runtime:"Engineer functions with typed offline inputs and three comparison helpers",states:0,collisions:[],examples:[]};
const reached=new Set(),commands=new Set();
for(let view=0;view<=16;view++)for(let flags=0;flags<32;flags++)for(let kind=1;kind<=2;kind++){
 const values={"HMI.View":view,"HMI.English":!!(flags&1),"HMI.Managed":!!(flags&2),
  "HMI.Advanced":!!(flags&4),"HMI.ClearOnMaintenance":!!(flags&8),"HMI.DeleteKind":kind};
 for(let i=1;i<=8;i++)for(let prefix of ["Device","Point"])values["HMI."+prefix+"Row"+i]=flags&16?"active":"";
 const active=panel.Objects.filter(o=>visible(o,values)), buttons=active.filter(o=>o.Actions?.length);
 const centers=new Map();
 for(const o of buttons) {
  reached.add(o.ID);
  const a=o.Actions[0]; if(a.DestinationVariable==="GW_Nav") commands.add(+a.SourceConstant);
  const box=o.Geometry.Rect,key=[o.Location.X+box.Right/2,o.Location.Y+box.Bottom/2].join(",");
  if(centers.has(key))result.collisions.push([view,flags,kind,centers.get(key),o.ID]);
  centers.set(key,o.ID);
 }
 if(flags===16||flags===17)if(kind===1)result.examples.push({view,english:values["HMI.English"],objects:active.length,buttons:buttons.map(o=>o.ID)});
 result.states++;
}
result.reachedButtons=reached.size;result.nav=[...commands].sort((a,b)=>a-b);
result.missing=panel.Objects.filter(o=>o.Actions?.length&&!reached.has(o.ID)).map(o=>o.ID);
fs.writeFileSync(process.argv[3],JSON.stringify(result,null,2));
console.log(result.states,result.reachedButtons,result.nav.length,result.collisions.length,result.missing.slice(0,6));
if(result.actions!==188||result.objects!==507||result.collisions.length||result.missing.length)process.exitCode=1;
