"""Versioned changes to the reference HMI editor. The core owns all durable writes."""
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL
import re

ROOT = Path(__file__).resolve().parents[1] / 'projects/libraries/NG_HMI/AXCF2152'


def update(members):
    prefix = 'PROJECT/Logical%20Elements/'
    for name in ['NG_HMI_Bridge','NG_HmiEdit']:
        folder = prefix + name + '.pou/'
        code = members[folder+'Code.st'].decode('utf-8-sig').replace('\r\n','\n')
        variables = members[folder+'Variables.var'].decode('utf-8-sig').replace('\r\n','\n')
        def add(block, declarations):
            nonlocal variables
            after = ('\n' if block=='VAR' else '')+block+'\n'
            if variables.count(after)!=1:
                raise ValueError(block)
            lines = []
            for field in declarations.split(';'):
                key = field.split(':')[0].strip()
                uid = uuid5(NAMESPACE_URL,'NG-HMI-2.1/'+name+'/'+key)
                lines.append(f"    {field.strip()} {{Id('{uid}')}};")
            variables = variables.replace(after,after+'\n'.join(lines)+'\n')
        if name=='NG_HmiEdit':
            add('VAR_INPUT','Purge : BOOL; ReceiptReady : BOOL; ReceiptApplied : BOOL')
            add('VAR','EmptyDraft : NG_Config; EmptyBroker : NG_Bootstrap')
            code = """IF Purge THEN
    Draft:=EmptyDraft; NewBroker:=EmptyBroker; Submit:=FALSE; SubmitBroker:=FALSE;
    SubmitMode:=FALSE; SubmitReset:=FALSE; ClearConfig:=FALSE; NewManaged:=FALSE;
    Dirty:=FALSE; Awaiting:=FALSE; Initialized:=FALSE; Reload:=FALSE;
    ModeReviewOpen:=FALSE; ResetReviewOpen:=FALSE; ModeTargetManaged:=FALSE;
    BaseVersion:=0; BaseRevision:=0; RefreshAt:=0; Nav:=''; cmd:=FALSE;
    device:=BlankDevice; point:=BlankPoint;
    FOR i:=1 TO 32 DO EditPoints[i]:=BlankPoint; END_FOR;
    FOR i:=1 TO 8 DO rows[i]:=""; END_FOR;
    RETURN;
END_IF;
NewBroker.Password:='';
""" + code
            pattern = 'IF Awaiting AND (Active.Version = Draft.Version) AND NOT Busy THEN Dirty := FALSE; Awaiting := FALSE; Reload := TRUE; Hmi.View:=0; END_IF;'
            if code.count(pattern)!=1: raise ValueError('editor ack')
            code = code.replace(pattern, """IF ReceiptReady THEN
    Awaiting:=FALSE;
    IF ReceiptApplied THEN Dirty:=FALSE; Reload:=TRUE; Hmi.View:=0; END_IF;
END_IF;""")
        else:
            add('VAR_INPUT','SessionId : ULINT; PermitUntilMs : ULINT; CommandAckId : ULINT; CommandResult : NG_Text; CommandId : ULINT; ClearAuthorized : BOOL; BrokerAuthorized : BOOL; AgentVersion : STRING[80]')
            add('VAR_OUTPUT','Authorized : BOOL; InterfaceVersion : UINT := 21; LastReceipt : NG_Text; LastReceiptId : ULINT')
            add('VAR','BoundSession : ULINT; EmptyHmi : NG_Hmi; EmptyDraft : NG_Config; EmptyBroker : NG_Bootstrap; ReceiptReady : BOOL; Blocked : BOOL; Denied : NG_Text')
            code = (ROOT/'bridge21.st').read_text(encoding='utf-8').replace('(* NAVIGATION *)',(ROOT/'GatewayCommands.st').read_text())
        members[folder+'Code.st']=code.encode()
        members[folder+'Variables.var']=variables.encode()
