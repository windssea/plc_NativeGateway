"""Run the published snapshot section with independent active and durable test records."""
from pathlib import Path
from types import SimpleNamespace as Obj
from hashlib import sha256
from zipfile import ZipFile
from copy import deepcopy
import sys; sys.path.insert(0,str(Path.cwd()/'tools'))
from test_ng_session import compile_scan, ScanReturn
import re, sys, json
p=Path(sys.argv[1])
digest=sha256(p.read_bytes()).hexdigest()
if digest not in {'a8ba0f3fde30b8fe3ba24c99e14bb3ddc0812f215018b104d517977540048108','4c22c3853fd1893435fe82bd573dcff745b131555a7173cefa3b7f2511c4e356','c305d18143eda16ce3d12a1e54e4e59735c2d95d9a2c65ce10599ea187db918b','5e059d47b785bfe3e7bf6ea48e1279cd7b7d5affe2eb6a6fde854526f67e605c','0fc85e423f926df1e68e3c10a05dab71cf4813658d948e8dfd42d65330325796','6a8313fe800a74c163c04f9bdf9a6e22ef9db21488c1e8922a9bdf461d72929c','b7f99dd18201fab532dc3827800d16f3652557795e6654b0b0d9a3ea085f90d0','da5e41e7364945c0a7851878bc112b8fa81ff93a661bacc257b544a31e318fa3',
                  'fa5dfebd8e8de1cfab85cf7e4d0cca29809cffb8601fd5852ff9ebc77090485e'}:
    raise ValueError('Review library before executing a translated worksheet')
with ZipFile(p) as z:
    st=z.read(next(n for n in z.namelist() if '/NG_Core.pou/' in n and n.endswith('.st'))).decode('utf-8-sig').replace('\r\n','\n')
    def worksheet(name):
        return z.read(next(n for n in z.namelist() if '/'+name+'.pou/' in n and n.endswith('.st'))).decode('utf-8-sig').replace('\r\n','\n')
    diagnostics=worksheet('NG_Diagnostics').split('IF NOT Force')[0]
    counters=worksheet('NG_CheckCounters')
    boot_aware='SnapshotBootAccountingComplete' in st
    if boot_aware:
        all_st='\n'.join(z.read(n).decode('utf-8-sig') for n in z.namelist() if n.endswith('.st'))
        assert all_st.count('Buffer.AccountingComplete:=FALSE;')==14
        assert all_st.count('Buffer.AccountingComplete:=FALSE; Buffer.BootAccountingComplete:=FALSE;')==13
        assert 'BootAccountingComplete:=TRUE' not in all_st
init=st[:st.index('IF NOT StartLatched')]
body=st[st.rindex('Ready:=StartupReady AND Initialized;'):].split('Running:=Enable AND Ready;')[0]
code,names,strings=compile_scan(init+body)
def snapshot(**params):
    active=Obj(Version=45,MessageId='current',enabled=False,PointCount=3,DeviceCount=2)
    durable=Obj(Generation=180,Config=Obj(Version=45,MessageId='current',enabled=False),
                Bootstrap=Obj(GatewayId='isolate'),HasHubBaseline=True,HubConfig=Obj(Version=45),LocalChanges=False)
    store=Obj(Ready=True,Busy=False,Error=False,NeedsMigration=False,Active=durable)
    ns=dict.fromkeys(names,0)
    ns.update({f'__lit{i}':s for i,s in enumerate(strings)})
    ns.update(clone=deepcopy,LEN=len,MID=lambda s,l,i:s[i-1:i-1+l],StartupReady=True,Initialized=True,Enable=True,
              BootId='fixture-01',StartupFault=False,CaptureFault=False,StorageFault=False,Store=store,Save=False,SaveReason=0,PendingCommandId=0,
              Active=active,Durable=durable,SnapshotBroker=Obj(GatewayId=''),CaptureBuffer=Obj(SourceSweepEnabled=False,AccountingComplete=not boot_aware,RestartLossUnknown=True,DiagnosticInitialized=True,BootAccountingComplete=True,CounterOverflow=False,LayoutValid=True,CaptureStopped=False,
              IngressCount=0,OwnedCount=0,NextSampleSeq=700,SamplingGeneration=3,KnownUnsentEventsTotal=0,
              TimeInvalidEventsTotal=0,CaptureOverflowEventsTotal=0,UncertainDeliveryEventsTotal=0,UndecidedLostEventsTotal=0),
              Delivery=Obj(AckBusy=False),Sequence=500,
              Bootstrap=Obj(GatewayId='isolate',BrokerUri='tcp://isolated',ClientId='isolate',UserName='',UtcOffsetMinutes=0),
              Meters=[],Samples=[],TimeMode=True,NativeClock=Obj(TimeValid=True,SyncAgeMs=321),ScanReturn=ScanReturn)
    for key,value in params.items():
        if key.startswith('capture_'):setattr(ns['CaptureBuffer'],key[8:],value)
        elif key.startswith('store_'): setattr(store,key[6:],value)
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
assert not good['SnapshotSourceSweepEnabled'] and good['SyncAgeMs']==321
assert good['AgentVersionTag']=='"agentVersion":"'+good['AgentVersion']+'"'
for key,bad in [('StartupReady',False),('Initialized',False),('Enable',False),('BootId',''),('StartupFault',True)]:
    row=snapshot(**{key:bad})
    assert not row['SnapshotValid'] and not row['SnapshotStoredValid'] and row['SnapshotBootId']==''
for key,bad in [('store_Ready',False),('generation',0),('store_Busy',True),('store_Error',True),('store_NeedsMigration',True),('Save',True),('SaveReason',1),('PendingCommandId',1)]:
    row=snapshot(**{key:bad})
    assert not row['SnapshotStoredValid'] and not row['verified']
for key,bad in [('config_Version',44),('config_MessageId','other'),('config_enabled',True)]:
    row=snapshot(**{key:bad})
    assert row['SnapshotStoredValid'] and not row['verified']

def drained(a,b,seconds,receipts):
    for r in a,b:
        if r.get('PendingBatches',0) or (boot_aware and not r['SnapshotBootAccountingComplete']):return False
        if not all(r[k] for k in ('SnapshotValid','SnapshotDrainValid','SnapshotStoredValid')):return False
        if any(r[k] for k in ('SnapshotSourceSweepEnabled','SnapshotStoredEnabled','SnapshotIngressCount','SnapshotOwnedCount','SnapshotAckBusy')):return False
    keys=['BootId','ActiveVersion','StoredVersion','StoredMessageId','Generation','NextSampleSeq','SamplingGeneration','KnownUnsentEventsTotal','TimeInvalidEventsTotal','CaptureOverflowEventsTotal','UncertainDeliveryEventsTotal','UndecidedLostEventsTotal','Sequence']
    return seconds>=30 and all(a['Snapshot'+k]==b['Snapshot'+k] for k in keys) and receipts==b['SnapshotSequence']
assert drained(good,snapshot(),30,500)
cases=[dict(StorageFault=True),dict(CaptureFault=True),dict(generation=181),dict(Enable=False),dict(StartupReady=False),dict(Initialized=False),dict(StartupFault=True),dict(BootId=''),dict(store_Busy=True),dict(store_Error=True),dict(BootId='other'),dict(Sequence=501),
       dict(Delivery=Obj(AckBusy=True)),dict(config_Version=44),dict(capture_AccountingComplete=False),
       dict(capture_LayoutValid=False),dict(capture_CaptureStopped=True),dict(capture_SourceSweepEnabled=True)]
for n in ['IngressCount','OwnedCount','NextSampleSeq','SamplingGeneration','KnownUnsentEventsTotal','TimeInvalidEventsTotal','CaptureOverflowEventsTotal','UncertainDeliveryEventsTotal','UndecidedLostEventsTotal']:
    cases.append({'capture_'+n:1})
if boot_aware:
    cases.remove(dict(capture_AccountingComplete=False))
    cases.extend([dict(capture_BootAccountingComplete=False),dict(capture_CounterOverflow=True),
                  dict(capture_DiagnosticInitialized=False),dict(PendingBatches=1)])
    assert good['SnapshotRestartLossUnknown'] and good['SnapshotBootAccountingComplete']
for case in cases:assert not drained(good,snapshot(**case),30,500),case
assert not drained(good,snapshot(),29,500) and not drained(good,snapshot(),30,499)
print(json.dumps(dict(positive=1,rejected=len(cases)+2,sha256=digest,mode='translated snapshot ST with RAM inputs and simulated receipt count; no real drain'),indent=2))


def apply(text,env):
    code,names,strings=compile_scan(text)
    env.update({f'__lit{i}':s for i,s in enumerate(strings)})
    try:exec(code,env)
    except ScanReturn:pass

drop=st[st.index("SnapshotDrainValid:=FALSE; SnapshotValid:=FALSE; SnapshotStoredValid:=FALSE;"):st.index("RETURN;")]
assert st.count(drop+'RETURN;')==st.count('RETURN;')==8
for block in st.split('RETURN;')[:-1]:
    state=good.copy()
    apply(block[-len(drop):]+'RETURN;',state)
    assert not any(state[k] for k in ('SnapshotDrainValid','SnapshotValid','SnapshotBootId','SnapshotActiveVersion','SnapshotStoredValid','SnapshotStoredVersion','SnapshotStoredMessageId','SnapshotPointCount','SnapshotDeviceCount','SnapshotSourceSweepEnabled','SnapshotStoredEnabled','VerifiedUtcMs'))
class Watched(dict):
    changes=[]
    def __setitem__(self,k,v):
        if k in ('SnapshotValid','SnapshotStoredValid','SnapshotBootId','SnapshotStoredMessageId','SnapshotActiveVersion','SnapshotDeviceCount','SnapshotPointCount','SnapshotStoredVersion') and v!=self.get(k):
            self.changes.append(k)
        super().__setitem__(k,v)
w=Watched(good)
for i in range(1000):exec(code,w)
assert not w.changes,w.changes[:4]
w['Enable']=False
exec(code,w)
assert not w["SnapshotDrainValid"] and not w['SnapshotValid'] and not w['SnapshotBootId'] and not w['SnapshotStoredValid']
w['Enable']=True
exec(code,w)
assert w['SnapshotValid'] and w['SnapshotBootId']=='fixture-01' and w['SnapshotStoredValid']
print('1000 stable scans, 8 exits, disable and re-enable passed')

w['BootId']='fixture-02'
w['Durable'].Generation+=1
w['Active'].Version=46
exec(code,w)
assert not w['SnapshotDrainValid'] and not drained(good,w,30,500)
w['Store'].Active.Config.Version=46
exec(code,w)
assert w['SnapshotDrainValid'] and w['SnapshotBootId']=='fixture-02' and not drained(good,w,30,500)
print('mixed versions blocked; reboot cannot reuse prior watermarks')



if boot_aware:
    for fail_before_init in (False,True):
        buf=deepcopy(good['CaptureBuffer'])
        buf.DiagnosticInitialized=False
        buf.AccountingComplete=True
        buf.GapRecordsTotal=0
        buf.Diagnostics=Obj(LastGap=Obj())
        env=dict(Buffer=buf,clone=deepcopy,NG_SafeAdd=lambda a,b:a+b)
        fail=counters[counters.index('IF Buffer.CounterOverflow'):]
        if fail_before_init:
            buf.CounterOverflow=True
            apply(fail,env)
            buf.CounterOverflow=False
        apply(diagnostics,env)
        assert buf.RestartLossUnknown and not buf.AccountingComplete and buf.GapRecordsTotal==1
        assert buf.BootAccountingComplete== (not fail_before_init)
        state=snapshot(CaptureBuffer=buf)
        assert state['SnapshotRestartLossUnknown'] and state['SnapshotDrainValid']==(not fail_before_init)
        buf.UndecidedLostEventsTotal=1
        apply(fail,env)
        buf.UndecidedLostEventsTotal=0
        apply(diagnostics,env)
        assert not buf.BootAccountingComplete and not snapshot(CaptureBuffer=buf)['SnapshotDrainValid']
    print('History retained, healthy boot accepted, same-scan and later faults latched, pending rejected')
else:
    assert not snapshot(capture_AccountingComplete=False)['SnapshotDrainValid']
    print('Old snapshot positive case is synthetic only; real startup leaves AccountingComplete false')
