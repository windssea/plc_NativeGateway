"""Offline fork of exact host worksheet paths with synthesized FILE_CLOSE outputs.
No network, firmware execution, writes to project archives or control operations.
"""
import json,sys
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from test_ng_088_matrix import Block, Stub
from types import SimpleNamespace as O

def archived_worksheet():
    folder=Path('projects/libraries/AXCF2152-2.2.10/host-source/CustomerLogWriter.pou')
    src=(folder/'Code.st').read_bytes()
    var=(folder/'Variables.var').read_bytes()
    assert sha256(src).hexdigest()=='db5fb74024fb5aafebda9a9ab6cbf246990617433bd9a669fcc706df7625a601'
    assert sha256(var).hexdigest()=='610092e0baecbd7ef5deb4e304aebfa9944b6d9186d67bff503ad94ecb16565a'
    assert 'LogPeriodUs : ULINT := ULINT#10000000' in var.decode('utf-8-sig')
    return src.decode('utf-8-sig').replace('\r\n','\n')

def code_at(path):
    with ZipFile(path) as archive:
        src = archive.read('PROJECT/Logical%20Elements/CustomerLogWriter.pou/Code.st')
        var = archive.read('PROJECT/Logical%20Elements/CustomerLogWriter.pou/Variables.var')
    assert sha256(src).hexdigest()=='db5fb74024fb5aafebda9a9ab6cbf246990617433bd9a669fcc706df7625a601'
    assert sha256(var).hexdigest()=='f8f7becbf931a343e750a594e74a68b620b1b870ab774b49bec3c386055cc653'
    text=src.decode('utf-8-sig').replace('\r\n','\n')
    return text

def run(st):
    # Exercise only the captured occupied-slot path. Cold initialization, string
    # construction, actual file primitives and physical operations are excluded.
    schedule=st[st.index('Busy := Stage <>'):st.index('IF (LogDue AND NOT PendingLog')]
    take=st[st.index('IF Stage = USINT#0 AND PendingLog'):st.index('OpenLog(Execute')]
    close=next(x for x in st.splitlines() if x.startswith('CloseLog(Execute'))
    complete='CASE Stage OF\n'+st[st.index('    50:\n'):]
    current=[0]
    def make(blocked=True, sim=0):
        return Block(schedule+take+close+'\n'+complete,
            GET_MICROSECONDS=lambda v: current[0], MIN=min, LEFT=lambda a,n:a[:n],
            CONCAT=lambda *a: ''.join(a),TO_STRING=lambda v,fmt:str(v), FileHandle=1,
            Stage=60 if blocked else 0, PendingLog=True, SimKind=sim, EnableLogging=True,
            RecordLine='occupied',PendingSequence=13480,LastWrittenSequence=13479,Sequence=13481,
            QueuedSequence=13481,QueuedLine='queued',QueuedFile='offline.log',LogPeriodUs=10000000,
            NextLogDueUs=10000000, FileTurnGranted=blocked,LineWritten=True,OperationSucceeded=True,
            OperationResult='',OperationError=0,Timestamp=1,TargetFile='offline.log',Quality='UTC_SYNCED',
            CloseLog=Stub(Done=False,Error=False,ErrorID=99),WriterHalted=False,
            TestingDirectory=False,DirectoryRequestId=0,DirectoryAckId=0)
    owner=make()
    sims=[make(False,i) for i in (1,2,3)]
    # Replay due scans only. Stalled scans between deadlines do not change the gate.
    for i in range(1,4578):
        current[0]=i*10000000
        owner()
        for sim in sims:sim(FileTurnGranted=not owner.Busy)
    assert owner.Stage==60 and owner.Busy and owner.PendingLog and owner.Sequence==18058
    assert owner.LastWrittenSequence==13479 and owner.MissedSamples==4577
    assert owner.LastMissedReason=='WAITING_FILE_TURN'
    assert all(sim.Stage==0 and not sim.Busy and sim.PendingLog and sim.MissedSamples==4577 for sim in sims)
    # A normal completing close commits the old sequence and releases busy.
    owner.CloseLog.Done=True
    owner()
    assert owner.Stage==70 and owner.Busy
    owner()
    assert owner.Stage==0 and not owner.Busy and owner.LastWrittenSequence==13480
    # An actual reported close error would halt, unlike the retained observation.
    current[0]=0
    error=make()
    error.CloseLog.Error=True
    error()
    assert error.Stage==70 and error.WriterHalted
    error()
    assert error.Stage==0 and error.LogResult=='CLOSE_ERROR' and not error.Busy
    # Trace the WRITE -> CLOSE handshake. No system file functions are called.
    current[0]=0
    trace=[]
    same=make()
    same.CloseLog.fn=lambda Execute,Handle:trace.append((Execute,Handle))
    same.ns.update(Stage=50,OperationSucceeded=False,LineWritten=False,FileHandle=23,
                   WriteLog=O(Done=True,Error=False,LengthWritten=len(same.RecordLine)))
    same()
    assert same.Stage==60 and same.LineWritten and same.OperationSucceeded
    # Hypothetical read-only alarm after 100 scans, not a device timeout.
    alarms=0
    for i in range(1,501):
        current[0]=i*20000
        same(FileTurnGranted=False)
        if i==100 and same.Stage==60:
            alarms+=1
        assert same.Busy and same.Stage==60 and same.PendingLog
    assert alarms==1
    assert same.Stage==60 and same.PendingLog and same.Busy and same.MissedSamples==1
    assert trace==[(False,23)]+[(True,23)]*500
    same.CloseLog.Done=True
    same()
    same()
    assert same.LastWrittenSequence==13480 and not same.Busy and same.PendingLog
    short=make()
    short.ns.update(Stage=50,OperationSucceeded=False,LineWritten=False,
                    WriteLog=O(Done=True,Error=False,LengthWritten=0,ErrorID=0))
    short()
    assert short.WriterHalted and not short.OperationSucceeded and not short.LineWritten
    stopped=make()
    stopped(EnableLogging=False)
    assert stopped.Busy and stopped.PendingLog and stopped.Stage==60
    return dict(complete_write_then_close=dict(execute_rising_edges=1,handle_changes=0,
                wait_scans=500,delayed_done_releases=True,observer_only_alarms=alarms),short_write_halted=short.WriterHalted,
                disabled_input_does_not_close=True,
                no_close_result=dict(stage=60,last_completed=13479,missed=4577,latest_slot=18058,
                     simulation_writers_blocked=3),done=dict(stage=owner.Stage,last_completed=owner.LastWrittenSequence),
                error=dict(halted=error.WriterHalted,result=error.LogResult))

if not __debug__: raise RuntimeError('assertions required')
if __name__=='__main__':
    if len(sys.argv) not in (1,3):
        raise SystemExit('Pass no arguments or both frozen old and new project paths')
    ref=archived_worksheet()
    first=run(ref)
    for name in sys.argv[1:]:
        code=code_at(Path(name))
        assert code==ref and run(code)==first
    print(json.dumps(dict(frozen_projects_checked=len(sys.argv)-1,simulated=True,**first),indent=2))
