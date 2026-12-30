"""Pinned inputs for the local 2.2.16 releases and 1252 stream correction."""
import re
import json
from pathlib import Path
from io import BytesIO
from hashlib import sha256
from xml.etree import ElementTree as ET

from build_ng_core import LOGIC, MANIFEST, ROOT, read_archive, replace_once, write_archive
from ng_common import HOSTS, PINS, SUPPLIERS, pinned, variables, worksheets
from verify_ng_stream import dependency, require

STREAM = '1252-2.2.17'
CAPTIONS = {'1252-2.2.18':STREAM, '2152-2.2.18':'2152'}
ROUTES = {'2152':'P6', '1252':'P4', STREAM:'P4', '1252-2.2.18':'P4','2152-2.2.18':'P6'}
CORE = {
    '2152-2.2.18': ('d9684338-da79-4a35-ab57-dbc4fae8b63a', 'a6f856da3935c7f588eb4b595226fb9048707fd0c3fb36e6fe482b86efcf6fec', 'L2vLBGFoOhyksAN9xDoIaY+N3ks='),
    '1252-2.2.18': ('eea87bf9-5bae-4bb4-b775-bdda509d7121', 'a3aaa2605a339fd63a65284d6885c56da76e9e3b6f73354bad4a2324edf5bc46', '7DUBr88tmWJQipN0Go4Ncq4r8UE='),
    STREAM: ('f52c6f5c-711d-4c36-a06d-a4a7a3adad73', '55e3c795852694a0d667a57cf460c2b1806b2e651b5027fa6fe8e3727085a9f5', 'r4H9CRLDsaLtV0/mDhy+7/FydVI='),
    '2152': ('dd7e4caf-b980-4545-979f-88556b849da4', '02b970f46aac2dd72b0c22e3bf4a4ef69fe2cfb8850619a9bc10ffb58f710d2f', 'mImm8nDHNDdCByABrw51eqVSb6o='),
    '1252': ('d2e18450-70be-44ef-af90-5f2b4bc8b061', '5b3c20e015d0113fb674f381535b6c7e117954df965ded3b4a8e1e1f9453d69a', 'zziPRKa+ZIdbcxAsteg7j2IVnIw='),
}
PANEL = {
    '2152-2.2.18': ('79982623-57ba-4ef3-b90a-ff65292943ae', 'c98a8b858ac22cddab7262c141a69a9a73f67fa57aec7f2b801d5ecf6ce8beef', 'NNwgngn8OUbTmH//6MU47YschWw='),
    '1252-2.2.18': ('e12565e5-22a9-44e4-a90e-b685e27d9184', '565b9aded97a98881f4eace48d24ae32f4c421378e7d5657d7737138bd70ca6d', 'Wg/R3yasYLCPiE2IXzHZMMSPJm4='),
    STREAM: ('9f42664b-9bfa-4855-9782-6b878bd0b6bb', '42bbefbd16eb1e5edad604c8c6408db0abcda804d34c80f21982383d5911a55f', 'qaNwhL7BuSHvBTPjPIps608+T/M='),
    '1252': ('ca593692-e1c8-4049-a98e-65ceea3e31b7','2cdd55ea2606e0a48f2510c8b66e60ca1ce5c1772b3f1d67b2b0e6ab2c6eae4c','UqSKmjHVhuRoIsCDkqbPRun1+/4='),
    '2152': ('ffcd4acf-039e-4263-8086-5e9b36a13fb6','3f1d87d3009f4680d33e2f052d0b58d6cc2dab6a5f4e4b93c46b1d2774a79322','baruPqVi/mltNT0ZhdxQOAEAtiI='),
}


def folder(model):
    return ROOT/'projects/candidates'/('AXCF'+(model if '-' in model else model+'-2.2.16'))


def reviewed(model, filename):
    model = CAPTIONS.get(model,model)
    if model==STREAM and filename=='NG_Core_Supplier.pcwex':
        return folder(model)/'ReviewedCore.pcwex','aa8968c8e4663b407404a5970350f1b750e1d013877333375e0dfb44f39baa21'
    model = model[:4]
    path = folder(model).with_name(f'AXCF{model}-B4-D4-20261229')/filename
    lines = (ROOT/'docs/B4-D4-revision.sha256').read_text('utf-8').splitlines()
    digest, = [line.split()[0] for line in lines if line.endswith('  '+path.as_posix())]
    return path, digest


def fix_editor(code):
    return replace_once(code, 'IF Hmi.Apply THEN', "IF Hmi.Apply AND (Nav <> 'PERIOD') THEN")


def fix_text(code):
    short = 'Waiting for initial Hub configuration.'
    key = "Value='"+short+" Existing local acquisition is retained.'"
    require(code.count(key)==2, 'Expected both panel languages')
    return code.replace(key, "(Value='"+short+"') OR ("+key+")")


def fix_caption(files):
    """Only the overview shows ActiveVersion. Keep the separate saved Hub baseline."""
    key, = [k for k in files if k.endswith(('NG_GatewayPanel.hmisymbol/Definition',
                                            'Gateway.hmi/Definition.hmipagedef')) and 'RecycleBin' not in k]
    data = files[key]
    require(b'HMI.ActiveVersion' in data and b'HMI.HubBaselineVersion' in data,'Unknown version bindings')
    for path,attr in [(key,'Text'),(key+'.locres','LocalValue')]:
        data = files[path]
        if attr=='LocalValue' and [e.tag for e in ET.fromstring(data)]==['Languages']:
            continue
        for before,after in [('平台配置版本','现场配置版本'), ('Hub config version','Local config version')]:
            old = (attr+'="'+before+'"').encode()
            require(data.count(old)==1,'Unexpected version caption in '+path)
            data = data.replace(old,(attr+'="'+after+'"').encode())
        files[path] = data


def use_core_dependencies(files):
    # Engineer loads the same vendor library twice if the application declares it too.
    vendor, = re.findall(rb'<SolutionReference Include="IIoT_Library">.*?</SolutionReference>',
                         files[MANIFEST],re.S)
    require(b'<LibraryId>dc0b79c5-97ee-45dd-b946-a649ab7e1f7a</LibraryId>' in vendor,
            'Unexpected vendor identity')
    files[MANIFEST] = files[MANIFEST].replace(vendor,b'')


def panel_input(model, core):
    route = ROUTES[model]
    files = pinned(PINS[route][0].with_name('SessionSupplier.pcwex'), SUPPLIERS[route][1])
    for name, fix in [('NG_HmiEdit',fix_editor),('NG_UiText',fix_text)]:
        path, digest = reviewed(model, name+'.st')
        raw = path.read_bytes()
        require(sha256(raw).hexdigest()==digest, 'Worksheet drift: '+name)
        files[LOGIC+name+'.pou/Code.st'] = fix(raw.decode('utf-8-sig')).encode()
    if model in CAPTIONS:
        fix_caption(files)
        use_core_dependencies(files)
    bind(files,'NG_Core',core,CORE[model])
    return files


def bind(files, name, library, identity):
    data = files[MANIFEST]
    ref, = [r for r in ET.fromstring(data).findall('.//{*}SolutionReference') if r.get('Include')==name]
    for field,value in [('LibraryId',identity[0]),('Signature',identity[2])]:
        old = ref.findtext('{*}'+field).encode()
        require(data.count(old)==1, field)
        data = data.replace(old,value.encode())
    files[MANIFEST] = data
    dependency(files,name,library)


def checked(model, name, identity, supplier, interface, version):
    uid,digest,signature = identity
    lib = pinned(folder(model)/(name+'.pcwlx'),digest)
    require(ET.fromstring(lib['_properties/Core.xml']).findtext('{*}identifier')==uid and
            ET.fromstring(lib['PROJECT/Inventories/Inventory.xml']).findtext('{*}Signature')==signature and
            ET.fromstring(lib['@ReleaseMixedData@.xml']).findtext('.//LibraryVersion')==folder(model).name.split('-')[1], name+' identity')
    require(worksheets(lib)==worksheets(supplier) and all(
        variables(lib,n)==variables(supplier,n) for n in worksheets(supplier)), name+' source drift')
    require(f'InterfaceVersion : UINT := {version};' in variables(lib,interface), name+' interface')
    return lib


def starter(model):
    kit = pinned(ROOT/'docs/guide-229/AXCF2152-AgentStarter-2.2.9.zip',
                 '31d8f3228bdc3a96d19b0f83414e0a33d5f29c2ad36322fa2735547c870027a5')
    app = read_archive(BytesIO(kit['AgentStarter.pcwex']))
    if model[:4]=='2152':
        return app
    # Transfer just the empty application onto the model's own controller and resources.
    base = pinned(*PINS['P3'])
    def application(path):
        path = path.replace('\\','/').replace('%20',' ')
        return (('Logical Elements/' in path and not path.endswith('GeneratedDataTypes.dt'))
                or '/HMI_Server/Application' in path)
    old = 'CFG_CAC4A4374D7E516FAF79E0F23E9A5C19'
    cfg = 'CFG_553DD05A05CA4C659C376F311AD18CB5'
    root = ET.fromstring(base[MANIFEST])
    ET.register_namespace('',root.tag[1:].split('}')[0])
    other = ET.fromstring(app[MANIFEST].replace(old.encode(),cfg.encode()))
    for doc, keep in [(root,False),(other,True)]:
        for group in doc.findall('{*}ItemGroup'):
            for item in list(group):
                if (application(item.get('Include','')) or item.tag.endswith('}SolutionReference'))!=keep:
                    group.remove(item)
            if keep and len(group):
                root.append(group)
    files = {n:data for n,data in base.items() if not application(n)}
    files.update({n.replace(old,cfg):data.replace(old.encode(),cfg.encode())
                  for n,data in app.items() if application(n)})
    files[MANIFEST] = ET.tostring(root,encoding='utf-8',xml_declaration=True)
    return files


def verify_pair(model, host):
    core = checked(model,'NG_Core',CORE[model],pinned(*reviewed(model,'NG_Core_Supplier.pcwex')),'NG_Core',22)
    version, = re.findall(r'"agentVersion":"(native-[^"]+)"', worksheets(core)['NG_Core'])
    files = panel_input(model,core)
    panel = None
    if host:
        panel = checked(model,'NG_HMI',PANEL[model],files,'NG_HMI_Bridge',21)
        dependency(panel,'NG_Core',core)
    return version,core,panel,files


def reposition_return():
    from plcnext_mcp.ng_host_review_edit import apply
    parent = ROOT/'projects/releases/AXCF2152/native-0.8.11-dev.f5b0d4ce009a3abb'
    host = pinned(parent/'project.pcwex','9007953bc76904056e9821ef6c1445b3bc2d85592ca796969c16dc3983c11545')
    dest = folder('2152-2.2.18')
    raw = (dest/'OpenHome-edit.json').read_bytes()
    require(sha256(raw).hexdigest()=='8caf116e627533ea763f99988db3ef5794595b13d6ce7ca77dca06618ff01d27',
            'Unexpected navigation change')
    edit = json.loads(raw)
    require(sha256((dest/'OpenHome-layout-evidence.json').read_bytes()).hexdigest()==edit['evidence'],
            'Missing original layout evidence')
    apply(host,edit)
    return host


def stage(model, component):
    if component=='Core' and model in CAPTIONS:
        path,digest = reviewed(model,'NG_Core_Supplier.pcwex')
        raw = path.read_bytes()
        require(sha256(raw).hexdigest()==digest,'Unreviewed Core supplier')
        target = folder(model)/'NG_Core_Supplier.pcwex'
        target.parent.mkdir()
        with target.open('xb') as f:
            f.write(raw)
        return dict(path=str(target),sha256=digest)
    version,core,panel,files = verify_pair(model, component!='Panel')
    target = folder(model)/('PanelSupplier.pcwex' if model in CAPTIONS else 'SessionSupplier.pcwex')
    if component!='Panel':
        if component=='Empty':
            files = starter(model)
            target = folder(model)/'AgentStarter.pcwex'
        elif component=='Coexist' and model=='2152-2.2.18':
            files = reposition_return()
            target = folder(model)/'NativeGateway.pcwex'
        else:
            require(component=='Host' or (component=='Coexist' and model=='2152'),'Unknown host')
            route = 'P6-ext' if component=='Coexist' else ROUTES[model]
            name,digest = HOSTS[route]
            files = pinned(PINS[route][0].parent/name,digest)
            target = folder(model)/Path(name).name
            if model in CAPTIONS:
                use_core_dependencies(files)
        bind(files,'NG_Core',core,CORE[model])
        bind(files,'NG_HMI',panel,PANEL[model])
        main = LOGIC+'Main.pou/Code.st'
        if component=='Empty':
            require(files[main].count(b'AgentCore(FileTurnGranted:=TRUE')==1, 'Unexpected empty host')
            files[main] = files[main].replace(b'AgentCore(FileTurnGranted:=TRUE',
                b"AgentCore(LogSimEnable:=FALSE, LogRunFile:='', LogProductionFile:='', LogAlarmFile:='', FileTurnGranted:=TRUE")
        old, = re.findall(rb"AgentVersion:='(native-[^']+)'",files[main])
        require(files[main].count(old)==1,'Unexpected version marker')
        files[main] = files[main].replace(old,version.encode())
    write_archive(target,files)
    return dict(path=str(target),version=version,sha256=sha256(target.read_bytes()).hexdigest())
