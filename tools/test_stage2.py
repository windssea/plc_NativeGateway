"""B4/D4 differential checks on exact development archives and detached panel worksheets."""
import json
import re
from unittest import TestCase, main

from ng_common import baseline, variables
from ng_stage2 import (APPLY, PERIOD, ROOT, panel_changes, parent, pinned, section,
                       sources, standalone_changes, worksheets)
from test_ng_common import exercise
from test_ng_x1 import admission, clock_session, reclaim
from test_ng_replay import replay
from test_c1_2152 import stream
from types import SimpleNamespace as Obj
from test_ng_088_matrix import translate

def diagnostic(s, **flags):
    # Dispatch through the original Tx selector, up to the payload copy.
    start = s.index('DeviceEventPending:=FALSE;\n',s.index('DeviceSignatures:=HeartbeatSignatures;'))
    body = s[start:s.index('    IF TxKind<>0 THEN',start)]+'END_IF;'
    active=Obj(Version=45,enabled=True,DeviceCount=2,
               Devices={1:Obj(deviceId='d1',enabled=True,PointCount=2,PointStart=1),
                        2:Obj(deviceId='d2',enabled=False,PointCount=1,PointStart=3)},
               Points={i:Obj(enabled=True) for i in (1,2,3)})
    meter=Obj(StateText='DEGRADED',LastError='BAD_TIMEOUT',LastGoodTimestamp=100)
    values=dict(Enable=True,TelemetryAllowed=True,TimeMode=False,TxActive=False,
        Mqtt=Obj(Connected=True,TxBusy=False),NativeClock=Obj(ControlAllowed=True,ConfigGetReady=True,
            HeartbeatReady=True,RequestWanted=False,SendAllowed=True),SessionId='s',Active=active,
        Meters={1:meter,2:meter},Samples={1:Obj(Quality='GOOD'),2:Obj(Quality='BAD_TIMEOUT')},
        DeviceSignatures={1:'',2:''},HeartbeatSignatures={},AckPending=False,GetPending=False,
        HeartbeatPending=False,StatusPending=False,ResourcesPending=False,DataGate=False,
        TxKind=0,HMI=Obj(),CaptureBuffer=Obj(DroppedUnsentBatches=7),Dropped=7,
        Outbox={i:Obj(Dead=False,MessageId='') for i in range(1,17)},QueueCount=9,
        BootId='b',HubActiveVersion=45,Durable=Obj(Managed=True),Header='{"schemaVersion":1',
        Prefix='test/',AgentVersionTag='"agentVersion":"test"',NowMs=10000,
        CONCAT=lambda *p:''.join(p),TO_STRING=lambda v,f:str(v),NG_Quote=json.dumps,
        AckActiveVersion=45,HubActiveMessageId='id',AckActiveMessageId='id',AckTopic='ack',AckPayload='}',
        BootNamespace='n',GetSequence=2)
    values['Durable'].BootCounter=1
    values.update(flags)
    fb=translate(body,**values)()
    return fb.TxKind,fb.ns.get('TxPayload')

PINS = {
    '1252': ('native-0.8.14-dev.5184d255f29cd578',
             '03453b793711b83c2a596cbc3176962b7339cb8f98c7e515afd8b97a3ed4a27f',
             '2f9f0b0849ca2e4fda8505039dda6dac8a67611faa7363e5221e40df788a4b2f',
             'acc3ba0cb68514340ac626892eb00a63d6c79cf88cf1c3e27505356b365b28e7'),
    '2152': ('native-0.8.14-dev.a71398b5eb44c956',
             '11c73be2c22bf3589148a7a4d4d917a0525de0f0e7f905b92c5677df68d818f6',
             '0d324dac51e8262f728a8b46b380658bbee6b13a2714218ff5d782322ba09984',
             '34591bb9193552e8eca3c56cce1356bf7fd093fde64148de9f81fb5ef9610500'),
}


def check_panel(st):
    editor = st['NG_HmiEdit']
    assert 'NG_UiText(point.name' not in editor
    assert 'point.name := Hmi.PointName' in editor and 'point.unit := Hmi.Unit' in editor
    assert 'Hub version 0' in st['NG_UiText'] and '消息 ID' in st['NG_UiText']
    edit = translate(section(editor,PERIOD,APPLY),Nav='PERIOD',d=1,
                     NG_Range=lambda v,lo,hi,_:lo<=int(v)<=hi)
    for poll,valid in ((0,False),(10,True),(30,True),(31,False)):
        points = [Obj(name='voltage',unit='V',pollIntervalMs=5,reportIntervalMs=12,staleAfterMs=t)
                  for t in (1,100,30,1)]
        edit(Hmi=Obj(DevicePollMs=str(poll),DeviceReportMs='80'),Draft=Obj(DeviceCount=1,Points=points),
             device=Obj(PointStart=1,PointCount=2),Dirty=False)
        assert edit.Dirty==valid
        if poll==31:assert edit.Hmi.Status=='INVALID_STALE_INTERVAL'
        for i,p in enumerate(points):
            assert (p.pollIntervalMs,p.reportIntervalMs)==((poll,80) if valid and i in (1,2) else (5,12))
            assert (p.name,p.unit,p.staleAfterMs)==('voltage','V',(1,100,30,1)[i])


def check_dispatch(before, after):
    assert after.count('LastGoodJson:=TO_STRING(Meters[d].LastGoodTimestamp')==1
    for token in ('NowMs>=LastHeartbeat+30000','NowMs>=LastHeartbeat+5000',
                  'NextSendAt:=Mqtt.TxSubmitMonoMs+334','DeviceSignatures[EventTxIndex]:=EventTxSignature'):
        assert token in before and token in after
    assert before.count('Dropped:=CaptureBuffer.DroppedUnsentBatches')==after.count('Dropped:=CaptureBuffer.DroppedUnsentBatches')
    identity = translate(section(after,'TelemetryAllowed := NOT','IF RxStage=30 THEN'),
                         Active=Obj(Version=45,MessageId='id'))
    for local,hub,managed,paused in [(False,True,True,False),(True,True,False,True),
                                     (True,False,True,True),(True,False,False,False)]:
        identity(Durable=Obj(LocalChanges=local,HasHubBaseline=hub,Managed=managed))
        assert (identity.TelemetryAllowed,identity.HubActiveVersion,identity.HubActiveMessageId)==(
            (False,0,'') if paused else (True,45,'id'))
    known = {1:'s/45/DEGRADED/BAD_TIMEOUT',2:'s/45/DISABLED/BAD_TIMEOUT'}
    cases = [(7,{}),(7,dict(DeviceSignatures={1:known[1],2:''})),(0,dict(DeviceSignatures=known)),
             (4,dict(HeartbeatPending=True)),(4,dict(HeartbeatPending=True,TelemetryAllowed=False,HubActiveVersion=0)),
             (1,dict(HeartbeatPending=True,AckPending=True)),(2,dict(GetPending=True)),(3,dict(StatusPending=True)),
             (0,dict(TxActive=True)),(0,dict(Mqtt=Obj(Connected=False,TxBusy=False))),(0,dict(TelemetryAllowed=False)),
             (8,dict(TimeMode=True,NativeClock=Obj(RequestWanted=True,ControlAllowed=False))),
             (0,dict(TimeMode=True,NativeClock=Obj(RequestWanted=False,ControlAllowed=False)))]
    for kind,flags in cases:
        old, new = diagnostic(before,**flags), diagnostic(after,**flags)
        assert old[0]==new[0]==kind
        if kind:
            assert re.sub('native-[0-9a-z.\\-]+','dev',old[1])==re.sub('native-[0-9a-z.\\-]+','dev',new[1])
    heartbeat=json.loads(diagnostic(after,HeartbeatPending=True)[1])
    assert heartbeat['devices'][0]==json.loads(diagnostic(after)[1])['device']==dict(
        deviceId='d1',status='DEGRADED',lastError='BAD_TIMEOUT',lastGoodTimestamp=100)
    assert heartbeat['devices'][1]==dict(deviceId='d2',status='DISABLED',lastError=None,lastGoodTimestamp=None)
    assert heartbeat['points']==dict(total=2,good=1,bad=1) and heartbeat['queue']['droppedBatches']==7


class Stage2(TestCase):
    def test_routes(self):
        source = sources()
        for model,(version,project_sha,core_sha,carrier_sha) in PINS.items():
            folder=ROOT/'projects/candidates'/('AXCF'+model+'-B4-D4-20261229')
            project=pinned(ROOT/'projects/releases'/('AXCF'+model)/version/'project.pcwex',project_sha)
            path,_,base=parent(model)
            edits=standalone_changes(model,base)
            edits['Main']=edits['Main'].replace(path.parent.name,version)
            self.assertEqual(worksheets(project),worksheets(base)|edits)
            if model=='1252':
                self.assertNotIn('11502',worksheets(project)['NG_HmiEdit'])
            core=pinned(folder/'NG_Core_Supplier.pcwex',core_sha)
            carrier=pinned(folder/'compile-carrier.pcwex',carrier_sha)
            old, panel=baseline('P4' if model=='1252' else 'P6-ext')
            detached=panel_changes(panel,source,model)
            for n,text in detached.items():
                self.assertEqual((folder/(n+'.st')).read_text(encoding='utf8').strip(),text)
            self.assertTrue(all(variables(core,n)==variables(old,n) for n in worksheets(core)))
            self.assertEqual(worksheets(core)['NG_Core'],worksheets(carrier)['NG_Core'])
            self.assertIn('Gateway(Enable:=FALSE',worksheets(carrier)['Main'])
            self.assertEqual([n for n in core if n.endswith('.pcwlx')],[])
            self.assertEqual(set(worksheets(old)),set(worksheets(core)))
            self.assertEqual({n for n,b in worksheets(old).items() if b!=worksheets(core)[n]},
                             {'NG_Core','NG_SourceStateCore','NG_SourceResultCore'})
            for previous,actual,pou,ui in ((base,project,'Main',worksheets(project)),(old,core,'NG_Core',detached)):
                with self.subTest(model=model,pou=pou):
                    st=worksheets(actual)
                    check_panel(ui)
                    check_dispatch(worksheets(previous)[pou],st[pou])
                    for name in ('NG_Store','NG_ReadPoint','NG_Diagnostics','NG_GapLog','NG_Modbus'):
                        self.assertEqual(st[name],worksheets(previous)[name])
                    exercise(st)
                    admission(st)
                    clock_session(st)
                    reclaim(st)
                    replay(model,st)
                    if model=='2152':
                        for step in (20,100):stream(st['NG_Modbus'],step)
                    print(model,pou,'field settings, dispatch, capture, RAM, clock and replay passed')


if __name__=='__main__':
    main()
