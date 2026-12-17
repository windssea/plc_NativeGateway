"""Isolated regression for 2.2.6. No network, controller or live credentials.
Pass Engineer's generated ng_gatewaypanel.json as argv[1].
"""
from test_ng_session import compile_scan, ScanReturn, clone
from types import SimpleNamespace
from pathlib import Path
from zipfile import ZipFile
import sys,json,hashlib,re,ipaddress

kit=Path(__file__).resolve().parents[1]/'projects/libraries/AXCF2152-2.2.6'
panel=Path(sys.argv[1])
def pinned(p,h):
    if hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError(p)
pinned(panel,'ea4d7b7fd1b3bd4fe6a931c5c011ea3a1485a9ac9451b4dd9be619dc5677594d')
actions=[a for o in json.loads(panel.read_bytes())['Objects'] for a in o.get('Actions',[])]
st={}
for lib,h in [('NG_Core','6a8313fe800a74c163c04f9bdf9a6e22ef9db21488c1e8922a9bdf461d72929c'),
              ('NG_HMI','a25df99539312ce6212daa860fba650105a626c31020dbde4e660a15b5244957')]:
    p=kit/(lib+'.pcwlx')
    pinned(p,h)
    with ZipFile(p) as z:
        for n in z.namelist():
            if n.endswith('.st'):st[n.split('/')[-2].split('.')[0]]=z.read(n).decode('utf-8-sig').replace('\r\n','\n')
class Data(SimpleNamespace):
    def __getattr__(self,k):
        if k.startswith('__'):raise AttributeError(k)
        return 0
def valid_ip(s):
    try:return bool(ipaddress.IPv4Address(s))
    except ValueError:return False
def number(s,low,high,whole):
    try:return bool(re.fullmatch(r'-?\d+(\.\d+)?',str(s))) and low<=float(s)<=high and (not whole or float(s).is_integer())
    except ValueError:return False
def scan(src):
    code,names,strings=compile_scan(src)
    def run(ns,**inputs):
        for k in names:ns.setdefault(k,0)
        ns.update({f'__lit{i}':s for i,s in enumerate(strings)})
        ns.update(clone=clone,ScanReturn=ScanReturn,LEN=len,LEFT=lambda s,n:s[:n],RIGHT=lambda s,n:s[-n:],
                  TO_INT=int,TO_UDINT=int,TO_USINT=int,TO_UINT=int,TO_LREAL=float,TO_STRING=lambda v,f:str(v).lower(),
                  NG_IPv4=valid_ip,NG_ValidId=lambda s:bool(re.fullmatch('[A-Za-z0-9_.-]+',s)),NG_Range=number,
                  NG_UiText=lambda s,e:s,NG_CheckConfig=validate,MAX=max,MIN=min,CONCAT=lambda *v:''.join(v))
        ns.update(inputs)
        try:exec(code,ns)
        except ScanReturn:pass
        return ns
    return run
check=scan(st['NG_CheckConfig'])
def validate(c):return check({},Config=c)['NG_CheckConfig']
class Block:
    def __init__(self,fn,**data):self.f=fn;self.ns=data
    def __call__(self,**kw):self.f(self.ns,**kw)
    def __getattr__(self,k):return self.ns[k]
editor=scan('\n'.join(st['NG_HmiEdit'].splitlines()[:221]))
bridge=scan(re.sub(r'\bHMI\b','Hmi',st['NG_HMI_Bridge']))
core=st['NG_Core'].splitlines()
submit=scan('\n'.join(core[336:425]))
finish=scan('\n'.join(core[45:52]))
store_src=st['NG_Store']
store=scan('Done:=FALSE; CASE Stage OF\n'+store_src[store_src.index('50: IF CopyBytes.DONE'):].replace('DWORD#16#4E475735','1313298229'))
def persist(current,candidate,fault=''):
    io=dict(SIZEOF=lambda _:128,CopyBytes=Data(DONE=True),Hash=Data(Done=True,Digest='digest'),
            OpenFile=Data(Done=True),WriteFile=Data(Done=True,LengthWritten=128),
            CloseFile=Data(Done=True),ReadFile=Data(Done=True,LengthRead=128))
    s=dict(Stage=200,Prev=False,Save=True,FileTurnGranted=True,Active=clone(current),ActiveSlot=1,
           Record=Data(),Candidate=candidate,**io)
    for _ in range(20):
        if s['Stage']==70 and fault=='short_write':s['WriteFile'].LengthWritten=127
        if s['Stage']==100:
            s['Record']=clone(s['Verify'])
            if fault=='short_read':s['ReadFile'].LengthRead=127
            if fault=='generation':s['Record'].State.Generation+=1
            if fault=='format':s['Record'].FormatVersion=4
            if fault=='close':s['CloseFile'].Error=True
            if fault=='digest':s['Record'].Digest='bad'
            if fault=='rehash':s['Hash'].Digest='bad'
        store(s)
        s['Save']=False
        if s['Stage']==200:break
    assert s['Stage']==200 and bool(s['Error'])==bool(fault) and bool(s['Done'])!=bool(fault)
    assert s['Active'].Generation==current.Generation+int(not fault)
    return s
def config():
    return Data(Version=45,MessageId='isolated',enabled=False,batchIntervalMs=1000,maxBatchPoints=32,
                Devices=[Data() for _ in range(51)],Points=[Data() for _ in range(321)])
edit=Block(editor,Change=Block(scan(st['NG_EditDevice'])),EmptyDraft=config(),EmptyBroker=Data(),NewBroker=Data(),
           BlankDevice=Data(),BlankPoint=Data(),EditPoints=[Data() for _ in range(33)],rows=['']*9)
b=Data(GatewayId='fixture',BrokerUri='tcp://isolated',UserName='',Password='fixture-only',UtcOffsetMinutes=0)
db=Data(Generation=10,Bootstrap=b,Config=config(),Managed=False,LocalRevision=1,HasHubBaseline=False,Requests=[Data() for _ in range(33)])
ns=dict(Panel=edit,Hmi=Data(),EmptyHmi=Data(),EmptyDraft=config(),EmptyBroker=Data(),NewBroker=Data(),States=[],Samples=[],
        AgentVersion='fixture',CommandResult='',CommandId=0,CommandAckId=0,SessionId=0,MaintenanceAuthorized=False,IdentityAuthorized=False,
        ClearAuthorized=False,BrokerAuthorized=False,ResetAuthorized=False,NowMs=10,PermitUntilMs=1000,StoreBusy=False,Busy=False)
def click(action=None,**kw):
    if action:
        dest,val=('GW_Nav',str(action)) if isinstance(action,int) else (action,'TRUE')
        assert any(a['Type']=='WriteValueAction' and a['DestinationVariable']==dest and str(a['SourceConstant'])==val for a in actions),action
        kw[dest]=action if isinstance(action,int) else True
    return bridge(ns,Active=db.Config,Bootstrap=db.Bootstrap,Managed=db.Managed,LocalRevision=db.LocalRevision,**kw)['Hmi']
events=[]
pinned(kit/'CustomerHost.pcwex','fd378d4fbaa24394fb4343925476576b15143f8e9e5a2b89804b1ac520ab690b')
with ZipFile(kit/'CustomerHost.pcwex') as z:
    main=z.read('PROJECT/Logical%20Elements/Main.pou/Code.st').decode('utf-8-sig').splitlines()
guard=scan('\n'.join(main[22:34]))
dispatch=scan('\n'.join(main[100:127]))
ack=scan('\n'.join(main[92:100]))
def command(expected='APPLIED',**kw):
    global db
    op,=[i for i,k in enumerate(['Submit','SubmitMode','SubmitBroker','SubmitReset'],1) if ns[k]]
    host=dict(AgentCore=Data(InterfaceVersion=22,AgentVersion='native-0.8.9-dev.7cf3c90a97fd0ab6',
                             SnapshotGeneration=db.Generation,Managed=db.Managed),AgentPanel=Data(**dict(ns,InterfaceVersion=21)),
              AgentViewBroker=db.Bootstrap,AgentEnable=True,AgentSessionAuthorized=True,AgentExclusiveSession=True,
              AgentMaintenancePermit=ns['MaintenanceAuthorized'],AgentSessionId=ns['SessionId'],AgentPermitUntilMs=1000,
              AgentNowMs=10,AgentPriorSession=0,AgentOwner=0,AgentOpcode=0,AgentBroker=Data(),AgentClear=False,
              AgentIdentityPermit=ns['IdentityAuthorized'],AgentBrokerPermit=ns['BrokerAuthorized'],
              AgentResetPermit=ns['ResetAuthorized'],AgentClearPermit=ns['ClearAuthorized'],AgentTransactionBusy=False,
              AgentCommand=ns['CommandId'],AgentLastAck=ns['CommandAckId'],HMI=ns['Hmi'])
    assert not guard(host)['AgentCanEdit']
    assert guard(host)['AgentCanEdit']
    dispatch(host)
    assert host['AgentOpcode']==op and host['AgentCommand']==ns['CommandId']+1
    assert not guard(dict(host,AgentSessionId=2,AgentPriorSession=2))['AgentAllowDelivery']
    assert not guard(dict(host,AgentNowMs=1000))['AgentAllowDelivery']
    assert guard(host)['AgentAllowDelivery']
    ns['CommandId']=host['AgentCommand']
    context=dict(CommandId=ns['CommandId'],CommandAckId=ns['CommandAckId'],PendingCommandId=0,Enable=True,AllowMaintenance=True,
        StartupReady=True,StoreFinishing=False,Store=Data(),RxStage=0,AckPending=False,SaveReason=0,ExpectedGeneration=db.Generation,
        Durable=db,Opcode=op,RequestedConfig=ns['Draft'],Active=db.Config,ManagedRequest=ns['NewManaged'],ClearLocalOnSwitch=ns['ClearConfig'],
        RequestedBroker=ns['NewBroker'],AllowIdentityChange=ns['IdentityAuthorized'],AllowReset=ns['ResetAuthorized'],Bootstrap=db.Bootstrap,
        CaptureBuffer=Data(),Delivery=Data(),TxActive=False,QueueCount=0,BlankConfig=config(),UnixMs=3000)
    context.update(ExpectedGeneration=host['AgentExpectedGeneration'],AllowMaintenance=host['AgentAllowDelivery'],
                   RequestedConfig=host['AgentRequested'],ManagedRequest=host['AgentNewMode'],
                   ClearLocalOnSwitch=host['AgentClear'],RequestedBroker=host['AgentBroker'])
    context.update(kw)
    c=submit(context)
    if c['CommandResult']=='PERSISTING':
        assert c['CommandAckId']<ns['CommandId']
        result=persist(db,c['Pending'],'rehash' if expected=='STORAGE_ERROR' else '')
        db=result['Active']
        finish(c,Store=Data(Done=result['Done'],Error=result['Error']))
    assert c['CommandResult']==expected and c['CommandAckId']==ns['CommandId'],c['CommandResult']
    assert click(CommandAckId=c['CommandAckId'],CommandResult=c['CommandResult']).Status==expected
    host['AgentCore'].CommandAckId=c['CommandAckId']
    host['AgentCore'].CommandResult=c['CommandResult']
    ack(host)
    assert host['AgentReason']==expected and host['AgentOwner']==0 and not host['AgentBroker'].Password
    events.append([op,expected])
assert click(36).Status=='DISALLOWED'
h=click(SessionId=1,MaintenanceAuthorized=True)
click(12)
h.__dict__.update(DeviceIndex='1',PointIndex='1',DeviceId='d1',DeviceName='dev',Host='invalid',Port='502',UnitId='1',
                  ConnectTimeoutMs='2000',RequestTimeoutMs='1000',RetryCount='1',DeviceEnabled='true')
assert click('GW_SaveDevice').Status.startswith('Invalid device')
h.Host='127.0.0.1'
click('GW_SaveDevice')
assert edit.Draft.DeviceCount==1
h.DeviceName='edited';click('GW_SaveDevice')
assert edit.Draft.Devices[1].name=='edited'
click(13)
h.__dict__.update(PointIndex='1',PointId='p1',PointName='watts',PollIntervalMs='5000',ReportIntervalMs='5000',StaleAfterMs='15000',
                  Address='1',Scale='1',Offset='0',Deadband='0',Unit='W',PointEnabled='true')
for n in (43,46,50):click(n)
click('GW_SavePoint')
assert edit.Draft.PointCount==1,h.Status
h.Address='2';click('GW_SavePoint')
assert edit.Draft.Points[1].address==2
click(36);command('STORAGE_ERROR')
assert db.Config.PointCount==0 and edit.Dirty
click(36);command()
assert db.Config.PointCount==1 and edit.Draft.Points[1].address==2
click('GW_RemovePoint');assert edit.Draft.PointCount==0
click('GW_RemoveDevice');assert edit.Draft.DeviceCount==0
click(36);command('VERSION_CONFLICT',ExpectedGeneration=0)
click(36);command()
assert db.Config.DeviceCount==0
assert click(58).Status=='BROKER_DISALLOWED'
h.BrokerUri='ssl://fixture';h.Password='changed-fixture'
click(58,BrokerAuthorized=True);command()
assert db.Bootstrap.Password=='changed-fixture' and not h.Password
click(58);command();assert db.Bootstrap.Password=='changed-fixture'
h.BrokerGatewayId='different'
assert click(58).Status=='IDENTITY_CHANGE_DISALLOWED'
h.BrokerGatewayId=db.Bootstrap.GatewayId
click(41);click(68);command()
assert db.Managed and click(12).Status.startswith('HUB_MANAGED')
click(42);click(66);click(68);command()
assert not db.Managed
click(41);click(68);command()
click(42);assert click(67).Status=='CLEAR_DISALLOWED'
click(67,ClearAuthorized=True);click(68);command()
assert db.LocalChanges and not db.Managed and db.Config.DeviceCount==0
assert click(70).Status=='RESET_DISALLOWED'
click(69);click(70,ResetAuthorized=True);command('DRAIN_REQUIRED',QueueCount=1)
click(69);click(70);command()
assert not db.HasHubBaseline and db.Config.PointCount==0
faults=['short_write','short_read','generation','format','close','digest','rehash']
for fault in faults:
    assert persist(db,config(),fault)['Active']==db
print(json.dumps(dict(actions=len(actions),commands=events,device_and_point_crud=True,broker_replace_keep=True,mode=True,
    failed_storage_checks=faults,real_plc=False,method='translated editor, bridge, host guard/dispatch/ack, core commands and store; actual panel constants, simulated file primitives and hash'),indent=2))
