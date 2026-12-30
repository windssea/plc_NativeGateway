"""Pinned local delivery and compatibility checks. No sockets, controller or database."""
from hashlib import sha256
from io import BytesIO
from xml.etree import ElementTree as ET
import json

from ng_common import PINS, HOSTS, LOGIC, ROOT, baseline, pinned, read_archive, variables, worksheets
from test_ng_common import exercise
from test_ng_modbus_stream import Rig, matrix, response
from test_ng_x1 import admission, clock_session, disable_sampling, reclaim
from test_ng_replay import replay
from verify_ng_stream import dependency, verify


RELEASE = ROOT/'projects/releases/AXCF2152/native-0.8.13-dev.4209b73c9dfd789f'
SUPPLY = ROOT/'projects/candidates/AXCF2152-C1-20261229'


def stream(st, step):
    late, new = response(1, 1.0), response(3)
    first = [(3000+step, 'GOOD', 230.5)]
    recovered = first + [(9400+step, 'GOOD', 230.5)]
    for split in range(1, len(late)):
        chunks = {2000:late[:split], 3000:late[split:]+response(2)}
        assert Rig(st,step).run(7800,chunks).results == first
    for chunks in ({8500:late,9400:new}, {9400:late+new}, {9400:new+late}):
        assert Rig(st,step).run(15000,{3000:response(2), **chunks}).results == recovered
    slow, fast = Rig(st,step), Rig(st,step)
    for tick in range(0,7801,step):
        slow.run(tick,{})
        fast.run(tick,{500:response(1)})
    assert fast.results == [(500+step, 'GOOD', 230.5)]
    assert slow.results == [(6460 if step==20 else 6700,'BAD_TIMEOUT',0.0)]


def check_home(files, start, panel):
    doc = ET.fromstring(files['PROJECT/PROJECT.proj'])
    pages = [e.get('Include').split('\\')[-1] for e in doc.iter() if e.findtext('{*}StartPage')=='True']
    assert pages == [start+'.hmi']
    if panel:
        page, = [v for n,v in files.items() if n.endswith('/'+panel+'.hmi/Definition.hmipagedef') and 'RecycleBin' not in n]
        assert b'NG_GatewayPanel' in page
        assert panel==start or b'OpenHome' in page


def check_hosts():
    starter = pinned(ROOT/'docs/guide-229/AXCF2152-AgentStarter-2.2.9.zip',
                     '31d8f3228bdc3a96d19b0f83414e0a33d5f29c2ad36322fa2735547c870027a5')
    empty = read_archive(BytesIO(starter['AgentStarter.pcwex']))
    check_home(empty,'Home','Home')
    for name in ('NG_Core','NG_HMI'):
        dependency(empty,name,read_archive(BytesIO(starter[name+'.pcwlx'])))
    main = worksheets(empty)['Main']
    assert main.count('AgentCore(')==1 and 'FileTurnGranted:=TRUE' in main and 'AgentExclusiveSession' in main
    for route, home, panel in [('P6','Home','Gateway'),('P6-ext','Gateway','Agent')]:
        name, digest = HOSTS[route]
        host = pinned(PINS[route][0].parent/name,digest)
        check_home(host,home,panel)
        main = worksheets(host)['Main']
        assert main.count('AgentCore(')==1 and 'FileTurnGranted:=NOT Logger.Busy' in main
        assert 'FileTurnGranted := NOT AgentCore.FileTurnBusy' in main
        assert 'LogPeriodUs : ULINT := ULINT#10000000' in variables(host,'CustomerLogWriter')
        if route=='P6-ext':
            assert 'NOT Sim1.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy' in main
            assert 'LocalTestEnabled : BOOL := TRUE' in variables(host,'Main')


def check():
    project = pinned(RELEASE/'project.pcwex','424468895003237d4841cadf13dc39ad1a0cc57d1a8992be2fb4f637b1cdd0f9')
    check_home(project,'Gateway',None)
    package = json.loads((RELEASE/'package.json').read_bytes())
    assert package['package']['inventory_sha256']=='1597f7423848f9195b17374888e6253d8de6bc7813ae615842729704a153e180'
    root = RELEASE/'PCWE'
    assert len(package['files'])==48
    assert {f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file()} == {f['path'] for f in package['files']}
    for f in package['files']:
        assert sha256((root/f['path']).read_bytes()).hexdigest()==f['sha256']
    result = verify(SUPPLY)
    assert not result['new_pair_verified'] and not result['controller_verified']
    supplier = pinned(SUPPLY/'NG_Core_Supplier.pcwex','6da9147c60597739eafe08413a2f4e9d702f1a124967840ce248284728c4c09d')
    carrier = pinned(SUPPLY/'compile-carrier.pcwex','81daed21cc0ba512b3a50897d0b1579e50941d272a8b6a9253b784ea9d3c1a02')
    ext, _ = baseline('P6-ext')
    expected = worksheets(ext)
    old, _ = baseline('P6')
    legacy = worksheets(old)['NG_Modbus']
    for step in (20,100):
        late, new = response(1,1.0), response(3)
        assert Rig(legacy,step).run(7800,{2000:late[:6],3000:late[6:]+response(2)}).results[-1][1]=='BAD_TIMEOUT'
        for chunks in ({8500:late,9400:new}, {9400:late+new}, {9400:new+late}):
            assert Rig(legacy,step).run(15000,{3000:response(2),**chunks}).results[-1][1]=='BAD_TIMEOUT'
    assert {n for n,s in worksheets(supplier).items() if s!=expected[n]} == {'NG_Core','NG_SourceStateCore','NG_SourceResultCore'}
    for route, files in [('standalone',project),('supplier',supplier),('carrier',carrier)]:
        st = worksheets(files)
        assert st['NG_Modbus']==expected['NG_Modbus'] and variables(files,'NG_Modbus')==variables(ext,'NG_Modbus')
        assert len(matrix(st['NG_Modbus']))==52
        for step in (20,100):
            stream(st['NG_Modbus'],step)
        if route!='carrier':
            exercise(st)
            admission(st)
            clock_session(st)
            disable_sampling(st)
            reclaim(st)
            replay(route,st)
        print(route,'PASS 20/100 ms, 12 split positions, prior/late/coalesced replies, silence, fast peer')
    check_hosts()
    print('48 PCWE files, original starter and logging host checks passed. No new signed pair.')


if __name__=='__main__':
    check()
