"""Run actual Store admission ST against a 20 ms scheduler and controlled I/O completions."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from types import SimpleNamespace as Obj
from copy import deepcopy
from test_ng_session import compile_scan, ScanReturn
import json,sys,re
path=Path(sys.argv[1]); digest=sha256(path.read_bytes()).hexdigest()
if digest not in {'4c22c3853fd1893435fe82bd573dcff745b131555a7173cefa3b7f2511c4e356','6a8313fe800a74c163c04f9bdf9a6e22ef9db21488c1e8922a9bdf461d72929c','b7f99dd18201fab532dc3827800d16f3652557795e6654b0b0d9a3ea085f90d0'}:
    raise ValueError('Unexpected library')
with ZipFile(path) as z:
    def source(n):
        return z.read(next(k for k in z.namelist() if '/'+n+'.pou/' in k and k.endswith('.st'))).decode('utf-8-sig').replace('\r\n','\n')
    store=source("NG_Store")
    core=source("NG_Core")
    interface=z.read('PROJECT/Logical%20Elements/NG_Core.pou/Variables.var').decode('utf-8-sig')
assert 'FileTurnGranted : BOOL := TRUE' in interface
assert 'FileBusy:=Store.Busy OR Save;' in core and 'StartupStage:=3; FileBusy:=TRUE;' in core
assert 'StoreFinishing:=Store.Done OR (Store.Error AND (SaveReason<>0));' in core
assert 'AND NOT StoreFinishing AND NOT Store.Busy' in core
assert 'OR StoreFinishing OR Store.Busy' in core
assert core.count('FileTurnGranted')==2 and 'FileTurnGranted:=FileTurnGranted' in core
for event in ['Mqtt(', 'NativeClock(', 'Delivery(', 'BufferMaintenance(', 'CaptureConfigSelector(']:
    assert event in core
admit='Done := FALSE;\nCASE Stage OF\n'+store.split('CASE Stage OF\n')[1].split('\n10:')[0]+'\n200:'+store.rsplit('\n200:',1)[1]
code,names,literals=compile_scan(admit.replace('DWORD#16#4E475735','0x4E475735'))
def init(stage):
    ns=dict.fromkeys(names,0)
    ns.update({f'__lit{i}':s for i,s in enumerate(literals)})
    ns.update(Active=Obj(Generation=180),ActiveSlot=1,Stage=stage,Candidate=Obj(seq=1),Record=Obj(),clone=deepcopy,ScanReturn=ScanReturn)
    return ns
def scan(ns,grant,save):
    ns.update(FileTurnGranted=grant,Save=save)
    exec(code,ns)
ns=init(0)
for _ in range(600):scan(ns,False,False);assert ns['Stage']==0 and ns['Busy']
scan(ns,True,False);assert ns['Stage']==10
ns=init(200);ns.update(Done=True,Error=True)
scan(ns,False,True)
assert ns['Stage']==49 and ns['Busy'] and not ns['Error'] and not ns['Done']
ns['Candidate'].seq=99
for _ in range(600):scan(ns,False,False);assert ns['Stage']==49 and ns['Record'].State.seq==1
scan(ns,True,False)
assert ns['Stage']==50 and ns['Record'].State.Generation==181
ns=init(200);ns.update(Busy=False,Done=False,Error=False)
request=False;pending=False;logger=595;txn=0;completed=[];logs=[];active=0;old=0;new=0;queued=0
for tick in range(1,2001):
    if tick%500==0:
        assert not pending
        pending=True
    if not logger and not ns['Busy'] and not request and pending:
        logger=12;pending=False;logs.append(tick)
    if logger:logger-=1
    if not logger:old+=1
    new+=1
    if ns['Stage']==50:
        assert not logger
        if not txn:txn=17
        txn-=1
        if not txn:
            ns.update(Stage=200,Busy=False,Done=active!=1,Error=active==1,Prev=False)
            completed.append((active,ns['Done']))
            request=False
            continue
    else:
        scan(ns,not logger,request)
        if request:
            if ns['Stage']==49:queued+=1
            active=ns['Record'].State.seq
        request=False
    if ns['Stage']==200 and tick<1920:
        ns['Candidate']=Obj(seq=len(completed)+1)
        request=True
assert len(logs)==4 and not pending and len(completed)>50
assert [i for i,_ in completed]==list(range(1,len(completed)+1))
assert not completed[0][1] and all(b for _,b in completed[1:])
assert new==2000 and old<new and queued>=1
print(json.dumps(dict(sha256=digest,scan_ms=20,scans=new,old_call_slots=old,new_call_slots=new,log_start_ms=[i*20 for i in logs],
    completed=len(completed),queued=queued,first_failed=True,explicit_retry_succeeded=True,
    scope="translated Store admission; simulated 17-scan close and logger; call slots only, no transport or device"),indent=2))

