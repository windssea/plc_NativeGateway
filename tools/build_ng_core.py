"""Prepare isolated NG_Core source and offline compile carriers from frozen worksheets."""
import argparse
import hashlib
from pathlib import Path
import re
from uuid import NAMESPACE_URL, uuid5
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'projects/libraries/NG_Core/source'
LOGIC = 'PROJECT/Logical%20Elements/'
MANIFEST = 'PROJECT/PROJECT.proj'
BASELINE = {
    'AXCF2152': '1f8bf97af809fa4b03fa65a08796512df475eba2f17e16e962d120ac5ab516fb',
    'AXCF1252': '2a8e39fd179f494cf60f2da6099716aab2a55623d8ff3f26cc17c1093a96c2bf',
}
CUSTOMER_CORE = ROOT / 'projects/customer/AXCF2152-2.2.12/NG_Core_Supplier.pcwex'
CUSTOMER_CORE_SHA = 'df73d2171e60d2187e9b809c2efbefb656d7aea983a428c2737cbda19fb64dd3'
LEGACY_POUS = {'Main', 'NG_HmiEdit', 'NG_UiJoin', 'NG_UiText', 'NG_Utf8Label', 'NG_Unix'}


def read_archive(path):
    with zipfile.ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def write_archive(path, files):
    with path.open('xb') as output, zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            entry = zipfile.ZipInfo(name, (2026, 12, 16, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, data)


def read_text(data):
    return data.decode('utf-8-sig').replace('\r\n', '\n')


def fragment(name):
    return (SOURCE / name).read_text(encoding='utf-8').rstrip() + '\n'


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Unexpected worksheet pattern: {old!r}')
    return text.replace(old, new, 1)


def cut(text, start, end):
    first = text.index(start)
    return text[:first] + text[text.index(end, first):]


def core(files):
    prefix = LOGIC + 'Main.pou/'
    variables = read_text(files[prefix + 'Variables.var'])
    variables = cut(variables, 'VAR_EXTERNAL', '\nVAR\n').lstrip()
    variables = re.sub(r'^    (Editor|TimeMode|TimeBasis|TimeDriftPpm|TimeDriftEvidence|Dropped|TelemetryAllowed) :[^\n]*\n',
                       '', variables, flags=re.M)
    variables = fragment('interface.var') + replace_once(variables, 'VAR\n', '''VAR
    StartLatched : BOOL;
    LatchedBootstrap : NG_Bootstrap;
    LatchedStem : STRING[160];
    TimeMode : BOOL;
    TimeDriftPpm : LREAL;
    TimeDriftEvidence : NG_Text;
    PendingCommandId : ULINT;
''')
    code = read_text(files[prefix + 'Code.st'])
    code = cut(code, "IF AgentVersionTag = '' THEN", 'Clock(IN')
    code = fragment('start.st') + code
    code = replace_once(code, 'NG_Unix(RTC,Bootstrap.UtcOffsetMinutes)', 'SystemUtcMs')
    code = replace_once(code, 'Store(Save := Save, Candidate := Pending);', '''
Store(Save:=Save, Candidate:=Pending, FileStem:=LatchedStem);
FileBusy:=Store.Busy;
StorageFault:=Store.Error;
IF PendingCommandId<>0 THEN
    IF Store.Done THEN
        CommandAckId:=PendingCommandId; PendingCommandId:=0; CommandResult:='APPLIED';
    ELSIF Store.Error THEN
        CommandAckId:=PendingCommandId; PendingCommandId:=0; CommandResult:='STORAGE_ERROR';
    END_IF;
END_IF;''')
    code = cut(code, "        Bootstrap.GatewayId:='", '        Active.batchIntervalMs')
    code = replace_once(code, "    IF Bootstrap.GatewayId='' THEN",
                        "    IF Bootstrap.GatewayId='' THEN\n        Bootstrap:=LatchedBootstrap;")
    code = replace_once(code, "    IF Bootstrap.ClientId='' THEN Bootstrap.ClientId:=Bootstrap.GatewayId; END_IF;", '''
    IF Bootstrap.GatewayId<>LatchedBootstrap.GatewayId THEN
        StartupFault:=TRUE; StateText:='STORAGE_IDENTITY_MISMATCH'; RETURN;
    END_IF;
    Bootstrap.ClientId:=Bootstrap.GatewayId;''')
    code = cut(code, '    HMI.GatewayId:=', '    HMI.Status:=')
    code = cut(code, 'IF Store.Busy THEN HMI.Persistence', 'IF Store.Done THEN')
    code = replace_once(code, '            IdentityChanged:=FALSE;',
                        '            LatchedBootstrap:=Bootstrap; IdentityChanged:=FALSE;')
    code = replace_once(code, 'Reconnect:=TRUE; HMI.View:=0;', 'Reconnect:=TRUE;')
    code = cut(code, 'HMI.Load :=', '(* P01 resource fence')
    code = replace_once(code, '(* P01 resource fence', fragment('maintenance.st') + '(* P01 resource fence')
    code = replace_once(code, '        IF SaveReason=1 THEN Result:', '''        IF PendingCommandId<>0 THEN
            CommandAckId:=PendingCommandId; PendingCommandId:=0; CommandResult:='RESOURCE_LIMIT';
        END_IF;
        IF SaveReason=1 THEN Result:''')
    code = replace_once(code, "    HMI.Status:='TIME ASSERTIONS FAILED:",
                        "    StartupFault:=TRUE; HMI.Status:='TIME ASSERTIONS FAILED:")
    code = code[:code.index('HMI.ActiveMessageId:=')]
    code = re.sub(r"^    IF Durable.Managed THEN HMI.ManagementMode:=[^\n]*\n", '', code, flags=re.M)
    code = re.sub(r'^HMI\.(ResourceStatus|ConfirmedBatches|DeadBatches):=[^\n]*\n', '', code, flags=re.M)
    for old, new in (
        ('Configuration rejected; inspect HMI diagnostics.', 'Configuration rejected; inspect gateway diagnostics.'),
        ('HMI.Status', 'StateText'), ('HMI.ConfigResult', 'ConfigResult'),
        ('HMI.InvalidAcks', 'InvalidAcks'), ('HMI.ReceivedConfigs', 'ReceivedConfigs'),
        ('HMI.PublishedBatches', 'PublishedBatches'),
        ('(RxStage = 0) AND Mqtt.RxReady', 'Enable AND (RxStage = 0) AND Mqtt.RxReady'),
        ('CaptureSourceEnabled:=Active.enabled', 'CaptureSourceEnabled:=Enable AND Active.enabled'),
        ('CaptureBuffer.SourceSweepEnabled<>Active.enabled', 'CaptureBuffer.SourceSweepEnabled<>(Enable AND Active.enabled)'),
        ('CaptureBuffer.SourceSweepEnabled:=Active.enabled', 'CaptureBuffer.SourceSweepEnabled:=Enable AND Active.enabled'),
        ('AND Active.enabled AND CaptureReady, Reset', 'AND Enable AND Active.enabled AND CaptureReady, Reset'),
        ('DataGate:=Mqtt.Connected', 'DataGate:=Enable AND Mqtt.Connected'),
        ('EnqueueGate:=TelemetryAllowed', 'EnqueueGate:=Enable AND TelemetryAllowed'),
        ('IF NOT TxActive AND Mqtt.Connected', 'IF Enable AND NOT TxActive AND Mqtt.Connected'),
        ('Enable := Initialized AND StartupReady', 'Enable := Enable AND Initialized AND StartupReady'),
    ):
        code = code.replace(old, new)
    if 'HMI.' in code or re.search(r'\bEditor\b|\bGW_', variables + code):
        raise ValueError('Unexpected HMI dependency')
    return variables, code + fragment('outputs.st')


def library_sources(files, registered_logs=False, profile=None):
    result = {
        name: data for name, data in files.items()
        if name.startswith(LOGIC)
        and (name.endswith(('/Code.st', '/Variables.var', '/Metadata.meta')) or name.endswith('.dt'))
        and name[len(LOGIC):].split('.pou/')[0] not in LEGACY_POUS
        and re.match(r'NG_', name[len(LOGIC):])
    }
    types = LOGIC + 'NG_Types.dt'
    spec = read_text(result[types])
    spec = re.sub(r'^    NG_Hmi : STRUCT\n.*?^    END_STRUCT;\n', '', spec, count=1, flags=re.M | re.S)
    spec = re.sub(r'^    NG_UiLabel : [^\n]+\n', '', spec, count=1, flags=re.M)
    result[types] = spec.encode()
    capture = LOGIC + 'NG_CaptureTypes.dt'
    result[capture] = replace_once(read_text(result[capture]), '        StoredBatchesTotal : ULINT;',
        '        StoredBatchesTotal : ULINT;\n        DroppedUnsentBatches : UDINT;').encode()
    end_batch = LOGIC + 'NG_EndBatch.pou/Code.st'
    terminal = read_text(result[end_batch])
    terminal = replace_once(terminal, 'IF Buffer.BatchOwners[Slot].State<2 THEN RETURN; END_IF;', '''IF Buffer.BatchOwners[Slot].State<2 THEN RETURN; END_IF;
IF Outcome=2 THEN
    IF (Buffer.BatchOwners[Slot].State<>2) OR Packets[Slot].WasSent OR
       (Buffer.BatchOwners[Slot].Count=0) OR (Buffer.BatchOwners[Slot].Count>64) THEN RETURN; END_IF;
END_IF;''')
    terminal = replace_once(terminal, '    IF r=0 THEN', '    IF (r=0) OR (r>Buffer.HighSlot) THEN')
    terminal = replace_once(terminal, '    IF Outcome<>3 THEN Buffer.BatchRefs[offset+j]:=0; END_IF;', '''    IF (Outcome=2) AND (Buffer.RecordStates[r]<>0) THEN
        Buffer.CaptureStopped:=TRUE; Buffer.AccountingComplete:=FALSE; RETURN;
    END_IF;
    IF Outcome<>3 THEN Buffer.BatchRefs[offset+j]:=0; END_IF;''')
    result[end_batch] = (terminal.rstrip() + '''
// Charge only after all records and the packet owner have been released.
IF (Outcome=2) AND (Buffer.DroppedUnsentBatches<UDINT#4294967295) THEN
    Buffer.DroppedUnsentBatches:=Buffer.DroppedUnsentBatches+UDINT#1;
END_IF;
''').encode()
    store = LOGIC + 'NG_Store.pou/'
    variables = read_text(result[store + 'Variables.var'])
    result[store + 'Variables.var'] = replace_once(variables, '    Save : BOOL;', '    Save : BOOL;\n    FileStem : STRING[160];').encode()
    code = read_text(result[store + 'Code.st'])
    code, count = re.subn(r"'\/opt\/plcnext\/[\w/]+(-[\w-]+\.bin)'", r"CONCAT(FileStem,'\1')", code)
    if count != 10:
        raise ValueError('Unexpected storage file layout')
    result[store + 'Code.st'] = code.encode()
    # Preserve the historical unknown. Only a fault in this boot can drop the new latch.
    result[capture] = replace_once(read_text(result[capture]),
        '        AccountingComplete : BOOL := TRUE;',
        '        AccountingComplete : BOOL := TRUE;\n        BootAccountingComplete : BOOL := TRUE;').encode()
    fault = b'Buffer.AccountingComplete:=FALSE;'
    historical = b'Buffer.RestartLossUnknown:=TRUE; ' + fault
    counts = {}
    for path, data in result.items():
        if not path.endswith('/Code.st') or fault not in data:
            continue
        name = path.split('/')[-2]
        if name == 'NG_Diagnostics.pou':
            if data.count(historical) != 1 or data.count(fault) != 1:
                raise ValueError('Review restart diagnostics before building')
            continue
        counts[name] = data.count(fault)
        result[path] = data.replace(fault, fault + b' Buffer.BootAccountingComplete:=FALSE;')
    if counts != {'NG_CheckCounters.pou':1, 'NG_BatchBuilder.pou':1, 'NG_Delivery.pou':4,
                  'NG_CaptureCore.pou':1, 'NG_ReportPolicy.pou':1, 'NG_EndBatch.pou':3,
                  'NG_PruneTerminal.pou':2} or historical not in result[LOGIC+'NG_Diagnostics.pou/Code.st']:
        raise ValueError('Review changed accounting failure paths')
    variables, code = core(files)
    code = replace_once(code, 'DeadCount:=0; FOR q:=1 TO 16 DO',
        'Dropped:=CaptureBuffer.DroppedUnsentBatches;\nDeadCount:=0; FOR q:=1 TO 16 DO')
    variables = replace_once(variables, '    StorageStem : STRING[160];',
        '    StorageStem : STRING[160];\n    RequireExistingStore : BOOL;\n    MinimumStoredVersion : ULINT;')
    variables = replace_once(variables, '    StartLatched : BOOL;',
        '    StartLatched : BOOL;\n    ExistingOnly : BOOL;\n    MinimumVersion : ULINT;')
    code = replace_once(code, """        OR (LEN(StorageStem)<=20) OR (LEFT(StorageStem,20)<>'/opt/plcnext/custom/')
        OR NOT NG_ValidId(RIGHT(StorageStem,MAX(0,LEN(StorageStem)-20)))""",
        """        OR (RequireExistingStore AND ((StorageStem<>'/opt/plcnext/NativeGateway')
            OR (MinimumStoredVersion=0)))
        OR (NOT RequireExistingStore AND ((LEN(StorageStem)<=20) OR (LEFT(StorageStem,20)<>'/opt/plcnext/custom/')
            OR NOT NG_ValidId(RIGHT(StorageStem,MAX(0,LEN(StorageStem)-20)))))""")
    code = replace_once(code, '    LatchedStem:=StorageStem;',
        '    LatchedStem:=StorageStem; ExistingOnly:=RequireExistingStore; MinimumVersion:=MinimumStoredVersion;')
    code = replace_once(code, 'IF Store.Ready AND NOT Initialized THEN', """IF Store.Ready AND NOT Initialized THEN
    IF ExistingOnly AND (Store.Error OR (Store.Active.Generation=0)
        OR (Store.Active.Config.Version<MinimumVersion)
        OR (Store.Active.Bootstrap.GatewayId<>LatchedBootstrap.GatewayId)
        OR (Store.Active.Bootstrap.BrokerUri<>LatchedBootstrap.BrokerUri)) THEN
        StartupFault:=TRUE; StateText:='EXISTING_CONFIG_NOT_VERIFIED'; RETURN;
    END_IF;""")
    code = code.replace('AND NOT AllowIdentityChange THEN','AND (ExistingOnly OR NOT AllowIdentityChange) THEN')
    code = code.replace('IF NOT AllowReset THEN','IF ExistingOnly OR NOT AllowReset THEN')
    variables = replace_once(variables, '    Enable : BOOL;',
        '    Enable : BOOL;\n    FileTurnGranted : BOOL := TRUE;')
    variables = replace_once(variables, '    StartLatched : BOOL;',
        '    StartLatched : BOOL;\n    StoreFinishing : BOOL;')
    store_vars = read_text(result[store+'Variables.var'])
    result[store+'Variables.var'] = replace_once(store_vars, '    Save : BOOL;',
        '    Save : BOOL;\n    FileTurnGranted : BOOL := TRUE;').encode()
    store_code = read_text(result[store+'Code.st'])
    store_code = replace_once(store_code, '0: Ready := FALSE; Busy := TRUE; Slot := 1; Stage := 10;',
        '''0: Ready := FALSE; Busy := TRUE;
    IF FileTurnGranted THEN Slot := 1; Stage := 10; END_IF;
49: IF FileTurnGranted THEN Stage := 50; END_IF;''')
    store_code = replace_once(store_code, '        Stage := 50;',
        '        IF FileTurnGranted THEN Stage := 50; ELSE Stage := 49; END_IF;')
    result[store+'Variables.var'] = replace_once(read_text(result[store+'Variables.var']),
        '    Busy : BOOL;', '    Busy : BOOL;\n    FileTurnBusy : BOOL;').encode()
    # Only file primitives own the file turn. One reservation scan precedes each open.
    # Keep the closing scan exclusive and offer a free turn before the verification read.
    start, end = store_code.index('\n45:'), store_code.index('\n50:')
    advance = store_code[start:end]
    if advance.count('Stage := 10;') != 5:
        raise ValueError('Audit changed slot selection')
    store_code = store_code[:start] + advance.replace('Stage := 10;', 'Stage := 9;') + store_code[end:]
    store_code = replace_once(store_code, 'Record.Digest := Hash.Digest; Stage := 60;',
                              'Record.Digest := Hash.Digest; Stage := 59;')
    store_code = replace_once(store_code, '85: Stage := 90;', '''85: Stage := 86;
86: IF FileTurnGranted THEN Stage := 90; END_IF;
9: IF FileTurnGranted THEN Stage := 10; END_IF;
59: IF FileTurnGranted THEN Stage := 60; END_IF;''')
    store_code = replace_once(store_code, 'CASE Stage OF', '''FileTurnBusy := (Stage = 10) OR (Stage = 20) OR (Stage = 30)
    OR (Stage = 60) OR (Stage = 70) OR (Stage = 80)
    OR (Stage = 90) OR (Stage = 100) OR (Stage = 110) OR (Stage = 900);
CASE Stage OF''')
    store_code = replace_once(store_code, 'Prev := Save;', '''FileTurnBusy := FileTurnBusy OR (Stage = 10) OR (Stage = 60) OR (Stage = 90);
Prev := Save;''')
    result[store+'Code.st'] = store_code.encode()
    code = replace_once(code, 'Store(Save:=Save, Candidate:=Pending, FileStem:=LatchedStem);',
        '''Store(Save:=Save, Candidate:=Pending, FileStem:=LatchedStem, FileTurnGranted:=FileTurnGranted);
FileTurnBusy:=Store.FileTurnBusy;
StoreFinishing:=Store.Done OR (Store.Error AND (SaveReason<>0));''')
    code = replace_once(code, 'Save:=TRUE; SaveReason:=5; StartupStage:=3;',
        'Save:=TRUE; SaveReason:=5; StartupStage:=3; FileBusy:=TRUE;')
    code = replace_once(code, 'Mqtt.RxReady AND NOT Store.Busy',
        'Mqtt.RxReady AND NOT StoreFinishing AND NOT Store.Busy')
    code = replace_once(code, 'ELSIF NOT StartupReady OR Store.Busy',
        'ELSIF NOT StartupReady OR StoreFinishing OR Store.Busy')
    # Retain the last completed view across a normal scan. Every actual exit invalidates it.
    initial=code[:code.index('IF NOT StartLatched')]
    drop='SnapshotDrainValid:=FALSE; SnapshotValid:=FALSE; SnapshotStoredValid:=FALSE;\n'+''.join(line+'\n' for line in initial.splitlines() if not line.startswith('AgentVersion:='))
    code=code[len(initial):]
    if code.count('RETURN;') != 8:
        raise ValueError('Audit new snapshot exits before generating the supplier')
    code=''.join(line+'\n' for line in initial.splitlines() if line.startswith('AgentVersion:='))+code.replace('RETURN;',drop+'RETURN;')
    code=replace_once(code,"ELSE\n    TelemetryAllowed:=FALSE;\nEND_IF;\nRunning:=Enable AND Ready;","ELSE\n"+drop+"END_IF;\nRunning:=Enable AND Ready;")
    code=replace_once(code,'SyncAgeMs:=NativeClock.SyncAgeMs; END_IF;', 'SyncAgeMs:=NativeClock.SyncAgeMs; ELSE SyncAgeMs:=ULINT#0; END_IF;')
    code=replace_once(code,'VerifiedUtcMs:=NativeClock.UtcMs; END_IF;', 'VerifiedUtcMs:=NativeClock.UtcMs; ELSE VerifiedUtcMs:=ULINT#0; END_IF;')
    for name,value in [('SnapshotBootId','BootId'),('SnapshotStoredMessageId','Store.Active.Config.MessageId')]:
        code=replace_once(code,name+':='+value+';',f'IF {name}<>{value} THEN {name}:={value}; END_IF;')
    if registered_logs:
        if profile not in BASELINE:
            raise ValueError('Explicit profile required')
        anchor = 'Store(Save:=Save, Candidate:=Pending, FileStem:=LatchedStem, FileTurnGranted:=FileTurnGranted);'
        code = replace_once(code, anchor, anchor.replace(':=FileTurnGranted)', ':=FileTurnGranted AND NOT ScBusy)'))
        for part in (['Registered', 'Minute'] if registered_logs == 'minute01' else ['Registered']):
            declarations = fragment('logs/' + part + '.var')
            for section in ('VAR_INPUT', 'VAR_OUTPUT', 'VAR'):
                marker = section + '\n'
                fields = ('\n' + declarations).split('\n' + marker, 1)[1].split('END_VAR', 1)[0]
                variables = replace_once('\n' + variables, '\n' + marker, '\n' + marker + fields)[1:]
            logic = fragment('logs/' + part + '.st')
            if profile == 'AXCF1252':
                logic = logic.replace('NG-HUB-2152-01', 'NG-HUB-1252-01')
                logic = logic.replace('LogActive:=Enable', 'LogActive:=FALSE AND Enable')
            if part == 'Registered':
                code = replace_once(code, 'FileTurnBusy:=Store.FileTurnBusy;', logic)
            else:
                code = replace_once(code, 'LogFileBusy:=ScBusy;', logic + 'LogFileBusy:=ScBusy;')
    # Keep the original product's wire field, with an identity unique to these inputs.
    digest = hashlib.sha256()
    inputs = dict(result, **{'core.var': variables.encode(), 'core.st': code.encode()})
    for name, data in sorted(inputs.items()):
        digest.update(name.encode() + b'\x00' + hashlib.sha256(data).digest())
    version = 'native-0.8.9-dev.' + digest.hexdigest()[:16]
    prefix = LOGIC + 'NG_Core.pou/'
    result[prefix + 'Variables.var'] = variables.encode()
    result[prefix + 'Code.st'] = (f"AgentVersionTag:='\"agentVersion\":\"{version}\"';\n" + code).encode()
    result[prefix + 'Metadata.meta'] = metadata('NG_Core', 'FunctionBlock')
    return result, version


def identity(name):
    return str(uuid5(NAMESPACE_URL, 'urn:ng-core:' + name))


def metadata(name, kind):
    return f'''<?xml version="1.0" encoding="utf-8"?>
<Metadata><FolderType>PouFolder</FolderType><ContentType>{kind}</ContentType><Kind>{kind}</Kind>
<Usings></Usings><Id>{identity(name)}</Id><ItemGroup>
<VariableWorksheet><Id>{identity(name + '/var')}</Id></VariableWorksheet>
<CodeWorksheet Include="Code.st"><Id>{identity(name + '/st')}</Id><Extension>.st</Extension>
<Type>.st</Type><ParentIndex>0</ParentIndex></CodeWorksheet></ItemGroup></Metadata>'''.encode()


def manifest(files):
    root = ET.fromstring(files[MANIFEST])
    ns = root.tag.split('}')[0] + '}' if '}' in root.tag else ''
    if ns:
        ET.register_namespace('', ns[1:-1])
    return root, ns


def add_pou(group, ns, name, meta, index=20):
    meta = ET.fromstring(meta)
    base = 'Logical Elements\\' + name + '.pou'
    for tag, suffix, identifier, attributes in (
        ('Folder', '', meta.findtext('Id'), {'FolderType': 'PouFolder', 'ParentIndex': str(index)}),
        ('MetadataDocument', '\\Metadata.meta', identity(name + '/meta'), {'Extension': '.meta', 'ParentIndex': '0'}),
        ('VariableWorksheet', '\\Variables.var', meta.findtext('ItemGroup/VariableWorksheet/Id'), {'Extension': '.var', 'ParentIndex': '1'}),
        ('CodeWorksheet', '\\Code.st', meta.findtext('ItemGroup/CodeWorksheet/Id'), {'Extension': '.st', 'Type': '.st', 'ParentIndex': '2'}),
    ):
        node = ET.SubElement(group, ns + tag, Include=base + suffix)
        ET.SubElement(node, ns + 'Id').text = identifier
        for key, value in attributes.items():
            ET.SubElement(node, ns + key).text = value


def carrier(files, sources, profile):
    core_prefix = LOGIC + 'NG_Core.pou/'
    files.update({name: data for name, data in sources.items() if not name.endswith('NG_Types.dt')})
    path = LOGIC + 'Main.pou/'
    files[path + 'Variables.var'] = b'VAR\n    Gateway : NG_Core;\n    Config : NG_Config;\n    Broker : NG_Bootstrap;\n    BuildMarker : STRING[80];\nEND_VAR\n'
    files[path + 'Code.st'] = f"""BuildMarker:='"agentVersion":"native-0.8.8"';
Broker.GatewayId:='';
Gateway(Enable:=FALSE,InitialBootstrap:=Broker,RequestedConfig:=Config,RequestedBroker:=Broker);
""".encode()
    root, ns = manifest(files)
    # The disabled compile harness has no UI editor. Keep these dependencies
    # in the supplier and in the complete Gateway project.
    unreachable = {name + '.pou' for name in (
        'NG_HmiEdit', 'NG_Utf8Label', 'NG_Clip', 'NG_UiJoin', 'NG_UiText', 'NG_Range', 'NG_Unix')}
    for name in list(files):
        if name.startswith(LOGIC) and name[len(LOGIC):].split('/')[0] in unreachable:
            del files[name]
    for group in root.iter(ns + 'ItemGroup'):
        for item in list(group):
            parts = item.get('Include', '').replace('\\', '/').split('/')
            if len(parts) > 1 and parts[0] == 'Logical Elements' and parts[1] in unreachable:
                group.remove(item)
    add_pou(ET.SubElement(root, ns + 'ItemGroup'), ns, 'NG_Core', files[core_prefix + 'Metadata.meta'])
    files[MANIFEST] = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    return files


def supplier(sources, base_path, vendor_library):
    if vendor_library is None:
        raise ValueError('--supplier-base also requires --vendor-library')
    base = read_archive(base_path)
    root, ns = manifest(base)
    inputs = {name.removesuffix('/Code.st') for name in sources if name.endswith('/Code.st')}
    native = {name.removesuffix('/Worksheet_1.st') for name in base if name.endswith('/Worksheet_1.st')}
    if inputs != native:
        raise ValueError('Native supplier skeleton and generated POU sets differ')
    for directory in sorted(inputs):
        base[directory + '/Worksheet_1.st'] = native_text(read_text(sources[directory + '/Code.st']))
        variables = read_text(sources[directory + '/Variables.var'])
        variables = re.sub(r'^([ \t]*(\w+)\s*:\s*[^\n;]+);',
                           lambda match: f"{match[1]} {{Id('{identity(directory.split('/')[-1][:-4] + '/' + match[2])}')}};",
                           variables, flags=re.M)
        base[directory + '/Variables.var'] = native_text(variables)
    datatypes = b'\xef\xbb\xbf' + native_text('\n'.join(read_text(sources[LOGIC + worksheet])
                                              for worksheet in ('NG_Types.dt', 'NG_CaptureTypes.dt')))
    base[LOGIC + 'NoName.dt'] = datatypes
    vendor = next(item for item in root.iter(ns + 'SolutionReference') if item.get('Include') == 'IIoT_Library')
    vendor_library.resolve(strict=True)
    vendor.find(ns + 'HintPath').text = r'$(LibrariesPath)\IIoT_Library.pcwlx'
    base[MANIFEST] = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    return base


def native_text(text):
    return text.replace('\n', '\r\n').encode('utf-8')


def customer_stream_sources(files, sources, old_version):
    from customer_clean import clean
    # Code.st is the carrier spelling of the native Worksheet_1.st. The customer
    # normalizer handles gateway literals differently for native library bodies.
    sources = {name: clean(name.replace('/Code.st', '/Worksheet_1.st'), data)
               for name, data in sources.items()}
    files = {name: clean(name, data) for name, data in files.items()}
    digest = hashlib.sha256(bytes.fromhex(CUSTOMER_CORE_SHA))
    for name, data in sorted(sources.items()):
        digest.update(name.encode() + b'\x00' + hashlib.sha256(data).digest())
    version = 'native-0.8.11-dev.' + digest.hexdigest()[:16]
    key = LOGIC + 'NG_Core.pou/Code.st'
    sources[key] = replace_once(read_text(sources[key]), old_version, version).encode()
    return files, sources, version


def build(output, profile, supplier_base, vendor_library, registered_logs=False, *, stream_revision=False):
    path = ROOT / 'projects/releases' / profile / 'native-0.8.8/project.pcwex'
    if hashlib.sha256(path.read_bytes()).hexdigest() != BASELINE[profile]:
        raise ValueError('Frozen baseline hash mismatch')
    files = read_archive(path)
    if stream_revision:
        if profile != 'AXCF2152' or registered_logs is not True:
            raise ValueError('Stream revision requires the AXCF2152 sim02 baseline')
        if supplier_base != CUSTOMER_CORE or hashlib.sha256(CUSTOMER_CORE.read_bytes()).hexdigest() != CUSTOMER_CORE_SHA:
            raise ValueError('Expected the generic AXCF2152 customer supplier')
        # Only the Modbus implementation and private state may change.
        prefix = LOGIC + 'NG_Modbus.pou/'
        st = (ROOT / 'src/NG_Modbus.st').read_text(encoding='utf-8')
        if not st.startswith('FUNCTION_BLOCK NG_Modbus\n') or not st.rstrip().endswith('END_FUNCTION_BLOCK'):
            raise ValueError('Unexpected NG_Modbus source')
        variables, body = st.rstrip().removesuffix('END_FUNCTION_BLOCK').rsplit('END_VAR\n', 1)
        variables = variables.removeprefix('FUNCTION_BLOCK NG_Modbus\n') + 'END_VAR\n'
        if variables.split('\nVAR\n')[0] != read_text(files[prefix+'Variables.var']).split('\nVAR\n')[0]:
            raise ValueError('Modbus interface changed')
        files[prefix+'Variables.var'] = variables.encode()
        files[prefix+'Code.st'] = body.encode()
    sources, version = library_sources(files, registered_logs, profile)
    if stream_revision:
        files, sources, version = customer_stream_sources(files, sources, version)
    output.mkdir(parents=True, exist_ok=False)
    for name, data in sources.items():
        path = output / 'iec' / name.removeprefix(LOGIC)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    harness = carrier(dict(files), sources, profile)
    if stream_revision:
        main = LOGIC + 'Main.pou/Code.st'
        harness[main] = harness[main].replace(b'native-0.8.8', version.encode())
    write_archive(output / 'compile-carrier.pcwex', harness)
    if supplier_base is not None:
        write_archive(output / 'NG_Core_Supplier.pcwex', supplier(sources, supplier_base, vendor_library))
    print(version)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', choices=BASELINE)
    parser.add_argument('output', type=Path)
    parser.add_argument('--supplier-base', type=Path)
    parser.add_argument('--vendor-library', type=Path)
    args = parser.parse_args()
    build(args.output, args.profile, args.supplier_base, args.vendor_library)

