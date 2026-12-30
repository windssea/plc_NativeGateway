"""Exercise the released bridge, period edit and submission guard in a single scan."""
import json
import re
from itertools import combinations
from xml.etree import ElementTree as ET
from types import SimpleNamespace as Obj

from ng_common import ROOT, baseline, worksheets, read_archive, pinned, variables
from ng_2216 import CAPTIONS, LOGIC, MANIFEST, ROUTES, fix_caption, folder, verify_pair
from ng_review_fixes import parent, changes
from verify_ng_stream import dependency
from test_ng_x1 import admission, clock_session, reclaim
from test_ng_replay import replay
from test_c1_2152 import check_home, stream
from test_ng_modbus_stream import matrix
from test_ng_common import exercise
from ng_stage2 import section, PERIOD
from test_ng_088_matrix import translate


def scan(bridge, editor, nav, apply, poll):
    flags = {name: False for name in ('Load','LoadPoint','SaveDevice','SavePoint',
                                      'RemoveDevice','RemovePoint','Apply','SaveBroker')}
    hmi = Obj(**flags, Navigation='', DevicePollMs=str(poll), DeviceReportMs='80',
              Enabled='true', BatchIntervalMs='100', MaxBatchPoints='20', Status='')
    inputs = {'GW_'+name: value for name,value in flags.items()}
    inputs['GW_Apply'] = apply
    translate(section(bridge,'CASE GW_Nav OF','Panel(Purge:=FALSE'),
              HMI=hmi, GW_Nav=nav, **inputs)()
    draft = Obj(DeviceCount=1, Points=[None]+[Obj(pollIntervalMs=10,staleAfterMs=t) for t in (100,30)])
    panel = translate(section(editor, PERIOD, 'IF Hmi.SwitchMode THEN'),
                      Hmi=hmi, Nav=hmi.Navigation, d=1, Draft=draft,
                      device=Obj(PointStart=1,PointCount=2), Active=Obj(Version=45),
                      BaseVersion=45, BaseRevision=1, LocalRevision=1, Submit=False,
                      NG_Range=lambda v,lo,hi,_:lo<=int(v)<=hi, NG_CheckConfig=lambda _: '')()
    result = translate(section(bridge,'IF Panel.Submit AND','ELSIF Panel.SubmitMode')+'END_IF;',
                       Panel=panel, Managed=False, Submit=False)()
    return result.Submit, hmi.Status, [p.pollIntervalMs for p in draft.Points[1:]]


def original(model):
    return (ROOT/f'projects/candidates/AXCF{model}-B4-D4-20261229/NG_HmiEdit.st').read_text('utf-8')


def check_routes(model, st):
    exercise(st)
    admission(st)
    clock_session(st)
    reclaim(st)
    replay(model,st)


def captions(before, after, key):
    previous=before.copy()
    fix_caption(previous)
    for name in (key,key+'.locres'):
        assert previous[name]==after[name]
    assert b'Text="Hub config version"' in before[key]
    s=after[key].decode('utf-8-sig')
    assert s.index('Text="现场配置版本"') < s.index('Text="Local config version"') < s.index('HMI.ActiveVersion')
    assert s.index('Text="最近平台配置版本"') < s.index('Text="Saved Hub version"') < s.index('HMI.HubBaselineVersion')


def rect(node):
    return tuple(int(node.findtext(k)) for k in ('Location/X','Location/Y','Size/Width','Size/Height'))


def intersects(a,b):
    x,y,w,h=a
    u,v,s,t=b
    return x<u+s and u<x+w and y<v+t and v<y+h


def check_layout(key, name, host, hmi):
    page,=[ET.fromstring(b) for n,b in host.items() if n.endswith('.hmipagedef') and b'NG_GatewayPanel' in b]
    doc=ET.fromstring(hmi[LOGIC+'NG_GatewayPanel.hmisymbol/Definition'])
    objects={e.get('ID'):e for e in doc.iter('HmiObject')}
    assert len(objects)==509
    assert (page.findtext('Size/Width'),page.findtext('Size/Height'))==('1280','1068')
    instance=page.find(".//*[@ID='GatewayPanel1']")
    assert instance.findtext('Location/X')==instance.findtext('Location/Y')=='0'
    assert objects['NG4_3'].get('Text')=='NativeGateway' and objects['NG4_3'].get('FontSize')=='27'
    assert objects['NG4_4'].findtext('.//ExpressionLine')=='HMI.AgentVersion'
    assert objects['NG4_33'].findtext('.//ExpressionLine')=='HMI.ActiveVersion'
    assert 'HMI.HubBaselineVersion' in [e.text for e in objects['NG4_397'].iter('ExpressionLine')]
    for ids,lang,expr in [((2,3,4,5,7),'English','(HMI.English)'),
                          ((2,3,4,6,8),'中文','(NOT HMI.English)')]:
        shown=[objects['NG4_'+str(i)] for i in ids]
        assert shown[-1].get('Text')==lang and shown[-1].findtext('.//ExpressionLine')==expr
        assert not any(intersects(rect(a),rect(b)) for a,b in combinations(shown,2))
    esm,=[ET.fromstring(v) for k,v in host.items() if k.endswith('.esmc')]
    task,=esm.findall(".//Task[@taskType='CyclicTask']")
    if key.startswith('1252'):
        assert len(esm.findall('.//Esm'))==1
    assert int(task.get('intervalTime'))==(100000000 if key.startswith('2152') and name=='CustomerHost' else 20000000)
    rights=[v for n,b in host.items() if n.endswith('.ds') for v in re.findall(rb"HMI:AccessRights'\][^>]*>(\d+)",b)]
    assert rights==([b'0'] if name=='NativeGateway' else [b'2'])
    back=page.find(".//*[@ID='OpenHome']")
    if name=='AgentStarter':
        assert back is None
        return
    start,=[e for e in ET.fromstring(host[MANIFEST]).iter() if e.findtext('{*}StartPage')=='True']
    action,=back.findall('Action')
    assert action.get('Gesture')=='Click' and action.get('Page')==start.findtext('{*}Id')
    x,y,w,h=rect(back)
    assert (x,y)==(int(back.findtext('Origin/X')),int(back.findtext('Origin/Y')))
    assert 0<=x<x+w<=1280 and 0<=y<y+h<=1068
    collisions=[k for k,o in objects.items() if intersects(rect(o),rect(back))]
    if name=='NativeGateway':
        assert back.get('Text')=='返回 / Back' and back.get('FontSize')=='16'
        if key=='2152':
            assert rect(objects['NG4_3'])==(244,15,248,38)
            assert (x,y,w,h)==(370,13,108,36) and collisions==['NG4_1','NG4_3']
            return
        assert (x,y,w,h)==(1140,1012,108,36)
    else:
        assert (x,y,w,h)==(1088,1012,160,40)
    assert not collisions,collisions


def test_releases():
    for key,route in ROUTES.items():
        model=key[:4]
        bridge = worksheets(baseline(route)[1])['NG_HMI_Bridge']
        assert scan(bridge,original(model),14,True,31)[0]
        version,core,hmi,_ = verify_pair(key,True)
        if key in CAPTIONS:
            old_version,old_core,old_hmi,_=verify_pair(CAPTIONS[key],True)
            assert version==old_version and worksheets(core)==worksheets(old_core)
            captions(old_hmi,hmi,LOGIC+'NG_GatewayPanel.hmisymbol/Definition')
        panel = worksheets(hmi)
        assert len(panel)==5 and len(worksheets(core))==62
        assert panel['NG_HMI_Bridge']==bridge
        assert panel['NG_UiText'].count("Value='Waiting for initial Hub configuration.'")==2
        editor = panel['NG_HmiEdit']
        assert scan(bridge,editor,14,True,31)==(False,'INVALID_STALE_INTERVAL',[10,10])
        assert scan(bridge,editor,14,True,30)[::2]==(False,[30,30])
        assert scan(bridge,editor,0,True,31)[::2]==(True,[10,10])
        for name,home,page in [('AgentStarter','Home','Home'),('CustomerHost','Home','Gateway'),
                               ('NativeGateway','Gateway','Agent')]:
            if name=='NativeGateway' and model!='2152':
                continue
            host=read_archive(folder(key)/(name+'.pcwex'))
            check_home(host,home,page)
            check_layout(key,name,host,hmi)
            dependency(host,'NG_Core',core)
            dependency(host,'NG_HMI',hmi)
            main=worksheets(host)['Main']
            assert main.count('AgentCore(')==1 and "AgentVersion:='"+version+"';" in main
            if name=='NativeGateway':
                assert 'AgentCanEdit:=LocalTestEnabled AND AgentEnable AND AgentCore.Ready' in main
                assert 'AgentAllowDelivery:=AgentCanEdit AND (AgentOwner=AgentSessionId)' in main
                assert 'NOT Sim1.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy' in main
            else:
                assert 'AgentExclusiveSession' in main and 'AgentSessionAuthorized' in main
            if name=='AgentStarter':
                assert 'FileTurnGranted:=TRUE' in main and set(worksheets(host))=={'Main'}
            else:
                assert 'FileTurnGranted:=NOT Logger.Busy' in main
                assert 'FileTurnGranted := NOT AgentCore.FileTurnBusy' in main
                assert 'LogPeriodUs : ULINT := ULINT#10000000' in variables(host,'CustomerLogWriter')
        st=worksheets(core)
        check_routes(model,st)
        if key!='1252':
            for step in (20,100):stream(st['NG_Modbus'],step)
            assert len(matrix(st['NG_Modbus']))==52
        print(key,'native pair, hosts, bridge, capture and replay OK')
    for model,version,digest in [
        ('2152','native-0.8.15-dev.f8aced53875c4e89','7252373095b56bac7cebb89c4925aa9a7bf35fc6bc74b666c71dc8c5bad080b6'),
        ('1252','native-0.8.15-dev.5e937ecf3b05883b','ad3a49a1a70d7c5b9bfd80a7f6e50dd543bddac4e69cd0c94f23956f8697580c')]:
        path,_,base=parent(model)
        files=pinned(path.parent.with_name(version)/'project.pcwex',digest)
        st=worksheets(files)
        edits,decl=changes(model,base)
        edits['Main']=edits['Main'].replace(path.parent.name,version)
        assert st==worksheets(base)|edits and all(variables(files,k)==v for k,v in decl.items())
        assert "IF Hmi.Apply AND (Nav <> 'PERIOD') THEN" in st['NG_HmiEdit']
        check_routes(model,st)
        stream(st['NG_Modbus'],20)
        suffix,sha={
            '1252':('9e9503f766e43fe0','1b8dabb01d3e5292d3151e431accdd7609486739584dec1639da89039da322d7'),
            '2152':('13c6b79c8f8b4430','2a3111367a8bd1ebdb6082b00fa8f337f34ccbd77807477dab90b3dcba858ffc')
        }[model]
        release=path.parent.with_name('native-0.8.16-dev.'+suffix)
        updated=pinned(release/'project.pcwex',sha)
        page,=[n for n in files if n.endswith('Gateway.hmi/Definition.hmipagedef') and 'RecycleBin' not in n]
        captions(files,updated,page)
        main=LOGIC+'Main.pou/Code.st'
        assert updated[main]==files[main].replace(version.encode(),release.name.encode())
        assert set(updated)==set(files) and all(updated[n]==files[n] for n in files if n not in (main,page,page+'.locres'))
        hmi=release/'PCWE/Services/Ehmi/ehmi'
        assert json.loads((hmi/'webserver.configuration.json').read_bytes())['WebServer']['AuthenticationProtocol']==(2 if model=='1252' else 0)
        for n in ('gateway.json','languages-static.dictionary.json'):
            text=json.dumps(json.loads((hmi/n).read_bytes()),ensure_ascii=False)
            assert all(label in text for label in ('现场配置版本','Local config version','最近平台配置版本','Saved Hub version'))
            assert 'Hub config version' not in text
        print(model,version,'standalone replay and stream OK')


if __name__=='__main__':
    test_releases()
