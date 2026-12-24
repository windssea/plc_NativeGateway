"""Build an unpublished, disabled-by-default cooperative reader into the Core supplier."""
from pathlib import Path
import re

SOURCE = Path(__file__).resolve().parents[1]/'docs/verification/AXCF2152-minute01'
INPUTS = """    MinuteEnable : BOOL;
    MinuteReady : BOOL;
    MinuteHandle : UINT;
    MinutePath : STRING;
    MinuteStart : DINT;
    MinuteLength : DINT;
    MinuteHoldTail : BOOL;
    MinuteCurrentKey : STRING;
"""
OUTPUTS = """    MinuteRelease : BOOL;
    MinuteCapability : STRING;
    MinuteProgress : STRING[160];
    MinuteFault : INT;
    MinuteStored : INT;
"""
LOCALS = """    MinuteActive : BOOL;
    MinuteDeadline : ULINT;
    MinuteReads : INT;
    MinuteTails : INT;
    MinuteValid : BOOL;
    MinuteKey : STRING;
    MinuteTailKey : STRING;
    MinuteLatch : BOOL;
    MinuteChar : STRING;
"""
ACCEPT = """
 IF MinuteReady AND NOT MinuteLatch AND MinuteActive THEN
  MinuteLatch:=TRUE;
  ScPath:=MinutePath; ScRule:='minute';
  ScHandle:=MinuteHandle; ScOffset:=MinuteStart; ScWant:=MinuteLength;
  MinuteKey:=MID(ScPath,13,26);
  MinuteValid:=(LEN(MinuteKey)=13) AND (ScPath=CONCAT('/opt/plcnext/custom/test_',MinuteKey,'.log'));
  FOR ScJ:=1 TO LEN(MinuteKey) DO
   MinuteChar:=MID(MinuteKey,1,ScJ);
   IF ScJ=9 THEN MinuteValid:=MinuteValid AND (MinuteChar='_');
   ELSE MinuteValid:=MinuteValid AND (FIND('0123456789',MinuteChar)>0); END_IF;
  END_FOR;
  ScIndex:=0;
  FOR ScJ:=1 TO ScCount DO
   IF ScPaths[ScJ]=ScPath THEN ScIndex:=ScJ; END_IF;
  END_FOR;
  IF MinuteValid AND (ScIndex=0) AND (ScCount<30) AND (ScOffset=0) THEN
   ScCount:=ScCount+1; ScIndex:=ScCount; ScPaths[ScIndex]:=ScPath;
  END_IF;
  IF NOT MinuteValid OR (ScIndex=0) OR (ScWant<1) OR (ScWant>160) THEN
   ScFault:=1; MinuteRelease:=TRUE; ScStage:=99;
  ELSIF ScOffset<>ScOffsets[ScIndex] THEN
   ScFault:=2; MinuteRelease:=TRUE; ScStage:=99;
  ELSE
   MinuteDeadline:=LogNow+ULINT#6500;
   IF MinuteHoldTail THEN ScStage:=10; ELSE ScStage:=20; END_IF;
  END_IF;
 END_IF;
10:
 IF MinuteCurrentKey<>MinuteKey THEN
  MinuteTails:=MinuteTails+1; MinuteTailKey:=MinuteKey; ScStage:=20;
 ELSIF LogNow>MinuteDeadline THEN MinuteRelease:=TRUE; ScFault:=11; ScStage:=99; END_IF;
"""


def integrate_minute(variables, code):
    raw=(SOURCE/'Main.var').read_text(encoding='utf-8-sig')
    items=[re.sub(r" \{Id\('[^']+'\)\}", "", x) for x in raw.splitlines()
           if re.match(r'^    Sc\w+ :',x)]
    main=(SOURCE/'Main.st').read_text(encoding='utf-8-sig')
    body=main[main.index('ScClient(EN:'):]
    body=body[:body.index('IF MinWriter.BorrowReady')] + """
IF MinuteReady AND NOT MinuteLatch AND ((ScStage=80) OR (ScStage=99)) THEN
 MinuteRelease:=TRUE; ScFault:=81;
END_IF;
CASE ScStage OF
0:
""" + ACCEPT + body[body.index('20:\n IF ScSeek.Error'):]
    body=body.replace('AgentNowMs','LogNow').replace('MinRelease','MinuteRelease').replace('MinReads','MinuteReads')
    if any(x in body for x in ['MinWriter','FILE_OPEN','FILE_WRITE','ScOpen','ScWrite']):
        raise ValueError('Unexpected file access in borrowed-handle reader')
    def isolate(text):
        return re.sub(r'\bSc(?=[A-Z])','Mh',text)
    variables=variables.replace('VAR_INPUT\n','VAR_INPUT\n'+INPUTS,1)
    variables=variables.replace('VAR_OUTPUT\n','VAR_OUTPUT\n'+OUTPUTS,1)
    variables=variables.replace('\nVAR\n','\nVAR\n'+LOCALS+isolate('\n'.join(items))+'\n',1)
    stage="""MinuteActive:=Enable AND Ready AND MinuteEnable AND NOT StartupFault
 AND (Bootstrap.GatewayId='NG-HUB-2152-01') AND (Bootstrap.GatewayId=LatchedBootstrap.GatewayId)
 AND (Bootstrap.BrokerUri=LatchedBootstrap.BrokerUri);
IF NOT MinuteReady THEN MinuteRelease:=FALSE; MinuteLatch:=FALSE; END_IF;
MinuteCapability:='DISABLED';
IF MinuteActive THEN MinuteCapability:='minute01'; END_IF;
IF MinuteActive OR (MhStage<>0) THEN
""" + isolate(body) + """
ELSIF MinuteReady THEN MinuteRelease:=TRUE;
END_IF;
MinuteFault:=MhFault; MinuteStored:=MhAcked;
MinuteProgress:=CONCAT(MinuteCapability,' read=',TO_STRING(MinuteReads,'{0:d}'),' tail=',TO_STRING(MinuteTails,'{0:d}'));
MinuteProgress:=CONCAT(MinuteProgress,' stored=',TO_STRING(MhAcked,'{0:d}'),' fault=',TO_STRING(MhFault,'{0:d}'));
"""
    anchor='LogFileBusy:=ScBusy;'
    if code.count(anchor)!=1:
        raise ValueError('Review Core lifecycle')
    return variables,code.replace(anchor,stage+anchor)
