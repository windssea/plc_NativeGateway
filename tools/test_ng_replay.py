"""Isolated replay of pinned ST paths with in-memory outbox and a simulated transport."""
from test_ng_session import compile_scan, ScanReturn, clone
from types import SimpleNamespace as Obj
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import json

class Block:
    def __init__(self,src,**values):
        self.code,names,lits=compile_scan(src)
        self.ns={k:0 for k in names}
        self.ns.update({f'__lit{i}':v for i,v in enumerate(lits)})
        self.ns.update(ScanReturn=ScanReturn,clone=clone,MAX=max,LEN=len,TO_UINT=int,TO_UDINT=int,
                       TO_ULINT=int,TO_USINT=int,TO_INT=int,NG_SafeAdd=lambda a,b:a+b,**values)
    def __call__(self,**values):
        self.ns.update(values)
        try:exec(self.code,self.ns)
        except ScanReturn:pass
        return self
    def __getattr__(self,key):return self.ns[key]

class Digest:
    Error=False
    def __call__(self,Execute,Length,Payload,**kw):
        self.Done=Execute
        self.Digest=sha256(Payload.encode()).hexdigest()

def run(ver,digest):
    file=Path(__file__).resolve().parents[1]/('projects/libraries/AXCF2152-'+ver)/'NG_Core.pcwlx'
    assert sha256(file.read_bytes()).hexdigest()==digest
    with ZipFile(file) as z:
        st={n.split('/')[-2].split('.')[0]:z.read(n).decode('utf-8-sig').replace('\r\n','\n')
            for n in z.namelist() if n.endswith('.st')}
    return replay(ver,st)

def replay(ver,st):
    source=st.get('NG_Core',st.get('Main'))
    gates=Block(source[source.index('DataGate:='):source.index('(* Mandatory physical capture')])
    charge=Block(source[source.index('IF Mqtt.TxInvoked AND (Mqtt.SubmittedKind=5)'):source.index('Header := CONCAT')])
    free=Block(st['NG_FreeRecord'])
    end=Block(st['NG_EndBatch'],Free=free,Gap=lambda **kw:None,Prune=lambda **kw:None)
    def path():return Block(st['NG_Delivery'],EndBatch=end,Free=free,Digest=Digest(),candidates={},SendMessageId='')
    delivery=Block(st['NG_DeliveryParallel'],AckPath=path(),SendPath=path(),Dropped=0)
    payload='{"sequence":1,"values":[1,2]}'
    mid='d-fixture-1'
    packets={i:Obj(MessageId='',Payload='',WasSent=False,Attempts=0,RetryAtMs=0) for i in range(1,17)}
    data=packets[1]
    data.MessageId=mid;data.Payload=payload;data.Length=len(payload)
    b=Obj(CaptureStopped=False,WorkDeadlineUs=0,BatchOwners={i:Obj(State=0) for i in range(1,17)},
          BatchGenerations={1:1},BatchRefs={1:1,2:2},BatchRefGenerations={1:1,2:1},RecordGenerations={1:1,2:1},
          RecordStates={1:2,2:2},Configs={1:Obj(GatewayId='isolate',CaptureBootId='fixture',References=2)},
          Records={1:Obj(ConfigSlot=1),2:Obj(ConfigSlot=1)},HighSlot=2,OwnedCount=2,PreferSend=1,
          TerminalOwners={i:Obj(Count=0) for i in range(1,65)},FreeSlots={},FreeHead=0,
          StoredBatchesTotal=0,StoredConfirmedEventsTotal=0,UnknownAcksTotal=0)
    b.BatchOwners[1]=Obj(State=1,Category=1,OrderSeq=1,ConfigSlot=1,Count=2)
    builder=Block(st['NG_BatchBuilder'].split('IF Stage=2 THEN')[-1].split('Busy:=Stage')[0].rsplit('END_IF;',1)[0],
                  Digest=Digest(),Audit=lambda **kw:None)
    builder(Slot=1,Buffer=b,Packets=packets,Category=1)
    assert b.BatchOwners[1].State==2
    def scan(t,connected=True,ack='',stored=True,retry=False):
        gates(Enable=True,Mqtt=Obj(Connected=connected),TimeMode=True,UnixMs=t+1,TelemetryAllowed=True,
              CaptureBuffer=b,NativeClock=Obj(EnqueueAllowed=True,SendAllowed=True))
        assert gates.EnqueueGate and gates.DataGate==connected
        delivery(GateOpen=gates.DataGate,NowMs=t,GatewayId='isolate',BootId='fixture',SubmitAck=bool(ack),
                 AckMessageId=ack,AckStored=stored,AckRetryable=retry,AckCodes='test',Buffer=b,Packets=packets)
        assert not b.CaptureStopped
        return delivery.SendSlot
    # The transport fixture returns the same immutable batch to a one-key receipt table.
    sent=[];receipts={}
    def send(t):
        assert scan(t)==1 and data.MessageId==mid and data.Payload==payload
        sent.append((t,data.MessageId))
        assert receipts.setdefault(data.MessageId,data.Payload)==data.Payload
        charge(Mqtt=Obj(TxInvoked=True,SubmittedKind=5,TxSubmitMonoMs=t),Head=1,CaptureBuffer=b,Outbox=packets,
               TxBatchGeneration=delivery.SendGeneration,TxBatchId=delivery.SendMessageId)
    for t in range(0,60000,20):assert scan(t,False)==0
    assert b.OwnedCount==2 and not data.WasSent
    send(60000)
    assert data.RetryAtMs==90017
    assert not scan(90016) and not scan(90017,False)
    send(92000)
    assert data.Attempts==2 and data.RetryAtMs==152017
    scan(93000,ack=mid,stored=False,retry=True)
    assert data.RetryAtMs==153017 and not scan(153016)
    send(153020)
    scan(153040,ack='foreign')
    assert b.UnknownAcksTotal==1 and b.OwnedCount==2
    scan(153060,ack=mid)
    assert b.StoredBatchesTotal==1 and b.StoredConfirmedEventsTotal==2 and b.OwnedCount==0
    scan(153080,ack=mid)
    assert b.UnknownAcksTotal==2 and b.StoredBatchesTotal==1 and b.OwnedCount==0
    assert not scan(250000) and len(receipts)==1
    return dict(version=ver,offline_scans=3000,offline_owner_count=2,send_times_ms=[t for t,_ in sent],
                retryable_nack=True,foreign_ack_ignored=True,duplicate_ack_no_double_release=True,
                stored_batches=b.StoredBatchesTotal,remaining_owned=b.OwnedCount,fixture_receipts=len(receipts))
print(json.dumps(dict(cases=[run('2.2.9','a8ba0f3fde30b8fe3ba24c99e14bb3ddc0812f215018b104d517977540048108')],
                      mode='translated ST, seeded RAM, synthetic transport, digest helper and receipt dictionary, no PLC or Hub'),indent=2))

