"""Offline admission controls for the reviewed 2152 Core, not a trace of live events."""
from pathlib import Path
import sys
from types import SimpleNamespace as Obj
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from ng_common import ROOT,pinned,worksheets
from test_ng_088_matrix import translate,Stub

archive=ROOT/'projects/releases/AXCF2152/native-0.8.11-dev.d5a632e443479893/NG_Core.pcwlx'
st=worksheets(pinned(archive,'89efb3dccd1134c7fa13ae6aa91ad4bc04fb7da6974a578fa46550a978fbedde'))
body=st['NG_ReportPolicy'].replace('Event.Flags AND WORD#','Event.Flags & ').replace('WORD#0','0')


def run(valid, revision, full=False):
    reasons=[]
    policy=translate(body,DeferCapacity=True,ABS=abs,Gap=Stub(),
                     AuditDecision=Stub(fn=lambda Reason,**kw: reasons.append(Reason)))
    cursor=Obj(HasBaseline=False,SamplingGeneration=1,ConfigGeneration=1,TimePresent=False,ClockRevision=revision)
    point=Obj(reportMode='change',deadband=0,dataType='uint16')
    buf=Obj(WorkDeadlineUs=0,FreeHead=0,HighSlot=28800 if full else 0,ActiveSlot=1,SamplingGeneration=1,
            Cursors={1:Obj(Enabled=True,ActivatedMonoMs=0,NextDueMonoMs=100)},ReportCursors={1:cursor},
            Configs={1:Obj(Generation=1,References=8,Config=Obj(Points={1:point}))},
            PlatformTime=True,TimeValid=valid,ClockRevision=revision,
            PolicyFilteredEventsTotal=0,EligibleEventsTotal=0,KnownUnsentEventsTotal=0,TimeInvalidEventsTotal=0,
            UndecidedLostEventsTotal=0,AccountingComplete=True,Head=1,IngressCount=8,Ingress={},
            RecordGenerations={i:0 for i in range(1,9)},Records={},RecordStates={},FreeSlots={},
            QueueHead={1:0,2:0},QueueTail={1:0,2:0},LastAdmittedSeq=0,OwnedCount=0,Watermark=0)
    cursor.LastSeq=0
    for i in range(1,9):
        buf.Ingress[i]=Obj(ConfigSlot=1,ConfigGeneration=1,SamplingGeneration=1,PointIndex=1,
                           Kind=2 if i==1 else 1,Quality=1 if i==1 else 2,Value=i,Flags=(3 if valid else 0)+(4 if i>1 else 0),
                           ClockRevision=1,NominalDueMonoMs=i*100,SampleSeq=i)
    policy(Buffer=buf)
    return (buf.TimeInvalidEventsTotal,buf.KnownUnsentEventsTotal,buf.OwnedCount,buf.IngressCount,reasons)


if __name__=='__main__':
    for args,expected in [((False,1),(8,8,0,0,[4]*8)),((True,2),(8,8,0,0,[4]*8)),
                          ((True,1),(0,0,8,0,[0]*8)),((True,1,True),(0,0,0,8,[]))]:
        result=run(*args)
        print(args,result)
        if result!=expected:
            raise AssertionError(result)
