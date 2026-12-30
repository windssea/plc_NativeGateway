"""Run the published snapshot section with independent active and durable test records."""
from pathlib import Path
from types import SimpleNamespace as Obj
from hashlib import sha256
from zipfile import ZipFile
from copy import deepcopy
import sys; sys.path.insert(0,str(Path.cwd()/'tools'))
from test_ng_session import compile_scan, ScanReturn
from ng_drain import quiet, reconciled
import re, sys, json
if not __debug__:raise RuntimeError('Assertions required for offline evidence checks')
p=Path(sys.argv[1])
digest=sha256(p.read_bytes()).hexdigest()
if digest not in {'a3aaa2605a339fd63a65284d6885c56da76e9e3b6f73354bad4a2324edf5bc46',
                  'a6f856da3935c7f588eb4b595226fb9048707fd0c3fb36e6fe482b86efcf6fec',
                  '55e3c795852694a0d667a57cf460c2b1806b2e651b5027fa6fe8e3727085a9f5',
                  '02b970f46aac2dd72b0c22e3bf4a4ef69fe2cfb8850619a9bc10ffb58f710d2f',
                  '5b3c20e015d0113fb674f381535b6c7e117954df965ded3b4a8e1e1f9453d69a',
                  'a8ba0f3fde30b8fe3ba24c99e14bb3ddc0812f215018b104d517977540048108','4c22c3853fd1893435fe82bd573dcff745b131555a7173cefa3b7f2511c4e356','c305d18143eda16ce3d12a1e54e4e59735c2d95d9a2c65ce10599ea187db918b','5e059d47b785bfe3e7bf6ea48e1279cd7b7d5affe2eb6a6fde854526f67e605c','0fc85e423f926df1e68e3c10a05dab71cf4813658d948e8dfd42d65330325796','6a8313fe800a74c163c04f9bdf9a6e22ef9db21488c1e8922a9bdf461d72929c','b7f99dd18201fab532dc3827800d16f3652557795e6654b0b0d9a3ea085f90d0','da5e41e7364945c0a7851878bc112b8fa81ff93a661bacc257b544a31e318fa3',
                  'fa5dfebd8e8de1cfab85cf7e4d0cca29809cffb8601fd5852ff9ebc77090485e',
                  'de6f3adcfed517cee8dda81cf966221f62e7bbc8e74fcfedcf3a52776de0edc6',
                  '7cd501d776181f5058b50c35212766f5a00060bb4d3311f45f22dd830968bc34',
                  '0a705d5e612c7661f1fa26528358316a48652fc558f485934c00ec491cbf5672'}:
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
                Bootstrap=Obj(GatewayId='isolate'),HasHubBaseline=True,HubConfig=deepcopy(active),LocalChanges=False)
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

# Synthetic evidence only. Never infer the expected samples or receipts from the sent table.
def source_values(i):
    return dict(deviceId='d-1',pointId='p-1',value=min(i,500),quality='GOOD',timestamp=1700000000000+i)

# Independent source ledger: change-only, deadband zero, 500 changes followed by 200 repeats.
source=tuple((i,i if i<=500 else None,0 if i<=500 else None,source_values(i)) for i in range(1,701))
def payload(i):
    body=dict(schemaVersion=1,gatewayId='isolate',timestamp=1700000002000+i,messageId=f'd-fixture-01-{i}',
              bootId='fixture-01',sequence=i,configVersion=45,values=[source_values(i)])
    return json.dumps(body,separators=(',',':')).encode()

def key(i):
    return ('isolate',f'd-fixture-01-{i}')

wire={key(i):payload(i) for i in range(1,501)}
sent={k:sha256(raw).hexdigest() for k,raw in wire.items()}
receipt_file=Path(__file__).with_name('ng_drain_fixture_receipts.csv')
receipt_text=receipt_file.read_text(encoding='ascii')
assert sha256(receipt_text.encode()).hexdigest()=='46d5927ef103dc47343d1f124152e66c3ba2917b226da1cdd1dbd75d338060a3'
receipt_rows=[line.split(',') for line in receipt_text.splitlines()[1:]]
receipts={(gateway,mid):digest for gateway,mid,digest in receipt_rows}
assert len(receipt_rows)==len(receipts)==500
mapping={key(i):(i,) for i in range(1,501)}

proof=dict(bootId='fixture-01',batches=500,captured=700,stored=500,eligible=500,filtered=200,
           cohortComplete=True,wire=wire,associations=mapping)
# Frozen scope: isolate / fixture-01 / 45 / current / generations 180,3 / sample 700 / batch 500.
source_pin='cb4a93e27d7ed1579cfc77fe8dc887cec8f490c1f26162a5cf66b4f007fbe7b8'

def drained(a,b,seconds,sent,receipts,cohort):
    if not boot_aware or not isinstance(receipts,dict):return False
    if any(receipts.get((gw,mid))!=digest for gw,mid,digest in receipt_rows):return False
    return reconciled(a,b,seconds,sent,receipts,cohort,source,source_pin)

# Make the no-gap, prior-boot and pending-batch evidence explicit in the positive fixture.
def clean(**changes):
    return snapshot(**({'capture_RestartLossUnknown':False,'PendingBatches':0}|changes))

first=clean()
assert not drained(good,snapshot(),30,sent,receipts,proof)
if boot_aware:
    assert drained(first,clean(),30,sent,receipts,proof)
    for name in ('Durable','Store'):
        for field,wrong in [('LocalChanges',True),('HasHubBaseline',False),
                            ('HubConfig',Obj(Version=46,MessageId='current',enabled=False)),
                            ('HubConfig',Obj(Version=45,MessageId='other',enabled=False)),
                            ('HubConfig',Obj(Version=45,enabled=False)),
                            ('HubConfig',Obj(Version=45,MessageId='current',enabled=True)),
                            ('HubConfig',Obj()),('Generation',181),('Bootstrap',Obj(GatewayId='other'))]:
            for missing in (True,False):
                rows = [clean(),clean()]
                for row in rows:
                    row['Store'].Active=deepcopy(row['Store'].Active)
                    target=row['Durable'] if name=='Durable' else row['Store'].Active
                    if missing:delattr(target,field)
                    else:setattr(target,field,wrong)
                for a,b in ((first,rows[0]),(rows[1],first),tuple(rows)):
                    assert not drained(a,b,30,sent,receipts,proof),(name,field,missing)
    for change in (dict(generation=181),dict(capture_SamplingGeneration=4),
                   dict(Active=Obj(Version=45,MessageId='new',enabled=False,PointCount=3,DeviceCount=2),config_MessageId='new')):
        assert not drained(clean(**change),clean(**change),30,sent,receipts,proof)
    for invalid in (None,500,{},dict(list(sent.items())[1:]),sent|{key(1):'0'*64}):
        assert not drained(first,clean(),30,sent,invalid,proof)
    for invalid in (sent|{key(500):sent[key(499)]},dict.fromkeys(sent,'0'*64)):
        assert not drained(first,clean(),30,invalid,invalid.copy(),proof)
    for incomplete in (None,{},proof|dict(filtered=199),proof|dict(bootId='other'),proof|dict(cohortComplete=False),
                       proof|dict(stored=700,eligible=700,filtered=0),proof|dict(wire={}),proof|dict(associations={}),
                       proof|dict(associations=mapping|{key(500):(499,)}),
                       proof|dict(associations=mapping|{key(500):(501,)}),
                       proof|dict(wire=wire|{key(500):wire[key(499)]})):
        assert not drained(first,clean(),30,sent,receipts,incomplete)
    # Even a freshly rehashed payload plus matching corrupted receipt cannot change the source.
    original=wire[key(500)]
    for bad in (original.replace(b'"value":500',b'"value":499'),
                original.replace(b'"value":500',b'"value":499,"value":500'),
                original.replace(b'"sequence":500',b'"sequence":500,"sequence":500'),
                original.replace(b'1700000002500',b'1700000002501'),original+b' '):
        changed=sent|{key(500):sha256(bad).hexdigest()}
        forged=proof|dict(wire=wire|{key(500):bad})
        assert not reconciled(first,clean(),30,changed,changed.copy(),forged,source,source_pin)
    assert not reconciled(first,clean(),30,sent,receipts,proof,source[:499]+(source[498],)+source[500:],source_pin)
    for field in ('KnownUnsentEventsTotal','UncertainDeliveryEventsTotal','TimeInvalidEventsTotal',
                  'CaptureOverflowEventsTotal','UndecidedLostEventsTotal'):
        loss={'capture_'+field:1}
        assert not drained(clean(**loss),clean(**loss),30,sent,receipts,proof)
    for field in ('SnapshotOwnedCount','PendingBatches','SnapshotSequence','SnapshotBootAccountingComplete',
                  'SnapshotGeneration','SnapshotSamplingGeneration','SnapshotBroker','SnapshotConfig',
                  'SnapshotStoredMessageId','SnapshotBootId','SnapshotNextSampleSeq','SnapshotHubVersion'):
        partial=first.copy()
        del partial[field]
        assert not drained(partial,partial,30,sent,receipts,proof)
    for field,value in [('BootId','other'),('SnapshotLocalChanges',True),('HasHubBaseline',False)]:
        partial=first|{field:value}
        assert not drained(partial,partial,30,sent,receipts,proof)
    assert not quiet(first,clean(capture_RestartLossUnknown=True),30)
    assert not quiet(first,clean(),29)
    print('Rejected inconsistent or missing Durable/Store.Active HubConfig.MessageId, sample substitution, zero hashes, false filtering, losses, missing evidence and unknown restart.')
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
for case in cases:assert not quiet(first,clean(**case),30),case
print(json.dumps(dict(positive=int(boot_aware),snapshot_rejections=len(cases),sha256=digest,
    mode='synthetic RAM and batch hashes only',package_change_authorized=False),indent=2))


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
assert not w['SnapshotDrainValid'] and not quiet(first,w,30)
w['Store'].Active.Config.Version=46
exec(code,w)
assert w['SnapshotDrainValid'] and w['SnapshotBootId']=='fixture-02' and not quiet(first,w,30)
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
