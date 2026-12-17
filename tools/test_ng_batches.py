"""Exercise the packaged EndBatch and FreeRecord worksheets with isolated RAM records."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace as Obj
from zipfile import ZipFile
import json, re, sys
from test_ng_session import compile_scan, ScanReturn

path=Path(sys.argv[1])
def source(name):
    with ZipFile(path) as z:
        key,=[k for k in z.namelist() if '/'+name+'.pou/' in k and k.endswith('.st')]
        return z.read(key).decode('utf-8-sig').replace('\r\n','\n')

def translate(name):
    s=source(name)
    expected=json.loads((Path(__file__).with_name("ng_22_workbooks.json")).read_text())[name]
    if sha256(s.encode()).hexdigest()!=expected:raise ValueError("Worksheet changed")
    code,names,literals=compile_scan(s)
    def scan(**inputs):
        frame={**{f'__lit{i}':v for i,v in enumerate(literals)},'clone':deepcopy,'ScanReturn':ScanReturn,
               'NG_SafeAdd':lambda x,y:x+y,'Prune':lambda **kw:None,'Gap':lambda **kw:None,**inputs}
        try:exec(code,frame)
        except ScanReturn:pass
    return scan
free=translate("NG_FreeRecord")
end=translate("NG_EndBatch")
def fixture():
    return Obj(HighSlot=2,BatchOwners={1:Obj(State=2,Count=2,Digest="d",OrderSeq=1)},
      BatchRefs={1:1,2:2},RecordGenerations={1:1,2:1},BatchRefGenerations={1:1,2:1},
      RecordStates={1:1,2:1},Records={1:Obj(ConfigSlot=1),2:Obj(ConfigSlot=1)},Configs={1:Obj(References=2)},
      FreeSlots={},FreeHead=0,OwnedCount=2,TerminalIndex=0,TerminalOwners={1:Obj()},BatchGenerations={1:1},
      TerminalRefs={},TerminalRefGenerations={},StoredBatchesTotal=0,KnownUnsentEventsTotal=0,StoredConfirmedEventsTotal=0,
      IsolatedEventsTotal=0,DeadRetainedEvents=0,UncertainDeliveryEventsTotal=0,UncertainRetainedEvents=0,
      DeadPrunedBatchesTotal=0,DroppedUnsentBatches=0)
def invoke(b, outcome, sent=False):
    end(Slot=1,Outcome=outcome,Buffer=b,Reason=6,Packets={1:Obj(WasSent=sent,MessageId='isolated')},NowMs=999999,Free=free)
for outcome in [1,2,3,4,5]:
    b=fixture()
    if outcome==5:b.BatchOwners[1].State=3
    invoke(b,outcome)
    assert b.DroppedUnsentBatches==int(outcome==2)
    if outcome==1:assert b.StoredBatchesTotal==1 and b.OwnedCount==0
    if outcome==2:
        assert b.KnownUnsentEventsTotal==2 and b.OwnedCount==0
        invoke(b,2)
        assert b.DroppedUnsentBatches==1
b=fixture();b.Configs[1].References=1;invoke(b,2)
assert b.RecordStates[1]==0 and b.RecordStates[2]!=0 and b.DroppedUnsentBatches==0
invoke(b,2);assert b.DroppedUnsentBatches==0
b=fixture();invoke(b,2,True);assert b.DroppedUnsentBatches==0 and b.OwnedCount==2
b=fixture();b.DroppedUnsentBatches=4294967295;invoke(b,2);assert b.DroppedUnsentBatches==4294967295
b=fixture();free(Index=1,Buffer=b);assert b.DroppedUnsentBatches==0
s=source("NG_Core")
assert s.index('Dropped:=CaptureBuffer.DroppedUnsentBatches;')<s.index('"droppedBatches":\',TO_STRING(Dropped')
assert 'SnapshotBootId:=BootId;' in s and 'SnapshotStoredVersion:=Store.Active.Config.Version;' in s
assert 'SnapshotSourceSweepEnabled:=CaptureBuffer.SourceSweepEnabled;' in s
print(json.dumps(dict(hashes=sha256(path.read_bytes()).hexdigest(),outcomes=[1,2,3,4,5],two_records_one_batch=True,
    duplicate=True,partial_failure=True,sent_excluded=True,saturation=True,single_record_excluded=True,
    mode="translated native worksheets, simulated RAM, audit and prune stubs",real_controller=False),indent=2))
