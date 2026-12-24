"""Share the audited sim02 state machine between the native source and NG_Core."""
from pathlib import Path
import re

SOURCE = Path(__file__).resolve().parents[1]/'docs/verification/AXCF2152-sim02/strict'
INPUTS = """    LogSimEnable : BOOL;
    LogRunFile : STRING;
    LogProductionFile : STRING;
    LogAlarmFile : STRING;
"""
OUTPUTS = """    LogCapability : STRING;
    LogRules : STRING[160];
    LogProgress : STRING[160];
    LogFileBusy : BOOL;
"""


def machine():
    declarations = (SOURCE/'Main.var').read_text(encoding='utf-8-sig')
    fields = [re.sub(r" \{Id\('[^']+'\)\}", "", line) for line in declarations.splitlines()
              if re.match(r'^    (Sc|Gl|Cp|Cfg|RunMs|ProductionMs|AlarmMs)\w* :', line)]
    fields += ['    LogActive : BOOL;', '    LogNow : ULINT;']
    st = (SOURCE/'Main.st').read_text(encoding='utf-8-sig')
    st = st[st.index('IF (Sim1.LastWrittenSequence>0)'):]
    for idx, name in enumerate(('LogRunFile','LogProductionFile','LogAlarmFile'), 1):
        st = st.replace(f'(Sim{idx}.LastWrittenSequence>0)', 'LogActive')
        st = st.replace(f'Sim{idx}.LastFile', name)
    st = st.replace('AgentNowMs','LogNow')
    st = st.replace('NOT AgentCore.FileTurnBusy AND NOT Logger.Busy AND NOT Sim1.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy',
                    'FileTurnGranted AND NOT Store.FileTurnBusy AND LogActive')
    # Test fixtures and startup negative probes stay in the original evidence only.
    st = re.sub(r'   GlDay:=.*?   GlOk:=FALSE;', '   GlOk:=FALSE;', st, flags=re.S)
    st = re.sub(r'   IF GlProbe=[01] THEN .*?END_IF;\n', '', st)
    st = re.sub(r'   IF GlProbe<2 THEN.*?   IF GlOk THEN ScPath', '   IF GlOk THEN ScPath', st, flags=re.S)
    st = st.replace("GlPat:='Sim02R?n.log';", "GlPat:='Sim02Run.log';")
    st = st.replace('ScServer:=Bootstrap.BrokerUri;', 'ScServer:=LatchedBootstrap.BrokerUri;')
    assert 'Sim1.' not in st and 'AgentCore.' not in st and 'Logger.' not in st
    return '\n'.join(fields)+'\n', st


def integrate(variables, code):
    fields, st = machine()
    variables = variables.replace('VAR_INPUT\n','VAR_INPUT\n'+INPUTS,1)
    variables = variables.replace('VAR_OUTPUT\n','VAR_OUTPUT\n'+OUTPUTS,1)
    variables = variables.replace('\nVAR\n','\nVAR\n'+fields,1)
    anchor = 'Store(Save:=Save, Candidate:=Pending, FileStem:=LatchedStem, FileTurnGranted:=FileTurnGranted);'
    assert code.count(anchor)==1 and 'LogActive : BOOL;' in variables
    code = code.replace(anchor,anchor.replace(':=FileTurnGranted)',':=FileTurnGranted AND NOT ScBusy)'))
    logic = """LogCapability:='DISABLED';
LogActive:=Enable AND LogSimEnable AND Ready AND NOT StartupFault
 AND (LatchedBootstrap.GatewayId='NG-HUB-2152-01')
 AND (Bootstrap.GatewayId=LatchedBootstrap.GatewayId)
 AND (Bootstrap.BrokerUri=LatchedBootstrap.BrokerUri);
LogNow:=GET_MICROSECONDS(TRUE)/ULINT#1000;
IF LogActive THEN LogCapability:='sim02'; END_IF;
IF LogActive OR ScBusy THEN
""" + st + """
END_IF;
LogFileBusy:=ScBusy;
FileTurnBusy:=Store.FileTurnBusy OR LogFileBusy;
LogRules:=CONCAT(LogCapability,' v',TO_STRING(CfgVersion,'{0:d}'),' run=',TO_STRING(RunMs,'{0:d}'));
LogRules:=CONCAT(LogRules,' production=',TO_STRING(ProductionMs,'{0:d}'),' alarm=',TO_STRING(AlarmMs,'{0:d}'));
LogProgress:=CONCAT('files=',TO_STRING(ScCount,'{0:d}'),' stored=',TO_STRING(ScAcked,'{0:d}'),' cp=',TO_STRING(CpCommits,'{0:d}'));
LogProgress:=CONCAT(LogProgress,' fault=',TO_STRING(ScFault,'{0:d}'));
"""
    return variables, code.replace('FileTurnBusy:=Store.FileTurnBusy;',logic,1)
