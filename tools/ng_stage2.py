"""Stage B4/D4 worksheets against the pinned C1 sources, leaving host-specific code intact."""
from build_ng_core import ROOT, replace_once
from ng_common import pinned, require, sources, worksheets

PARENTS = {
    '1252': ('native-0.8.12-dev.03dc0a666c1ba320', 'ff19b67dbb0b9c69702de2e5130dd109edd91700ce8a001a8114e884df833463'),
    '2152': ('native-0.8.13-dev.4209b73c9dfd789f', '424468895003237d4841cadf13dc39ad1a0cc57d1a8992be2fb4f637b1cdd0f9'),
}
TX = '    IF (TxKind=0) AND (NOT TimeMode OR NativeClock.ControlAllowed) THEN\n'
ACK = '    IF AckPending AND (NOT TimeMode OR NativeClock.ConfigGetReady) THEN'
PERIOD = "IF (Nav = 'PERIOD')"
APPLY = 'IF Hmi.Apply THEN'


def parent(model):
    version, digest = PARENTS[model]
    path = ROOT/'projects/releases'/('AXCF'+model)/version/'project.pcwex'
    return path, digest, pinned(path, digest)


def section(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i)]


def diagnostics(code, source, model):
    # Both old blocks must match the approved single-project baseline before removal.
    original = worksheets(parent(model)[2])['Main']
    event = section(original, 'DeviceEventPending:=FALSE;\nIF TelemetryAllowed', 'DeadCount:=0;')
    heartbeat = section(original, "        TxKind := 4; TxTopic := CONCAT(Prefix,'heartbeat');",
                        '        IF NOT TelemetryAllowed OR (Active.Version=0)')
    code = replace_once(code, event, 'DeviceEventPending:=FALSE;\n')
    code = replace_once(code, heartbeat, "        TxKind := 4; TxTopic := CONCAT(Prefix,'heartbeat');\n")
    return replace_once(code, TX+ACK, section(source['Main'][1], TX, ACK)+ACK)


def panel_changes(files, source, model):
    st = worksheets(files)
    editor = st['NG_HmiEdit']
    draft = source['NG_HmiEdit'][1]
    editor = replace_once(editor, section(editor, PERIOD, APPLY), section(draft, PERIOD, APPLY))
    if "IF (point.name='voltage')" in editor:
        old = section(editor, "IF (point.name='voltage')", 'IF i = p THEN marker')
        editor = replace_once(editor, old, section(draft, 'Utf8(Text := point.name', 'IF i = p THEN marker'))
    else:
        require(editor.count('NG_UiText(point.name,Hmi.English)') == 2, 'Unexpected legacy label')
        editor = editor.replace('NG_UiText(point.name,Hmi.English)', 'TO_WSTRING(point.name,"")')
    if model=='1252' and 'Main' in st:
        editor = replace_once(editor, "Hmi.Host := '192.168.0.5'; Hmi.Port := '11502';", "Hmi.Host := ''; Hmi.Port := '';")
        editor = replace_once(editor, "Hmi.DeviceEnabled := 'true';", "Hmi.DeviceEnabled := 'false';")
    keys = ("ELSIF Value='Local changes active.", "ELSIF Value='Local maintenance active.",
            "ELSIF Value='Waiting for initial Hub configuration.", "ELSIF Value='INVALID_STALE_INTERVAL'")
    before = st['NG_UiText'].split('RETURN;', 1)
    after = source['NG_UiText'][1].split('RETURN;', 1)
    for i in range(2):
        messages = [l for l in after[i].splitlines() if l.startswith(keys)]
        require(len(messages)==len(keys), 'Missing stage 2 translation')
        lines = [l for l in before[i].splitlines() if not l.startswith(keys)]
        pos, = [j for j,l in enumerate(lines) if l.startswith('IF Value=')]
        lines[pos+1:pos+1] = messages
        before[i] = '\n'.join(lines)
    return {'NG_UiText':'\nRETURN;'.join(before), 'NG_HmiEdit':editor}


def standalone_changes(model, files):
    source = sources()
    return dict(panel_changes(files, source, model), Main=diagnostics(worksheets(files)['Main'], source, model))
