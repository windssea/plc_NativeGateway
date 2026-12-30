"""R02 differential tests. Translate exact ST from pinned archives, in simulated RAM only."""
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace as O

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from ng_common import ROOT, PINS, pinned, worksheets
from ng_drain import quiet
from prepare_ng_r02 import folder, inputs, parent, PARENTS
from test_ng_088_matrix import translate
from test_ng_session import compile_scan
from test_ng_replay import Digest

if not __debug__:
    raise RuntimeError('Assertions required')

# SHA gates precede translation of every archive. No fixture authorizes changeover.
CANDIDATES = {
    '2152': ('ad571278ba7aa1a95c6ed49f71fecb25329c9716dbd38b95ea3675eb193a79b3',
             'f32083166292ced31c6590fc4b4848cbbe4ffb8b01d011485f3b9c352e9f2001',
             '6b5d12f4fd07e125bd39fdd2cc70f0b9ba684081a958681dc33044316ad62cbd'),
    '1252': ('a8d9af6377d60c7acb3a217503909e92192b08e52f876afa5b3472de78ac0fcd',
             'd152ad409e728e896ad63257cefc26e6b453be17f16ead5e4fa6454588a2e195',
             '7530b55f61b73f0840143925eff7e56b9fb505938369d64497f7bef05724b33e'),
}


def historical(path):
    # Run the original suite as-is, including its library allowlist and receipt checks.
    argv = sys.argv
    try:
        sys.argv = ['test_ng_drain.py',str(path)]
        with redirect_stdout(io.StringIO()):
            return runpy.run_path(str(ROOT/'tools/test_ng_drain.py'))
    finally:
        sys.argv = argv


def snapshots(st, suite, revised):
    text = st['NG_Core']
    body = text[:text.index('IF NOT StartLatched')] + text[text.rindex('Ready:=StartupReady AND Initialized;'):].split('Running:=Enable AND Ready;')[0]
    code, _, literals = compile_scan(body)

    def scan(**kw):
        # Reuse only test inputs. Make stored and RAM copies independent BEFORE the scan.
        row = suite['clean'](**kw)
        row['Store'].Active = deepcopy(row['Store'].Active)
        assert row['Durable'].HubConfig is not row['Store'].Active.HubConfig
        row.update({f'__lit{i}':s for i,s in enumerate(literals)})
        row['SnapshotGeneration'] = 0
        row['SnapshotDrainValid'] = False
        exec(code,row)
        return row

    def reconciles(x):
        return suite['drained'](x,x,30,suite['sent'],suite['receipts'],suite['proof'])

    good = scan()
    assert good['SnapshotDrainValid'] and good['verified'] and quiet(good,good,30) and reconciles(good)
    results = {}
    for side in ('Store','Durable'):
        for name, attr, bad in [('HubConfig','MessageId','other'),('HubConfig','MessageId',''),
                                ('HubConfig','Version',46),('HubConfig','enabled',True),
                                ('Config','MessageId','other'),('Config','Version',46),('Config','enabled',True),
                                ('','LocalChanges',True),('','HasHubBaseline',False)]:
            x = scan()
            target = x['Store'].Active if side=='Store' else x['Durable']
            if name:
                target = getattr(target,name)
            setattr(target,attr,bad)
            exec(code,x)
            x['verified'] = x['SnapshotValid'] and x['SnapshotStoredValid'] and (
                x['SnapshotActiveVersion'],x['SnapshotConfig'].MessageId,x['SnapshotConfig'].enabled)==(
                x['SnapshotStoredVersion'],x['SnapshotStoredMessageId'],x['SnapshotStoredEnabled'])
            if name=='HubConfig' and side=='Store':
                # The historical fixture only compares Config, never HubConfig.
                assert x['verified'] and x['SnapshotDrainValid']==(not revised)
                results[attr+'='+repr(bad)] = [x['SnapshotDrainValid'],x['verified'],quiet(x,x,30),reconciles(x)]
                if not revised:
                    first = suite['clean'](store_Active=deepcopy(x['Store'].Active))
                    assert first['SnapshotDrainValid'] and first['verified']
            if revised:
                assert not x['SnapshotDrainValid'], (side,name,attr,bad)
            assert not quiet(x,x,30) and not reconciles(x)
            delattr(target,attr)  # a missing field is an offline-only case
            assert not quiet(x,x,30) and not reconciles(x)
    if revised:
        for attr,bad in [('MessageId',''),('Version',0)]:
            x = scan()
            for cfg in (x['Active'],x['SnapshotConfig'],x['Durable'].Config,x['Durable'].HubConfig,
                        x['Store'].Active.Config,x['Store'].Active.HubConfig):
                setattr(cfg,attr,bad)
            exec(code,x)
            assert not x['SnapshotDrainValid']
        for case in suite['cases']:
            assert not quiet(good,scan(**case),30),case
        # Force generation, sequence and boot to move together in both snapshots.
        # The external ledger must remain independently anchored.
        for change in (dict(generation=181),dict(capture_SamplingGeneration=4),
                       dict(capture_NextSampleSeq=701),dict(Sequence=501),dict(BootId='new')):
            assert not reconciles(scan(**change))
        for _ in range(1000):
            exec(code,good)
            assert good['SnapshotDrainValid']
        for block in text.split('RETURN;')[:-1]:
            assert block.endswith(suite['drop'])
        assert text.count('RETURN;')==8
    return results


def fixture(count=2):
    ids = range(1,count+1)
    payload = 'fixture'
    packets = {i:O(WasSent=False,MessageId='',Length=0,Payload='') for i in range(1,17)}
    packets[1] = O(WasSent=False,MessageId='batch',Payload=payload,Length=len(payload),RetryAtMs=0)
    b = O(HighSlot=count,OwnedCount=count,WorkDeadlineUs=0,IngressCount=0,QueueHead={1:0,2:0},
          BatchOwners={i:O(State=0) for i in range(1,17)},BatchGenerations={1:1},
          BatchRefs={i:i for i in ids},RecordGenerations={i:1 for i in ids},
          BatchRefGenerations={i:1 for i in ids},RecordStates={i:2 for i in ids},
          Records={i:O(ConfigSlot=1,ConfigGeneration=9,SampleSeq=i,PointIndex=1,Flags=0,
                       CompletedMonoMs=1,CapturedUtcMs=0) for i in ids},
          Configs={i:O(References=count,Generation=9,GatewayId='isolate',CaptureBootId='fixture',
                       Config=O(Version=45,DeviceCount=0,Points={1:O(pointId='p')})) for i in range(1,5)},
          FreeSlots={},FreeHead=0,KnownUnsentEventsTotal=0,DroppedUnsentBatches=0,CaptureStopped=False,
          AccountingComplete=True,BootAccountingComplete=True,GapRecordsTotal=0,GapIndex=0,
          Gaps={i:O() for i in range(1,65)},TerminalIndex=0,TerminalRefs={},TerminalRefGenerations={},
          TerminalOwners={i:O(Count=0) for i in range(1,65)},StoredBatchesTotal=0,StoredConfirmedEventsTotal=0,
          UncertainDeliveryEventsTotal=0,UncertainRetainedEvents=0,IsolatedEventsTotal=0,DeadRetainedEvents=0,
          DeadPrunedBatchesTotal=0,TombstonePrunedBatchesTotal=0,CorruptBatchesTotal=0)
    b.BatchOwners[1] = O(State=2,Count=count,ConfigSlot=1,OrderSeq=1,CreatedMs=100,
                         Digest=sha256(payload.encode()).hexdigest())
    return b,packets


def batches(st, revised):
    core = 'NG_Core' in st
    safe = translate(st['NG_SafeAdd'])
    def add(x,y):
        return safe(CounterValue=x,Delta=y).NG_SafeAdd
    free = translate(st['NG_FreeRecord'])
    gap = translate(st['NG_GapLog'],Outcome=0)
    prune = translate(st['NG_PruneTerminal'],Free=free)
    end = translate(st['NG_EndBatch'],Free=free,Gap=gap,Prune=prune,Dropped=0)
    maintain = translate(st['NG_BufferMaintenance'],GateOpen=False,MIN=min,Free=free,EndBatch=end,Prune=prune,Gap=gap)
    for fb in (end,gap,prune,maintain):
        fb.ns['NG_SafeAdd'] = add

    def invoke(b,p,outcome=2,dropped=0):
        end(Slot=1,Buffer=b,Packets=p,Reason=6,Outcome=outcome,NowMs=500,Dropped=dropped)
        return b.DroppedUnsentBatches if core else end.Dropped

    results = {}
    for fault in ('short','duplicate','generation','configGeneration','state','mixed','index','zero',
                  'slot','count','owned','lateDuplicate','lateGeneration'):
        n = 64 if fault.startswith('late') else 2
        b,p = fixture(n)
        if fault=='short': b.Configs[1].References=1
        if fault in ('duplicate','lateDuplicate'): b.BatchRefs[n]=1
        if fault in ('generation','lateGeneration'): b.BatchRefGenerations[n]=2
        if fault=='configGeneration': b.Records[2].ConfigGeneration=8
        if fault=='state': b.RecordStates[2]=1
        if fault=='mixed': b.Records[2].ConfigSlot=2
        if fault=='index': b.BatchRefs[2]=28801
        if fault=='zero': b.BatchRefs[2]=0
        if fault=='slot': b.BatchOwners[1].ConfigSlot=0
        if fault=='count': b.BatchOwners[1].Count=65
        if fault=='owned': b.OwnedCount=1
        old,packets = deepcopy((b,p))
        dropped = invoke(b,p)
        result = [b.BatchOwners[1].Count,b.OwnedCount,b.CaptureStopped,dropped,b.KnownUnsentEventsTotal]
        results[fault] = result
        if revised:
            old.CaptureStopped,old.AccountingComplete = True,False
            old.BootAccountingComplete = not core
            assert (b,p,dropped)==(old,packets,0),fault
        else:
            assert result==([2,1,True,0,2] if core and fault=='short' else [0,1,True,1,2])
            if fault=='duplicate': return results

    for order in ([1,2],list(range(64,0,-1)),[1,64,*range(2,64)]):
        b,p = fixture(len(order))
        b.BatchRefs = dict(enumerate(order,1))
        assert invoke(b,p)==1
        assert b.KnownUnsentEventsTotal==b.GapRecordsTotal==len(order)
        assert b.OwnedCount==b.Configs[1].References==b.BatchOwners[1].State==0
        assert not p[1].MessageId and not b.CaptureStopped
        assert [b.Gaps[i].SampleSeq for i in range(1,len(order)+1)]==order
    for age,full in [(899999,False),(900000,False),(900001,False),(1,True)]:
        for sent in (False,True):
            b,p = fixture()
            p[1].WasSent = sent
            if full: b.HighSlot=b.OwnedCount=28800; b.IngressCount=1
            end.ns['Dropped']=0
            maintain(Buffer=b,Packets=p,NowMs=age+100,Dropped=0)
            removed = full or age>=900000
            assert b.KnownUnsentEventsTotal==2*int(removed and not sent)
            assert b.UncertainDeliveryEventsTotal==2*int(removed and sent)
            assert b.DroppedUnsentBatches+end.Dropped==int(removed and not sent)
            assert not b.CaptureStopped
    b,p = fixture()
    p[1].WasSent=True
    before = deepcopy((b,p))
    assert invoke(b,p)==0 and (b,p)==before
    assert invoke(b,p,3)==0 and b.IsolatedEventsTotal==2
    assert invoke(b,p,5)==0 and b.DeadPrunedBatchesTotal==1 and b.TerminalOwners[1].Count==2
    for sent in (True,False):
        b,p = fixture()
        p[1].WasSent=sent
        b.HighSlot=b.OwnedCount=28800
        b.BatchRefs[2]=1
        b.IngressCount=1
        end.ns['Dropped']=0
        maintain(Buffer=b,Packets=p,NowMs=101,Dropped=0)
        assert b.CaptureStopped and b.OwnedCount==28800 and b.BatchOwners[1].Count==2
        assert b.TerminalIndex==b.KnownUnsentEventsTotal==b.UncertainDeliveryEventsTotal==0
        assert b.DroppedUnsentBatches==end.Dropped==b.GapRecordsTotal==0
    b,p = fixture()
    b.KnownUnsentEventsTotal=9007199254740990
    if core: b.DroppedUnsentBatches=4294967295
    assert invoke(b,p,dropped=4294967295)==4294967295 and b.KnownUnsentEventsTotal==9007199254740991
    assert b.OwnedCount==0 and b.BatchOwners[1].State==0
    for fault in ('none','duplicate','index','count'):
        b,p = fixture()
        p[1].WasSent=True
        if fault=='duplicate': b.BatchRefs[2]=1
        if fault=='index': b.BatchRefs[2]=28801
        if fault=='count': b.BatchOwners[1].Count=65
        delivery = translate(st['NG_Delivery'],EndBatch=end,Free=free,Digest=Digest(),candidates={},SendMessageId='')
        delivery(GateOpen=False,NowMs=600,GatewayId='isolate',BootId='fixture',SubmitAck=True,
                 AckMessageId='batch',AckStored=True,AckRetryable=False,AckCodes='',Buffer=b,Packets=p,Dropped=0)
        assert b.CaptureStopped==(fault!='none')
        assert b.StoredBatchesTotal==int(fault=='none') and b.StoredConfirmedEventsTotal==2*int(fault=='none')
        assert b.OwnedCount==2*int(fault!='none') and b.KnownUnsentEventsTotal==0
    return results


def run():
    paths = [ROOT/'projects/libraries/AXCF2152-2.2.9/NG_Core.pcwlx',
             *(PINS[r][0] for r in ('P4','P6','P6-ext')),
             *(folder(m+'-2.2.'+v)/'NG_Core.pcwlx' for m in PARENTS for v in ('16','17','18')
               if (m,v)!=('2152','17'))]
    report = dict(package_change_authorized=False,historical={},candidate={})
    for path in paths:
        suite = historical(path)
        st = worksheets(pinned(path,suite['digest']))
        report['historical'][path.as_posix()] = dict(sha256=suite['digest'],batch=batches(st,False),
                                                      snapshot=snapshots(st,suite,False))
    for model,(core_pin,input_pin,stamp_pin) in CANDIDATES.items():
        old = worksheets(pinned(*parent(model)))
        assert not any('SnapshotDrainValid' in t for t in old.values())
        report['historical'][parent(model)[0].as_posix()] = dict(sha256=parent(model)[1],batch=batches(old,False))
        version, generated = inputs(model)
        dest = folder(model+'-2.2.19')
        for name,digest in [('StandaloneInput.pcwex',input_pin),('ReviewedCore.pcwex',core_pin)]:
            assert generated[name]==pinned(dest/name,digest)
        standalone = ROOT/'projects/releases'/('AXCF'+model)/('native-0.8.17-dev.'+input_pin[:16])/'project.pcwex'
        for path,digest in [(standalone,stamp_pin),(dest/'ReviewedCore.pcwex',core_pin)]:
            st = worksheets(pinned(path,digest))
            assert 'IF Buffer.Records[r].ConfigSlot<>ConfigSlot' in st['NG_BatchBuilder']
            result = dict(sha256=digest,batch=batches(st,True))
            if 'NG_Core' in st:
                suite = historical(folder(model+'-2.2.18')/'NG_Core.pcwlx')
                result.update(heartbeat=version,snapshot=snapshots(st,suite,True),prior_negatives=len(suite['cases']))
            else:
                assert not any('SnapshotDrainValid' in t for t in st.values())
                assert {k for k in st if st[k]!=old[k]}=={'Main','NG_Delivery','NG_BufferMaintenance','NG_EndBatch'}
            report['candidate'][path.as_posix()] = result
    return report


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
