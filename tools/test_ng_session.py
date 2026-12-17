"""Execute only the pinned published bridge worksheet with a simulated editor and host."""
from pathlib import Path
import re, json, hashlib, zipfile
from types import SimpleNamespace
from copy import deepcopy as clone

def compile_scan(st):
    # Translate the specific ST constructs present in this worksheet.
    st = re.sub(r"'(?:[^']|'')*'|\(\*.*?\*\)|//[^\n]*",
                lambda m: m[0] if m[0].startswith("'") else "", st, flags=re.S)
    strings = []
    def literal(match):
        strings.append(match[0][1:-1].replace("''", "'").replace("$N", "\n"))
        return f"__lit{len(strings)-1}"
    st = re.sub(r"'(?:[^']|'')*'", literal, st)
    st = st.replace("LDT#1970-01-01-00:00:00", "epoch").replace("T#10s","TIME10")
    parts = re.split(r"(\b(?:THEN|ELSE|OF|DO)\b|;|(?m:^[ \t]*\d+:))", st)
    indent, case_base = 0, None
    program, names = [], set()
    pending = ""
    def expr(value):
        value = re.sub(r"\b(?:USINT|UDINT|ULINT|LINT|UINT|DINT|INT|BYTE)#", "", value.strip())
        for old, new in (("TRUE","True"),("FALSE","False"),("AND","and"),("OR","or"),("NOT","not")):
            value = re.sub(rf"\b{old}\b", new, value)
        value = value.replace("<>","!=")
        value = re.sub(r"(?<![:<>=!])=(?!=)", "==", value)
        value=value.replace(" MOD ", " % ")
        return " ".join(value.replace(":=", "=").replace("/", "//").split())
    def emit(line):
        program.append("    "*indent + line)
    for chunk in parts:
        chunk = chunk.strip()
        if not chunk:
            continue
        if chunk == "DO":
            loop=re.fullmatch(r"FOR (\w+)\s*:=\s*(.+?) TO (.+?)( BY -1)?",pending)
            assert loop,pending
            step=-1 if loop[4] else 1
            emit(f"for {loop[1]} in range({loop[2]}, {loop[3]}+({step}), {step}):")
            indent+=1
        elif chunk == "THEN":
            kind, condition = pending.split(None, 1)
            if kind == "ELSIF":
                indent -= 1
            assert kind in {"IF","ELSIF"}
            emit(("if " if kind=="IF" else "elif ") + expr(condition) + ":")
            indent += 1
        elif chunk == "ELSE":
            assert not pending
            indent -= 1
            emit("else:")
            indent += 1
        elif chunk == "OF":
            assert pending.startswith("CASE ") and case_base is None
            emit("__case = " + expr(pending[5:]))
            case_base = indent
        elif re.fullmatch(r"\d+:",chunk):
            assert case_base is not None and not pending
            first = indent == case_base
            indent = case_base
            emit(("if " if first else "elif ") + "__case == " + chunk)
            indent += 1
        elif chunk == ";":
            if pending in ("END_IF","END_FOR"):
                indent -= 1
            elif pending == "END_CASE":
                indent, case_base = case_base, None
            elif pending == "RETURN":
                emit("raise ScanReturn")
            elif pending == "EXIT":
                emit("break")
            else:
                assignment = re.match(r"([\w.]+(?:\[[\w.+-]+\][\w.]*)?)\s*:=\s*([\s\S]*)\Z", pending)
                if assignment:
                    names.add(assignment[1])
                    emit(assignment[1] + " = clone(" + expr(assignment[2]) + ")")
                else:
                    emit(expr(pending))
        else:
            pending = (pending + " " + chunk).strip()
            continue
        pending = ""
    assert indent == 0 and case_base is None and not pending
    program = "\n".join(program) + "\n"

    return compile(program,"<published bridge simulated ST>","exec"), names, strings

class ScanReturn(Exception):
    pass
if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]/"projects/libraries/AXCF2152-2.2.9"
    library=root/"NG_HMI.pcwlx"
    digest=hashlib.sha256(library.read_bytes()).hexdigest()
    if digest!="c3582f44666599f0ef0ea87d4700982e366d7c96f7c555591a4221697dcd6b18":
        raise ValueError("Unreviewed library")
    with zipfile.ZipFile(library) as z:
        st=z.read("PROJECT/Logical%20Elements/NG_HMI_Bridge.pou/Code.st").decode("utf-8-sig")
    st=re.sub(r"\bHMI\b","Hmi",st)
    code,names,strings=compile_scan(st)
    class Data(SimpleNamespace):
        def __getattr__(self,key):
            if key.startswith("__"): raise AttributeError(key)
            return False
    class Editor(Data):
        def __call__(self,**args):
            self.Submit=self.SubmitMode=self.SubmitBroker=self.SubmitReset=False
            if args['Purge']:
                self.Draft=None
                return
            h=args["Hmi"]
            if h.Load or (args['ReceiptReady'] and args['ReceiptApplied']):
                self.Draft=args["Active"].Version
                h.Load=False
            if h.Navigation=="COMMIT": self.Submit=True
            if h.Navigation=="RESETCOMMIT": self.SubmitReset=True
            if h.Navigation=="BROKERCOMMIT":
                self.SubmitBroker=True
                self.NewBroker=Data(GatewayId=h.BrokerGatewayId)
            h.Navigation=""
    ns=dict.fromkeys(names,0)
    ns.update({f"__lit{i}":s for i,s in enumerate(strings)})
    ns.update(Hmi=Data(),EmptyHmi=Data(),EmptyBroker=Data(),NewBroker=Data(),EmptyDraft=Data(),Panel=Editor(),
              Bootstrap=Data(GatewayId="isolated",BrokerUri="tcp://isolated",UtcOffsetMinutes=0),
              AgentVersion="isolated",Managed=False,LocalRevision=1,Active=Data(Version=45),States=[],Samples=[],
              Busy=False,StoreBusy=False,CommandId=0,CommandAckId=0,CommandResult="",SessionId=0,
              MaintenanceAuthorized=False,IdentityAuthorized=False,BrokerAuthorized=False,ClearAuthorized=False,
              ResetAuthorized=False,PermitUntilMs=0,NowMs=0,ScanReturn=ScanReturn,clone=clone,
              LEFT=lambda s,n:s[:n],TO_STRING=lambda v,fmt:str(v),NG_UiText=lambda s,en:s)
    def scan(**kw):
        ns.update(kw)
        try:exec(code,ns)
        except ScanReturn:pass
        return ns["Hmi"]
    assert scan(GW_Nav=70).Status=="DISALLOWED"
    assert scan(MaintenanceAuthorized=True,SessionId=7,PermitUntilMs=300001).Status=="DISALLOWED"
    h=scan(PermitUntilMs=300000)
    assert ns["Panel"].Draft==45
    ns["Panel"].Draft=55
    h.View=2
    h.Password="temporary"
    for t in range(20,21001,20):
        h=scan(NowMs=t,Busy=t%10000<180,StoreBusy=t%10000<180)
        assert h.View==2 and ns["Panel"].Draft==55 and h.Password=="temporary"
    assert scan(GW_Nav=36) and ns["Submit"]
    scan(CommandId=1,Busy=True)
    assert not ns["Submit"]
    assert scan(CommandAckId=1,Busy=False,CommandResult="STORAGE_ERROR").Status=="STORAGE_ERROR"
    assert ns["Panel"].Draft==55 and ns["LastReceiptId"]==1
    scan(GW_Nav=36)
    assert ns["Submit"]
    scan(CommandId=2,CommandAckId=2,CommandResult="APPLIED",Active=Data(Version=56))
    assert ns["Panel"].Draft==56 and ns["LastReceipt"]=="APPLIED"
    for nav,reason in [(70,"RESET_DISALLOWED"),(67,"CLEAR_DISALLOWED"),(58,"BROKER_DISALLOWED")]:
        assert scan(GW_Nav=nav).Status==reason
    h.BrokerGatewayId="other"
    assert scan(GW_Nav=58,BrokerAuthorized=True).Status=="IDENTITY_CHANGE_DISALLOWED"
    assert scan(GW_Nav=70,ResetAuthorized=True) and ns["SubmitReset"]
    h.Password="temporary"
    h=scan(MaintenanceAuthorized=False,GW_Nav=70)
    assert h.Password=="" and ns["Panel"].Draft is None and not ns["SubmitReset"] and ns["LastReceipt"]==""
    h=scan(MaintenanceAuthorized=True,SessionId=8,Active=Data(Version=66),GW_Nav=70)
    assert ns["Panel"].Draft==66 and not ns["SubmitReset"]
    assert scan(NowMs=300000).Status=="DISALLOWED"
    print(json.dumps(dict(library=digest,source="published bridge ST translated to Python; simulated editor and command receipts",scans=1050,
        file_busy_windows_ms=[10000,20000],fail_and_retry=True,revoke_and_reload=True,lease_expiry=True,
        real_plc=False,real_credentials=False,passed=True),indent=2))
