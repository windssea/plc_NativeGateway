"""Read-only frozen worksheet differential tests. Run with ordinary Python, assertions on."""
import json, socket, struct, tempfile, re
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from types import SimpleNamespace as O
from contextlib import redirect_stdout
from io import StringIO
with redirect_stdout(StringIO()) as replay:
    from test_ng_replay import Block
from io import BytesIO

ROOT = Path(__file__).resolve().parents[1]
assertions = __debug__
if not assertions:
    raise RuntimeError("Requires assertions")
pins = ['1f8bf97af809fa4b03fa65a08796512df475eba2f17e16e962d120ac5ab516fb',
        '6a8313fe800a74c163c04f9bdf9a6e22ef9db21488c1e8922a9bdf461d72929c',
        'b7f99dd18201fab532dc3827800d16f3652557795e6654b0b0d9a3ea085f90d0']

def frozen():
    yield (ROOT/'projects/releases/AXCF2152/native-0.8.8/project.pcwex').read_bytes()
    for name in ['general-2.2.6','site-08-offline-2.2.7']:
        with ZipFile(ROOT/f'projects/libraries/delivery-verified/AXCF2152-{name}-verified.zip') as z:
            yield z.read('NG_Core.pcwlx')

def load(data, pin):
    assert sha256(data).hexdigest()==pin
    with ZipFile(BytesIO(data)) as z:
        return {n.split('/')[-2].split('.')[0]:z.read(n).decode('utf-8-sig').replace('\r\n','\n').strip()
                for n in z.namelist() if n.endswith('.st')}

def translate(s, /, **kw):
    s=re.sub(r'(?:BYTE|DWORD)#16#([0-9A-F]+)',r'0x\1',s).replace('LREAL#','')
    s=re.sub(r'WHILE (.*?) DO',r'FOR iteration:=1 TO 128 DO IF NOT (\1) THEN EXIT; END_IF;',s)
    s=s.replace('END_WHILE;', 'END_FOR;').replace('FunctionCode OR','FunctionCode |')
    s=s.replace('Rx[9] AND','Rx[9] &').replace('TO_DWORD(UIntValue) AND','TO_DWORD(UIntValue) &')
    return Block(s,TO_BYTE=int,TO_DWORD=int,TO_LINT=int,TO_LREAL=float,GET_MICROSECONDS=lambda _:0,**kw)

class Stub(O):
    def __call__(self,**kw):
        if hasattr(self,'fn'):
            self.fn(**kw)

def receive(sock,size):
    buf=bytearray()
    while len(buf)<size:
        part=sock.recv(size-len(buf))
        assert part
        buf.extend(part)
    return bytes(buf)

def modbus(st, client, meter):
    events=[]
    def emit(**k):
        k['Samples'][k['Index']].Quality=k['Quality']
        events.append([k['Quality'],k['Value'],k['UnixMs']])
    def poll(Cursor,PeriodMs,**kw):
        Cursor.NextDueMonoMs+=PeriodMs
    def real(REQ,BUFFER,**kw):
        if REQ:
            fb.ns['FloatValue']=struct.unpack('>f',bytes(BUFFER))[0]
    fb=translate(st,Socket=Stub(ACTIVE=True,HANDLE=1,BUSY=False),Send=Stub(ERROR=False,DONE=True),
        Receive=Stub(ERROR=False,NDR=False),ToFloat=Stub(fn=real),PollSlot=Stub(fn=poll,NominalDueMs=0),
        SourceResult=Stub(fn=emit,Accepted=True),Enable=True,Reset=False,MaxMergeGap=16,MaxGapSpan=40,
        FloatValue=0,MaxTimeoutRetries=2,InterFrameGapMs=0,UnixMs=1800000000000,NowMs=10)
    initial=fb.ns.copy()
    cases=[]
    def start(area='holding_register',kind='uint16',order='AB',retry=0,holes=False):
        events.clear()
        fb.ns.update(initial)
        fb.Receive.NDR=False
        fb.Socket.ACTIVE=True
        for key in ['Tx','Chunk','Rx','Decode','BlockIndices','SavedNextDue','BlockNominalDue']:
            fb.ns[key]=[0]*260 if key!='Decode' else [0]*4
        if 'LateCount' in fb.ns:
            fb.ns.update(Rx=[0]*520, LateIds=[0]*11)
        device=O(host='127.0.0.1',enabled=True,unitId=9,port=meter.getsockname()[1],retryCount=retry,
                 PointCount=1+holes,PointStart=1,requestTimeoutMs=500,connectTimeoutMs=500,
                 maxReadRegisters=120,hasMaxRegisterGap=False)
        points=[None]+[O(enabled=True,area=area,address=321+i*3,dataType=kind,byteOrder=order,
                          scale=1 if kind=='bool' else 1.5,offset=0 if kind=='bool' else -2,pollIntervalMs=1000)
                       for i in range(device.PointCount)]
        buf=O(PollStartBudget=8,ConnectBudget=8,SourceWorkUs=0,ActiveSlot=1,SamplingGeneration=1,
              Configs={1:O(Generation=1)},Cursors={i:O(NextDueMonoMs=0) for i in [1,2]})
        fb(Device=device,Points=points,Samples={i:O(NextPollMs=0) for i in [1,2]},Buffer=buf)
        fb()
        fb()
        return request()
    def request():
        assert fb.State==18,fb.State
        fb()
        client.sendall(bytes(fb.Tx[:12]))
        packet=receive(meter,12)
        fb()
        assert fb.State==30
        return packet
    def feed(data):
        meter.sendall(data)
        fb.Receive.NDR=True
        fb.Receive.DATA_CNT=len(data)
        fb(Chunk=receive(client,len(data)))
        fb.Receive.NDR=False
        for _ in range(3):
            if fb.State==40:fb()
    def reply(q,payload=b'\x00\x06'):
        return q[:4]+bytes([0,len(payload)+3])+q[6:8]+bytes([len(payload)])+payload
    for fc,area in enumerate(['coil','discrete_input','holding_register','input_register'],1):
        types=[('bool','B',254),('bool','B',255)] if fc<3 else [
            ('uint16','H',60001),('int16','h',-2345),('uint32','I',4000123456),
            ('int32','i',-123456789),('float32','f',-123.625)]
        for kind,fmt,num in types:
            raw=struct.pack('>'+fmt,num)
            for order in {1:[''],2:['AB','BA'],4:['ABCD','BADC','CDAB','DCBA']}[len(raw)]:
                q=start(area,kind,order)
                assert struct.unpack('>HHHBBHH',q)==(1,0,6,9,fc,321,max(1,len(raw)//2))
                frame=reply(q,bytes(raw[ord(x)-65] for x in order) if order else raw)
                feed(frame[:5])
                assert not events and fb.State==30
                feed(frame[5:])
                assert events==[['GOOD',num*1.5-2 if order else num&1,fb.UnixMs]],(kind,events)
                cases.append([fc,kind,order,q.hex(),frame.hex(),events[0]])
    for label,index,value in [('tid',1,9),('protocol',3,1),('unit',6,8),('function',7,4),
                              ('count',8,3),('short',5,2),('large',4,1),('exception',-1,0),
                              ('trailing',-1,0),('timeout',-1,0),('disconnect',-1,0)]:
        q=start()
        bad=bytearray(reply(q))
        quality='BAD_PROTOCOL'
        if index>=0:
            bad[index]=value
            feed(bad)
        elif label=='exception':
            feed(q[:5]+bytes([3,9,131,2]))
        elif label=='trailing':
            feed(bad+bad)
        elif label=='timeout':
            feed(bad[:8])
            fb(NowMs=fb.Deadline)
            quality='BAD_TIMEOUT'
        else:
            fb.Socket.ACTIVE=False
            fb()
            quality='BAD_CONNECTION'
        assert len(events)==1 and events[0][0]==quality,(label,events)
        if fb.State==90:
            fb.Socket.ACTIVE=False
            fb(NowMs=fb.RetryAt-1)
            assert fb.State==90
            fb(NowMs=fb.RetryAt)
            fb.Socket.ACTIVE=True
            fb()
            fb()
        assert fb.State==15
        fb(NowMs=max(fb.NowMs,1000))
        feed(reply(request()))
        assert len(events)==2 and events[-1][:2]==['GOOD',7]
        cases.append([label,quality,'GOOD'])
    q=start(holes=True)
    assert q[-1]==4
    feed(q[:5]+bytes([3,9,131,2]))
    assert fb.HoleMergeDisabled and not events and fb.Samples[2].NextPollMs==0
    for addr in [321,324]:
        single=request()
        assert struct.unpack('>HH',single[-4:])==(addr,1)
        feed(reply(single))
        fb()
    assert [x[0] for x in events]==['GOOD','GOOD']
    cases.append(['holes','exception','two singles'])
    q=start(retry=1)
    fb(NowMs=fb.Deadline)
    assert fb.State==16 and not events
    fb(NowMs=fb.NowMs+199)
    assert fb.State==16
    fb(NowMs=fb.NowMs+1)
    fresh=request()
    feed(reply(q,b'\x00\x01')+reply(fresh))
    assert fb.StaleDrains==1 and events==[['GOOD',7,fb.UnixMs]]
    cases.append(['retry','stale+fresh',events[0]])
    for word in [0x7f800000,0xff800000,0x7fc10000]:
        q=start(kind='float32',order='ABCD')
        feed(reply(q,word.to_bytes(4,'big')))
        assert events[0][0]=='BAD_DECODE'
        fb(NowMs=1000)
        feed(reply(request(),struct.pack('>f',6)))
        assert events[-1][:2]==['GOOD',7]
        cases.append([hex(word),'BAD_DECODE','GOOD'])
    return cases

def restart(st):
    # Execute actual CASE, substituting file FB outputs from local fixed-length JSON slots.
    code="Done := FALSE;\n"+st[st.index('CASE Stage OF'):]
    def encode(x):
        return json.dumps(x,default=vars,sort_keys=True).encode()
    def boot():
        return translate(code,Stage=0,FileTurnGranted=True,Save=False,Active=O(Generation=0),
                         Record=O(),SIZEOF=lambda _:512,OpenFile=O(Handle=1,Done=True),
                         CloseFile=O(Done=True,Error=False),ReadFile=O(Done=True,Error=False),
                         WriteFile=O(Done=True,Error=False,LengthWritten=512),CopyBytes=O(DONE=True),
                         Hash=O(Done=True))
    def cycle(f,stop=200):
        for _ in range(90):
            path=root/str(f.Slot)
            if f.Stage in (10,60,90):
                f.OpenFile.Error=f.Stage!=60 and (f.Legacy or f.V2 or f.V3 or f.V4 or not path.exists())
            if f.Stage in (20,100):
                raw=path.read_bytes()
                f.ReadFile.LengthRead=len(raw)
                if len(raw)==512:
                    f.ns['Record']=json.loads(raw,object_hook=lambda d:O(**d))
                else:
                    f.ns['Record']=O(Magic=0,FormatVersion=0,State=O(Generation=0))
            if f.Stage in (40,55,120):
                f.Hash.Digest=sha256(encode(f.Record.State)).hexdigest()
            if f.Stage==70:
                path.write_bytes(encode(f.Record).ljust(512))
            f(Save=False)
            if f.Stage==stop:return f
        raise AssertionError(f.Stage)
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        live=cycle(boot())
        assert live.Ready and live.Active.Generation==0
        for version in [45,46]:
            live(Save=True,Candidate=O(Config=O(Version=version),Requests=['ack-'+str(version)]))
            cycle(live)
            assert live.Done and live.Active.Config.Version==version
        observed={}
        def check(label,v):
            f=cycle(boot())
            assert f.Ready and f.Active.Generation==v-44
            if v>44:
                assert f.Active.Config.Version==v and f.Active.Requests==['ack-'+str(v)]
            observed[label]=[f.Active.Generation,f.ActiveSlot]
        check('both',46)
        newer=root/'2'
        valid=newer.read_bytes()
        for key,bad in [('truncated',valid[:22]),('corrupt',valid.replace(b'ack-46',b'ack-99')),
                        ('format',valid.replace(b'"FormatVersion": 5',b'"FormatVersion": 4'))]:
            newer.write_bytes(bad)
            check(key,45)
        newer.write_bytes(valid)
        live(Save=True,Candidate=O(Config=O(Version=47),Requests=['ack-47']))
        cycle(live,70)
        check('before_write',46)
        cycle(live,80)
        assert not live.Done and live.Active.Config.Version==46
        check('after_write_before_verify',47)
        newer.unlink()
        (root/'1').write_bytes(b'cut')
        check('none_valid',44)
        return observed

def ack(src):
    def fields():
        return translate(src['NG_AckFields'],Fields={})
    valid=translate(src['NG_ValidId'],MID=lambda s,n,i:s[i-1:i-1+n])
    wire=translate(src['NG_WireCode'],FIND=lambda s,x:s.find(x)+1,CONCAT=lambda *args:''.join(args))
    read=translate(src['NG_ReadAck'],RootFields=fields(),ErrorFields=fields(),GatewayId='test',
        NG_ValidId=lambda s:valid(s=s).NG_ValidId,NG_WireCode=lambda c,p:wire(Code=c,IsPatch=p).NG_WireCode,
        TRUNC_LINT=int,CONCAT=lambda *x:''.join(x),LEFT=lambda s,n:s[:n])
    def token(key,value):
        t=O(Key=key)
        tokens.append(t)
        if isinstance(value,dict):
            t.Kind=1
            for k,v in value.items():token(k,v)
        elif isinstance(value,list):
            t.Kind=2
            for v in value:token('',v)
        elif isinstance(value,str):
            t.Kind=3
            t.Text=value
            t.TextLength=len(value)
        else:
            t.Kind=4
            t.Number=value
        t.NextToken=len(tokens)
    stored=dict(schemaVersion=1,gatewayId='test',timestamp=9007199254740991,messageId='b-1',status='STORED',errors=[])
    def err(code):
        return dict(code=code,path='/x',message='fail')
    result={}
    def check(name,expected,**change):
        tokens[:]=[None]
        token('',stored|change)
        read(Doc=O(Tokens=tokens,Count=len(tokens)-1))
        actual='invalid' if not read.Valid else 'stored' if read.Stored else 'retry' if read.Retryable else 'terminal'
        assert actual==expected,(name,actual)
        result[name]=actual
    tokens=[]
    check('stored','stored')
    for key,bad in [('schemaVersion',2),('gatewayId','other'),('timestamp',-1),('timestamp',0.1),
                    ('timestamp',2**53),('messageId','-bad'),('status','OK'),('extra',3),('errors',[err('RESOURCE_LIMIT')])]:
        check(key+'='+str(bad),'invalid',**{key:bad})
    for code in ['UNKNOWN_CONFIG_VERSION','RESOURCE_LIMIT','STORAGE_ERROR','UNKNOWN_POINT','UNDEFINED']:
        check(code,{'UNKNOWN_POINT':'terminal','UNDEFINED':'invalid'}.get(code,'retry'),status='REJECTED',errors=[err(code)])
    for count,expected in [(0,'invalid'),(32,'retry'),(33,'invalid')]:
        check('errors'+str(count),expected,status='REJECTED',errors=[err('STORAGE_ERROR')]*count)
    check('mixed','terminal',status='REJECTED',errors=[err('RESOURCE_LIMIT'),err('UNKNOWN_POINT')])
    return result

def policy(st):
    code=st[st.index('selected:=NOT'):st.index('IF NOT selected')]
    fb=translate(code,p=1,s=1,ABS=abs)
    out={}
    for mode in ['cyclic','change','change_or_cyclic']:
        point=O(reportMode=mode,deadband=2,reportIntervalMs=1000,dataType='uint16')
        cursor=O(HasBaseline=True,Quality=2,Value=10,NextDue=1000)
        buf=O(ReportCursors={1:cursor},Configs={1:O(Config=O(Points={1:point}))},MissedReportSlotsTotal=0)
        for key,value,due,quality,expected in [('equal',12,500,2,False),('over',13,500,2,mode!='cyclic'),
                ('quality',10,500,3,True),('due',10,3100,2,mode!='change')]:
            event=O(Value=value,NominalDueMonoMs=due,Quality=quality,Kind=1)
            assert fb(Event=event,Buffer=buf).selected==expected
            out[mode+'/'+key]=expected
        assert buf.MissedReportSlotsTotal==(0 if mode=='change' else 2)
    return out

def config_ack(src):
    st=src.get('Main',src.get('NG_Core'))
    code=st[st.index('AckPayload := CONCAT'):st.index('AckPending := TRUE;')+len('AckPending := TRUE;')]
    wire=translate(src['NG_WireCode'],FIND=lambda s,x:s.find(x)+1,CONCAT=lambda *args:''.join(args))
    fb=translate(code,NG_Quote=json.dumps,TO_STRING=lambda n,fmt:str(n),CONCAT=lambda *args:''.join(args),
                 NG_WireCode=lambda c,p:wire(Code=c,IsPatch=p).NG_WireCode,Prefix='test/',
                 RequestId='r47',RequestVersion=47,AckMessage='error')
    rows=[]
    for patch,error,active in [(False,'',47),(False,'VERSION_CONFLICT',46),(True,'',47),
                               (True,'RETAINED_PATCH',46),(True,'BASE_CONFIG_MISMATCH',0)]:
        fb(IsPatch=patch,Result='REJECTED' if error else 'APPLIED',ErrorCode=error,
           HubActiveVersion=active,HubActiveMessageId='r'+str(active),AckPending=False)
        data=json.loads('{"schemaVersion":1'+fb.AckPayload)
        assert fb.AckPending and fb.AckTopic==('test/config/patch/ack' if patch else 'test/config/ack')
        assert data['activeConfigVersion']==active and data['configVersion']==47 and data['messageId']=='r47'
        assert [e['code'] for e in data['errors']]==(['OPERATION_CONFLICT' if error=='RETAINED_PATCH' else error] if error else [])
        if patch:
            assert data['appliedConfigVersion']==(None if error else 47)
            assert data['activeMessageId']==('r'+str(active) if active else None)
        else:
            assert 'appliedConfigVersion' not in data
        rows.append([fb.AckTopic,data])
    return rows

def limits(src,editor):
    st=editor['NG_HmiEdit']
    start=st.index("IF (Nav = 'PERIOD')")
    edit=translate(st[start:st.index('IF Hmi.Apply',start)],Nav='PERIOD',d=1,
                   NG_Range=lambda v,lo,hi,_:lo<=int(v)<=hi)
    for poll,report,ok in [(1,1,True),(28800000,86400000,True),(0,1,False),(1,86400001,False),(28800001,1,False)]:
        pts=[O(pollIntervalMs=10,reportIntervalMs=10,staleAfterMs=30) for _ in range(35)]
        edit(Hmi=O(DevicePollMs=str(poll),DeviceReportMs=str(report)),Draft=O(DeviceCount=2,Points=pts),
             device=O(PointStart=2,PointCount=32),Dirty=False)
        assert edit.Dirty==ok
        for i,pt in enumerate(pts):
            assert (pt.pollIntervalMs,pt.reportIntervalMs,pt.staleAfterMs)==(
                (poll,report,max(30,poll*3)) if ok and 2<=i<=33 else (10,10,30))
    check=translate(src['NG_CheckConfig'],NG_IPv4=lambda _:True,NG_ValidId=lambda _:True)
    dev=[None]+[O(deviceId='d'+str(i),host='127.0.0.1',port=502,connectTimeoutMs=1000,requestTimeoutMs=500,
                  retryCount=1,maxReadRegisters=120,hasMaxRegisterGap=False,PointCount=32 if i<10 else 0,
                  PointStart=1+i*32) for i in range(50)]
    pts=[None]+[O(pointId='p'+str(i),address=65534,area='holding_register',byteOrder='ABCD',dataType='float32',
                  pollIntervalMs=1000,reportIntervalMs=1000,staleAfterMs=3000,deadband=1,reportMode='change')
                for i in range(320)]
    cfg=O(PointCount=320,DeviceCount=50,Devices=dev,Points=pts,batchIntervalMs=1000,maxBatchPoints=500)
    assert check(Config=cfg).NG_CheckConfig==''
    errors={}
    for obj,key,value in [(cfg,'DeviceCount',51),(cfg,'PointCount',321),(dev[1],'PointCount',33),
                          (pts[1],'address',65535),(pts[1],'byteOrder','BA'),(pts[1],'area','coil'),
                          (pts[1],'reportMode','other'),(pts[1],'staleAfterMs',999),(pts[1],'deadband',-1)]:
        old=getattr(obj,key)
        setattr(obj,key,value)
        error=check().NG_CheckConfig
        assert error
        errors[key+str(value)]=error
        setattr(obj,key,old)
    return dict(bulk_cases=5,accepted=[50,320,32],rejections=errors)

def main():
    sources=[load(data,h) for data,h in zip(frozen(),pins,strict=True)]
    hmi_pins=['a25df99539312ce6212daa860fba650105a626c31020dbde4e660a15b5244957',
              'dcb1a09d5757d851d000a8114beba5e97f312656ec148943a9d7384e002aced7']
    editors=[sources[0]]
    for file,pin in zip(sorted((ROOT/'projects/libraries/delivery-verified').glob('AXCF2152-*-verified.zip')),hmi_pins,strict=True):
        with ZipFile(file) as z:
            editors.append(load(z.read('NG_HMI.pcwlx'),pin))
    with socket.socket() as server:
        server.bind(('127.0.0.1',0))
        server.listen(1)
        with socket.create_connection(server.getsockname(),timeout=2) as client,server.accept()[0] as meter:
            meter.settimeout(2)
            results=[modbus(src['NG_Modbus'],client,meter) for src in sources]
    assert results[0]==results[1]==results[2]
    checks=[dict(limits=limits(src,editor),restart=restart(src["NG_Store"]),data_ack=ack(src),config_ack=config_ack(src),
                 policy=policy(src["NG_ReportPolicy"])) for src,editor in zip(sources,editors)]
    assert checks[0]==checks[1]==checks[2]
    hashes={k:[sha256(src[k].encode()).hexdigest() if k in src else None for src in sources]
            for k in sorted(set().union(*sources))}
    print(json.dumps(dict(order=['0.8.8','2.2.6','2.2.7'],pins=pins,hmi_pins=hmi_pins,worksheet_sha256=hashes,
        equal_across_three=True,modbus=results[0],**checks[0],library_replay=json.loads(replay.getvalue())),
        ensure_ascii=True,indent=2))

if __name__=='__main__':
    main()
