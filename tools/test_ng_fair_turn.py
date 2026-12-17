"""Exercise pinned NG_Store admission, handover and customer sampling ST on simulated 20 ms scans."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from types import SimpleNamespace as Obj
from copy import deepcopy
from datetime import datetime, timedelta
import json, sys, re
from test_ng_session import compile_scan

base = Path(__file__).resolve().parents[1]/'projects/libraries'
def compile_part(s):
    code,names,lits=compile_scan(s.replace('DWORD#16#4E475735','0x4E475735'))
    ns=dict.fromkeys(names,0)
    ns.update({f'__lit{i}':x for i,x in enumerate(lits)})
    ns.update(clone=deepcopy,MIN=min,TO_UDINT=int,TO_ULINT=int,TO_STRING=lambda n,_:str(n),
              CONCAT=lambda a,b:a+b,SIZEOF=lambda _:256)
    return code,ns

with ZipFile(base/'AXCF2152-2.2.9/CustomerHost.pcwex') as z:
    logger=z.read('PROJECT/Logical%20Elements/CustomerLogWriter.pou/Code.st')
    assert sha256(logger).hexdigest()=='28697ddf55f71a6fab99190bd26b2f641cb501ffdfc7198197c4f766b279a801'
    logger=logger.decode().replace('\r\n','\n')
    assert 'FileTurnGranted := NOT AgentCore.FileTurnBusy' in z.read('PROJECT/Logical%20Elements/Main.pou/Code.st').decode()
# Only the physical file operation and calendar are doubles. Capture the original target, timestamp and line.
reject,rx=compile_part(logger[logger.index('IF LogDue THEN'):logger.index('StartDirectoryCheck :=',logger.index('IF LogDue THEN'))])
slot,tx=compile_part(logger[logger.index('QueuedSequence := Sequence;'):logger.index('PendingLog := TRUE;')+len('PendingLog := TRUE;')])
def run(hold=600,fail=False,stall=0,*,coarse_lock=False):
    ver='2.2.9'
    path=base/('AXCF2152-'+ver)/'NG_Core.pcwlx'
    assert sha256(path.read_bytes()).hexdigest()=='a8ba0f3fde30b8fe3ba24c99e14bb3ddc0812f215018b104d517977540048108'
    with ZipFile(path) as z:
        st=z.read('PROJECT/Logical%20Elements/NG_Store.pou/Worksheet_1.st').decode().replace('\r\n','\n')
    prefix=st[st.index('FileTurnBusy :='):st.index('CASE Stage OF')]
    cases=st[st.index('CASE Stage OF'):st.index('\n10:')]+st[st.index('\n50:'):]
    code,s=compile_part('Done := FALSE;\n'+prefix+cases)
    s.update(Active=Obj(Generation=1),ActiveSlot=1,Stage=200,Candidate=Obj(),Record=Obj(),Busy=False,Prev=False)
    for wait,opened in [(0,10),(9,10),(59,60),(86,90)]:
        trial=deepcopy(s)
        trial.update(Stage=wait,FileTurnGranted=False,Save=False)
        for _ in range(25):
            exec(code,trial)
            assert trial['Stage']==wait and not trial['FileTurnBusy']
        trial['FileTurnGranted']=True
        exec(code,trial)
        assert trial['Stage']==opened and trial['FileTurnBusy']
    miss=deepcopy(rx)
    miss.update(WriterHalted=False,MissedSamples=0)
    pending=None
    logs=[];due=[];missed=[];saves=0;errors=0;age=0;stage=-1;writer=0;max_wait=0
    for tick in range(1,8101):
        cur=s['Stage']
        age=age+1 if cur==stage else 1
        stage=cur
        io=cur in (10,20,30,60,70,80,90,100,110)
        assert not (writer and io)
        start=not s['Busy'] and saves<5 and tick>25 and not s['Prev']
        if start:saves+=1
        s.update(FileTurnGranted=not writer,Save=start,Candidate=Obj(seq=saves),
                 Hash=Obj(Done=age>=hold,Digest='digest'),CopyBytes=Obj(DONE=True,ERROR=False),
                 OpenFile=Obj(Error=False,Done=age>=2,Handle=1),
                 WriteFile=Obj(Error=False,Done=age>=max(4,stall if saves==1 else 0),LengthWritten=256),
                 ReadFile=Obj(Error=False,Done=age>=3,LengthRead=256),
                 CloseFile=Obj(Error=fail and saves==2 and cur==80,Done=age>=2))
        exec(code,s)
        if s['Error'] and cur==80:errors+=1
        owned=s['Busy'] if coarse_lock else s['FileTurnBusy']
        if io:assert s['FileTurnBusy']
        if tick%500==0:
            seq=tick//500
            stamp=(datetime(2026,12,17,23,59,35)+timedelta(milliseconds=20*tick)).isoformat()
            target='/initial' if seq<3 else '/next'
            due.append((seq,stamp,target))
            miss.update(LogDue=True,PendingLog=bool(pending),Sequence=seq)
            exec(reject,miss)
            if pending:
                assert miss['LastMissedReason']=='WAITING_FILE_TURN' and miss['LastMissedSequence']==seq
                missed.append(seq)
            else:
                q=deepcopy(tx)
                q.update(Sequence=seq,CaptureTimestamp=stamp,CaptureQuality='UTC_SYNCED',ActiveDirectory=target,
                         FileSuffix='/CustomerLog-'+stamp[:10]+'.log',SessionNumber=1)
                exec(slot,q)
                pending=(tick,q['QueuedSequence'],q['QueuedFile'],q['QueuedLine'])
        if writer:writer-=1
        elif pending and not owned:
            t,seq,path,line=pending
            _,stamp,target=due[seq-1]
            assert path==target+'/CustomerLog-'+stamp[:10]+'.log' and line.startswith(stamp) and 'seq='+str(seq)+'\n' in line
            logs.append(seq);writer=17;pending=None
            max_wait=max(max_wait,tick-t)
    assert logs==sorted(set(logs)) and sorted(logs+missed)==list(range(1,17))
    assert miss['MissedSamples']==len(missed)
    assert s['Stage']==200 and s['Active'].Generation==6-int(fail) and errors==int(fail)
    return dict(version=ver,coarse_lock=coarse_lock,scans=tick,hash_scans=hold,io_stall=stall,logs=logs,missed=missed,
                max_wait_ms=max_wait*20,saves=saves,failed=errors)
# Negative control: gate the logger on all Store work, including hashing.
old=run(coarse_lock=True)
current=run()
fault=run(fail=True)
stall=run(stall=1150)
collision=run(hold=468)
assert 0 < collision['max_wait_ms'] < 10000 and not collision['missed']
assert old['missed'] and not current['missed'] and not fault['missed'] and stall['missed']
print(json.dumps(dict(scope='Translated pinned ST, simulated file and hash delays, no real-time performance claim',cases=[old,current,collision,fault,stall]),indent=2))



