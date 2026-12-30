"""Pre-issuance checks on local AXCF2152 supplier inputs. No PLC or signing."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from build_ng_core import CUSTOMER_CORE, CUSTOMER_CORE_SHA, LOGIC, MANIFEST, ROOT, read_archive, read_text

CORE = LOGIC + 'NG_Core.pou/'
METER = LOGIC + 'NG_Modbus.pou/'
BRIDGE = LOGIC + 'NG_HMI_Bridge.pou/'
OLD_TAG = b'native-0.8.10-dev.6b5708045a0abf9c'
TAG = rb'native-0\.8\.11-dev\.[0-9a-f]{16}'


def require(test, message):
    if not test:
        raise ValueError(message)


def check_candidate(candidate, harness):
    require(hashlib.sha256(CUSTOMER_CORE.read_bytes()).hexdigest() == CUSTOMER_CORE_SHA,
            'Customer baseline changed')
    original = read_archive(CUSTOMER_CORE)
    allowed = {CORE+'Worksheet_1.st', METER+'Variables.var', METER+'Worksheet_1.st'}
    from ng_common import A4, sources
    source = sources()
    for name in A4:
        key = LOGIC+name+'.pou/Worksheet_1.st'
        require(read_text(candidate[key]) == source[name][1], 'Shared source drift: '+name)
        allowed.add(key)
    require(candidate.keys() == original.keys() and
            {k for k in candidate if candidate[k] != original[k]} == allowed,
            'Unexpected supplier changes')
    body = candidate[CORE+'Worksheet_1.st']
    version, = re.findall(TAG, body)
    require(body.replace(version, OLD_TAG) == original[CORE+'Worksheet_1.st'],
            'Core logic outside heartbeat changed')
    require(b"ScId:=CONCAT(LatchedBootstrap.ClientId,'-log')" in body and
            b"ScTopic:=CONCAT('ng/',LatchedBootstrap.GatewayId,'/log')" in body,
            'Log identities must follow the configured host')
    for group in (candidate, harness):
        for name, data in group.items():
            require(not re.search(rb'NG-HUB-|192\.168\.|PLC-ENG-|11502', data.replace(b'\0', b'')),
                    'Site-specific member: '+name)
    require(b'Gateway(Enable:=FALSE' in harness[LOGIC+'Main.pou/Code.st'] and
            version in harness[LOGIC+'Main.pou/Code.st'], 'Carrier not disabled or wrong marker')
    for name, data in candidate.items():
        if name.endswith('/Worksheet_1.st'):
            key = name.replace('/Worksheet_1.st', '/Code.st')
            if key in harness:
                require(read_text(data) == read_text(harness[key]), 'Carrier differs: '+name)
            else:
                require(key in {LOGIC+'NG_Clip.pou/Code.st', LOGIC+'NG_Range.pou/Code.st'},
                        'Missing worksheet: '+name)
    def interface(data):
        return read_text(data).split('\nVAR\n')[0]
    require(interface(candidate[METER+'Variables.var']) == interface(original[METER+'Variables.var']),
            'NG_Modbus interface drift')
    variables = re.sub(r" \{Id\('[0-9a-f-]+'\)\}", '', read_text(candidate[METER+'Variables.var']))
    require(variables == read_text(harness[METER+'Variables.var']), 'Private variables differ')
    st = (ROOT/'src/NG_Modbus.st').read_text(encoding='utf-8').strip()
    require(st == 'FUNCTION_BLOCK NG_Modbus\n'+variables+read_text(candidate[METER+'Worksheet_1.st'])+
            'END_FUNCTION_BLOCK', 'Candidate and current source differ')
    return version.decode()


def dependency(project, name, library):
    ref, = [n for n in ET.fromstring(project[MANIFEST]).findall('.//{*}SolutionReference')
            if n.get('Include') == name]
    uid = ET.fromstring(library['_properties/Core.xml']).findtext('{*}identifier')
    signature = ET.fromstring(library['PROJECT/Inventories/Inventory.xml']).findtext('{*}Signature')
    require(uid and signature and ref.findtext('{*}LibraryId') == uid and
            ref.findtext('{*}Signature') == signature and ref.findtext('{*}HintPath') == name+'.pcwlx',
            'Mismatched reference: '+name)


def check_host(folder, candidate, coexist=False):
    host = read_archive(folder/('project.pcwex' if coexist else 'CustomerHost.pcwex'))
    core = read_archive(folder/'NG_Core.pcwlx')
    panel = read_archive(folder/'NG_HMI.pcwlx')
    dependency(host, 'NG_Core', core)
    dependency(host, 'NG_HMI', panel)
    dependency(panel, 'NG_Core', core)
    reference = CUSTOMER_CORE.parent
    generic = read_archive(reference/'NG_Core.pcwlx')
    require(core[CORE+'Variables.var'] == candidate[CORE+'Variables.var'] and
            core[LOGIC+'NoName.dt'] == generic[LOGIC+'NoName.dt'], 'Core contract differs')
    require(panel[BRIDGE+'Variables.var'] == read_archive(reference/'NG_HMI.pcwlx')[BRIDGE+'Variables.var'],
            'Panel bridge changed')
    main = read_text(host[LOGIC+'Main.pou/Code.st'])
    tag, = re.findall(rb'"agentVersion":"(native-[^"]+)"', core[CORE+'Worksheet_1.st'])
    require("AgentVersion:='"+tag.decode()+"';" in main, 'Baseline host and core version differ')
    require(main.count('AgentCore(') == 1 and 'AgentCore.AgentVersion<>AgentVersion' in main and
            'FileTurnGranted:=NOT Logger.Busy' in main and 'FileTurnGranted := NOT AgentCore.FileTurnBusy' in main,
            'Expected a single core call, version guard and file interlock')
    writer = read_text(host[LOGIC+'CustomerLogWriter.pou/Variables.var'])
    require('LogPeriodUs : ULINT := ULINT#10000000' in writer, 'Not a ten-second writer')
    if coexist:
        require('NOT Sim1.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy' in main, 'Missing writer interlock')
    else:
        require("LogSimEnable:=FALSE, LogRunFile:='', LogProductionFile:='', LogAlarmFile:=''" in main,
                'Unsafe simulation defaults')
    return {name: ET.fromstring(lib['@ReleaseMixedData@.xml']).findtext('.//LibraryVersion')
            for name, lib in [('core', core), ('panel', panel)]}


def check_reissued(folder, host):
    import ng_2216
    for key in ng_2216.ROUTES:
        if folder.resolve()==ng_2216.folder(key):
            return ng_2216.verify_pair(key,host)[0]
    candidate = read_archive(folder/'NG_Core_Supplier.pcwex')
    version = check_candidate(candidate, read_archive(folder/'compile-carrier.pcwex'))
    core = read_archive(folder/'NG_Core.pcwlx')
    for name, data in candidate.items():
        if name.endswith(('/Worksheet_1.st', '/Variables.var')):
            require(name in core and read_text(data) == read_text(core[name]), 'Reissued Core differs: '+name)
    require(core[LOGIC+'NoName.dt'] == read_archive(CUSTOMER_CORE.parent/'NG_Core.pcwlx')[LOGIC+'NoName.dt'],
            'Reissued Core types differ')
    def release(lib):
        value = ET.fromstring(lib['@ReleaseMixedData@.xml']).findtext('.//LibraryVersion')
        require(value and value not in {'2.2.10', '2.2.12', '2.2.14', '2.2.15'}, 'New pair version required')
        return value
    number = release(core)
    if host:
        panel = read_archive(folder/'NG_HMI.pcwlx')
        dependency(panel, 'NG_Core', core)
        require(release(panel) == number, 'Panel and Core versions differ')
    return version


def verify(folder, coexist=None):
    candidate = read_archive(folder/'NG_Core_Supplier.pcwex')
    version = check_candidate(candidate, read_archive(folder/'compile-carrier.pcwex'))
    result = dict(version=version, generic=check_host(CUSTOMER_CORE.parent, candidate),
                  new_pair_verified=False, controller_verified=False)
    if coexist:
        result['coexist'] = check_host(coexist, candidate, True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--coexist', type=Path, help='Local frozen host directory, read only')
    args = parser.parse_args()
    print(json.dumps(verify(args.folder, args.coexist), indent=2))
