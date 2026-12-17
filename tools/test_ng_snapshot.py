"""Run the published snapshot section with independent active and durable test records."""
from pathlib import Path
from types import SimpleNamespace as Obj
from hashlib import sha256
from zipfile import ZipFile
from copy import deepcopy
from test_ng_session import compile_scan, ScanReturn
import re, sys, json
p=Path(sys.argv[1])
digest=sha256(p.read_bytes()).hexdigest()
if digest not in {'6a8313fe800a74c163c04f9bdf9a6e22ef9db21488c1e8922a9bdf461d72929c','b7f99dd18201fab532dc3827800d16f3652557795e6654b0b0d9a3ea085f90d0','da5e41e7364945c0a7851878bc112b8fa81ff93a661bacc257b544a31e318fa3',
                  'fa5dfebd8e8de1cfab85cf7e4d0cca29809cffb8601fd5852ff9ebc77090485e'}:
    raise ValueError('Review library before executing a translated worksheet')
with ZipFile(p) as z:
    st=z.read(next(n for n in z.namelist() if '/NG_Core.pou/' in n and n.endswith('.st'))).decode('utf-8-sig').replace('\r\n','\n')
init=st[:st.index('IF NOT StartLatched')]
body=st[st.rindex('Ready:=StartupReady AND Initialized;'):].split('Running:=Enable AND Ready;')[0]
code,names,strings=compile_scan(init+body)
def snapshot(**params):
    active=Obj(Version=45,MessageId='current',enabled=True,PointCount=3,DeviceCount=2)
    durable=Obj(Generation=180,Config=Obj(Version=45,MessageId='current',enabled=True),
                Bootstrap=Obj(GatewayId='isolate'),HasHubBaseline=True,HubConfig=Obj(Version=45),LocalChanges=False)
    store=Obj(Ready=True,Busy=False,Error=False,NeedsMigration=False,Active=durable)
    ns=dict.fromkeys(names,0)
    ns.update({f'__lit{i}':s for i,s in enumerate(strings)})
    ns.update(clone=deepcopy,LEN=len,MID=lambda s,l,i:s[i-1:i-1+l],StartupReady=True,Initialized=True,Enable=True,
              BootId='fixture-01',StartupFault=False,Store=store,Save=False,SaveReason=0,PendingCommandId=0,
              Active=active,Durable=durable,SnapshotBroker=Obj(GatewayId=''),CaptureBuffer=Obj(SourceSweepEnabled=True),
              Bootstrap=Obj(GatewayId='isolate',BrokerUri='tcp://isolated',ClientId='isolate',UserName='',UtcOffsetMinutes=0),
              Meters=[],Samples=[],TimeMode=True,NativeClock=Obj(TimeValid=True,SyncAgeMs=321),ScanReturn=ScanReturn)
    for key,value in params.items():
        if key.startswith('store_'): setattr(store,key[6:],value)
        elif key.startswith('config_'): setattr(durable.Config,key[7:],value)
        elif key=='generation': durable.Generation=value
        else: ns[key]=value
    exec(code,ns)
    ns['verified']=ns['SnapshotValid'] and ns['SnapshotStoredValid'] and (
        ns['SnapshotActiveVersion'],ns['SnapshotConfig'].MessageId,ns['SnapshotConfig'].enabled)==(
        ns['SnapshotStoredVersion'],ns['SnapshotStoredMessageId'],ns['SnapshotStoredEnabled'])
    return ns
good=snapshot()
assert good['verified'] and good['SnapshotBootId']=='fixture-01' and good['SnapshotDeviceCount']==2 and good['SnapshotPointCount']==3
assert good['SnapshotSourceSweepEnabled'] and good['SyncAgeMs']==321
assert good['AgentVersionTag']=='"agentVersion":"'+good['AgentVersion']+'"'
for key,bad in [('StartupReady',False),('Initialized',False),('Enable',False),('BootId',''),('StartupFault',True)]:
    row=snapshot(**{key:bad})
    assert not row['SnapshotValid'] and not row['SnapshotStoredValid'] and row['SnapshotBootId']==''
for key,bad in [('store_Ready',False),('generation',0),('store_Busy',True),('store_Error',True),('store_NeedsMigration',True),('Save',True),('SaveReason',1),('PendingCommandId',1)]:
    row=snapshot(**{key:bad})
    assert not row['SnapshotStoredValid'] and not row['verified']
for key,bad in [('config_Version',44),('config_MessageId','other'),('config_enabled',False)]:
    row=snapshot(**{key:bad})
    assert row['SnapshotStoredValid'] and not row['verified']
print(json.dumps(dict(sha256=digest,version=good['AgentVersion'],valid=True,invalid_runtime=5,invalid_store=8,
    divergent_store=3,mode='published ST snapshot with isolated RAM inputs; no controller'),indent=2))

