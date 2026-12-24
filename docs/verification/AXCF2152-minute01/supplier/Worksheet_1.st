AgentVersionTag:='"agentVersion":"native-0.8.9-dev.dc9d926b17a97b59"';
AgentVersion:=MID(AgentVersionTag,LEN(AgentVersionTag)-17,17);
IF NOT StartLatched THEN
    IF NOT Enable THEN SnapshotDrainValid:=FALSE; SnapshotValid:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotRestartLossUnknown:=TRUE;
SnapshotBootAccountingComplete:=FALSE;
VerifiedUtcMs:=ULINT#0;
HasHubBaseline:=FALSE;
TelemetryAllowed:=FALSE;
StoreNeedsMigration:=FALSE;
SyncAgeMs:=ULINT#0;
SnapshotValid:=FALSE;
SnapshotBootId:=''; SnapshotActiveVersion:=0;
SnapshotDeviceCount:=0; SnapshotPointCount:=0;
SnapshotSourceSweepEnabled:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotStoredVersion:=0; SnapshotStoredMessageId:=''; SnapshotStoredEnabled:=FALSE;
RETURN; END_IF;
    IF NOT NG_ValidId(InitialBootstrap.GatewayId)
        OR (LEN(InitialBootstrap.BrokerUri)<=6)
        OR ((LEFT(InitialBootstrap.BrokerUri,6)<>'tcp://') AND (LEFT(InitialBootstrap.BrokerUri,6)<>'ssl://'))
        OR (RequireExistingStore AND ((StorageStem<>'/opt/plcnext/NativeGateway')
            OR (MinimumStoredVersion=0)))
        OR (NOT RequireExistingStore AND ((LEN(StorageStem)<=20) OR (LEFT(StorageStem,20)<>'/opt/plcnext/custom/')
            OR NOT NG_ValidId(RIGHT(StorageStem,MAX(0,LEN(StorageStem)-20)))))
        OR (InitialBootstrap.UtcOffsetMinutes < -840) OR (InitialBootstrap.UtcOffsetMinutes > 840) THEN
        StartupFault:=TRUE; StateText:='INVALID_STARTUP_PROFILE'; SnapshotDrainValid:=FALSE; SnapshotValid:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotRestartLossUnknown:=TRUE;
SnapshotBootAccountingComplete:=FALSE;
VerifiedUtcMs:=ULINT#0;
HasHubBaseline:=FALSE;
TelemetryAllowed:=FALSE;
StoreNeedsMigration:=FALSE;
SyncAgeMs:=ULINT#0;
SnapshotValid:=FALSE;
SnapshotBootId:=''; SnapshotActiveVersion:=0;
SnapshotDeviceCount:=0; SnapshotPointCount:=0;
SnapshotSourceSweepEnabled:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotStoredVersion:=0; SnapshotStoredMessageId:=''; SnapshotStoredEnabled:=FALSE;
RETURN;
    END_IF;
    LatchedBootstrap:=InitialBootstrap;
    LatchedBootstrap.ClientId:=InitialBootstrap.GatewayId;
    LatchedStem:=StorageStem; ExistingOnly:=RequireExistingStore; MinimumVersion:=MinimumStoredVersion;
    TimeMode:=UseHubTime;
    TimeBasis:=TimeBasisRef;
    TimeDriftPpm:=DriftBoundPpm;
    TimeDriftEvidence:=DriftEvidence;
    StartLatched:=TRUE;
    StartupFault:=FALSE;
    StateText:='RESTORING';
END_IF;
Running:=Enable AND StartupReady AND Initialized;
Ready:=StartupReady AND Initialized;
Clock(IN := NOT Clock.Q, PT := T#20d);
NowMs := Epoch + TO_ULINT(TO_DINT(Clock.ET));
IF Clock.Q THEN Epoch := Epoch + ULINT#1728000000; END_IF;
SystemUnixMs := SystemUtcMs; UnixMs:=SystemUnixMs;
Reconnect := FALSE; ResetMeters := FALSE; TxRequest := FALSE; RxAccept := FALSE; SubmitDataAck:=FALSE;

Store(Save:=Save, Candidate:=Pending, FileStem:=LatchedStem, FileTurnGranted:=FileTurnGranted AND NOT ScBusy);
LogCapability:='DISABLED';
LogActive:=Enable AND LogSimEnable AND Ready AND NOT StartupFault
 AND (LatchedBootstrap.GatewayId='NG-HUB-2152-01')
 AND (Bootstrap.GatewayId=LatchedBootstrap.GatewayId)
 AND (Bootstrap.BrokerUri=LatchedBootstrap.BrokerUri);
LogNow:=GET_MICROSECONDS(TRUE)/ULINT#1000;
IF LogActive THEN LogCapability:='sim02'; END_IF;
IF LogActive OR ScBusy THEN
IF LogActive AND (LogRunFile<>'') AND (ScCount<30) THEN
 ScFound:=FALSE;
 FOR ScJ:=1 TO ScCount DO IF ScPaths[ScJ]=LogRunFile THEN ScFound:=TRUE; END_IF; END_FOR;
 IF NOT ScFound THEN ScCount:=ScCount+1; ScPaths[ScCount]:=LogRunFile; ScRules[ScCount]:='run'; END_IF;
END_IF;

IF LogActive AND (LogProductionFile<>'') AND (ScCount<30) THEN
 ScFound:=FALSE;
 FOR ScJ:=1 TO ScCount DO IF ScPaths[ScJ]=LogProductionFile THEN ScFound:=TRUE; END_IF; END_FOR;
 IF NOT ScFound THEN ScCount:=ScCount+1; ScPaths[ScCount]:=LogProductionFile; ScRules[ScCount]:='production'; END_IF;
END_IF;

IF LogActive AND (LogAlarmFile<>'') AND (ScCount<30) THEN
 ScFound:=FALSE;
 FOR ScJ:=1 TO ScCount DO IF ScPaths[ScJ]=LogAlarmFile THEN ScFound:=TRUE; END_IF; END_FOR;
 IF NOT ScFound THEN ScCount:=ScCount+1; ScPaths[ScCount]:=LogAlarmFile; ScRules[ScCount]:='alarm'; END_IF;
END_IF;
ScClient(EN:=(ScNet>0) AND (ScNet<900),strServerUri:=ScServer,strClientId:=ScId,strPersistDir:='',diMaxBufferedMessages:=DINT#0,ENO=>ScReady);
ScClient.Connect(ScNet=10,ScUser,ScPass,ScOptions,ScConnect);
ScClient.StartConsuming(ScNet=20,ScConsume);
ScClient.Subscribe(ScNet=30,ScSub,DINT#1,ScSubscribe);
IF (ScNet=120) OR (ScNet=121) THEN
 ScClient.Publish(ScNet=120,CfgReply,CfgTx,TO_UDINT(LEN(CfgOut)),DINT#1,FALSE,ScPublish);
ELSE ScClient.Publish(ScNet=110,ScTopic,ScTx,ScLen,DINT#1,FALSE,ScPublish); END_IF;
ScMessage:=ScClient.TryConsumeMessage(ScPoll,ScRxTopic,ScRx,ScInfo,ScReceive);
CASE ScNet OF
0:
 ScServer:=LatchedBootstrap.BrokerUri; ScId:='NG-HUB-2152-01-sim02';
 ScTopic:='ng/NG-HUB-2152-01/log'; ScFilter:=CONCAT(ScTopic,'/ack'); CfgTopic:=CONCAT(ScTopic,'/config'); CfgReply:=CONCAT(CfgTopic,'/ack'); CfgNext:=0;
 ScOptions.diConnectTimeout:=5; ScOptions.diKeepAliveInterval:=20;
 ScOptions.xCleanSession:=TRUE; ScOptions.diMqttVersion:=4; ScOptions.diMaxInflight:=4;
 ScNet:=5; ScTimeout:=LogNow+ULINT#20000;
5: IF ScReady THEN ScNet:=10; END_IF;
10: ScNet:=11;
11: IF ScConnect.xDone THEN ScNet:=20; ELSIF ScConnect.xError THEN ScNet:=900; END_IF;
20: ScNet:=21;
21: IF ScConsume.xDone THEN ScSub:=ScFilter; ScNet:=30; ELSIF ScConsume.xError THEN ScNet:=900; END_IF;
29: ScNet:=30;
30: ScNet:=31;
31: IF ScSubscribe.xDone THEN IF ScSub=ScFilter THEN ScSub:=CfgTopic; ScNet:=29; ELSE ScNet:=100; END_IF; ELSIF ScSubscribe.xError THEN ScNet:=900; END_IF;
100: IF LogNow>=CfgNext THEN
 CfgStatus:='READY'; IF CfgVersion>0 THEN CfgStatus:='APPLIED'; END_IF;
 CfgOut:=CONCAT('{"gatewayId":"NG-HUB-2152-01","profile":"sim02","version":',TO_STRING(CfgVersion,'{0:d}'),',"status":"',CfgStatus,'","message":"SIM_ONLY","run":',TO_STRING(RunMs,'{0:d}'));
 CfgOut:=CONCAT(CfgOut,',"production":',TO_STRING(ProductionMs,'{0:d}'),',"alarm":',TO_STRING(AlarmMs,'{0:d}'),'}');
 CfgEncode(REQ:=FALSE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=LEN(CfgOut),SRC:=CfgOut,BUFFER:=CfgTx);
 CfgEncode(REQ:=TRUE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=LEN(CfgOut),SRC:=CfgOut,BUFFER:=CfgTx);
 IF CfgEncode.Done THEN ScNet:=120; ScTimeout:=LogNow+ULINT#10000; CfgNext:=LogNow+ULINT#10000; END_IF;
ELSIF ScWaiting AND (LogNow>=ScRetry) THEN ScNet:=110; ScTimeout:=LogNow+ULINT#10000; END_IF;
120: ScNet:=121;
121: IF ScPublish.xDone THEN ScNet:=100; CfgSent:=CfgSent+1; ELSIF ScPublish.xError THEN ScNet:=900; END_IF;
110: ScNet:=111; ScSent:=ScSent+1;
111: IF ScPublish.xDone THEN ScNet:=100; ScRetry:=LogNow+ULINT#5000;
 ELSIF ScPublish.xError THEN ScNet:=900; END_IF;
900: ScPoll:=FALSE; ScTimeout:=LogNow+ULINT#3000; ScNet:=901;
901: IF NOT ScReady AND NOT ScClient.xBusy AND (LogNow>=ScTimeout) THEN ScNet:=0; END_IF;
END_CASE;
IF (ScNet>0) AND (ScNet<900) AND (ScNet<>100) AND (LogNow>ScTimeout) THEN ScNet:=900; END_IF;
IF (ScNet>=100) AND (ScNet<900) THEN
 IF ScReceive.xDone THEN
  ScPoll:=FALSE;
IF ScMessage AND (ScRxTopic=CfgTopic) AND (ScInfo.udiLength>0) AND (ScInfo.udiLength<240) THEN
 CfgDecode(REQ:=FALSE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=TO_INT(ScInfo.udiLength),BUFFER:=ScRx,DST:=CfgIn);
 CfgDecode(REQ:=TRUE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=TO_INT(ScInfo.udiLength),BUFFER:=ScRx,DST:=CfgIn);
 CfgOk:=CfgDecode.Done;
 FOR CfgI:=1 TO 4 DO
  CASE CfgI OF
   1: CfgPrefix:='"version":';
   2: CfgPrefix:='"run":';
   3: CfgPrefix:='"production":';
   4: CfgPrefix:='"alarm":';
  END_CASE;
  CfgPos:=FIND(CfgIn,CfgPrefix)+LEN(CfgPrefix);
  CfgVal[CfgI]:=0;
  FOR CfgJ:=0 TO 8 DO
   IF CfgPos+CfgJ>LEN(CfgIn) THEN CfgOk:=FALSE; EXIT; END_IF;
   CfgDigit:=FIND('0123456789',MID(CfgIn,1,CfgPos+CfgJ))-1;
   IF CfgDigit<0 THEN EXIT; END_IF;
   CfgVal[CfgI]:=CfgVal[CfgI]*10+CfgDigit;
  END_FOR;
  IF (CfgI>1) AND (CfgVal[CfgI]<>0) AND ((CfgVal[CfgI]<1000) OR (CfgVal[CfgI]>3600000)) THEN CfgOk:=FALSE; END_IF;
 END_FOR;
 CfgCheck:=CONCAT('{"gatewayId":"NG-HUB-2152-01","version":',TO_STRING(CfgVal[1],'{0:d}'),',"profile":"sim02","run":',TO_STRING(CfgVal[2],'{0:d}'));
 CfgCheck:=CONCAT(CfgCheck,',"production":',TO_STRING(CfgVal[3],'{0:d}'),',"alarm":',TO_STRING(CfgVal[4],'{0:d}'),'}');
 IF CfgOk AND (CfgCheck=CfgIn) AND (LEN(CfgCheck)=TO_INT(ScInfo.udiLength)) AND (CfgVal[1]>CfgVersion) THEN
  CfgVersion:=CfgVal[1]; RunMs:=CfgVal[2]; ProductionMs:=CfgVal[3]; AlarmMs:=CfgVal[4];
  FOR CfgI:=1 TO 30 DO ScDue[CfgI]:=0; END_FOR;
  CfgNext:=0;
 ELSE CfgRejected:=CfgRejected+1;
 END_IF;
END_IF;
  IF ScMessage AND ScWaiting AND (ScRxTopic=ScFilter) AND NOT ScInfo.xRetained AND (ScInfo.udiLength<UDINT#512) THEN
   ScDecode(REQ:=FALSE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=TO_INT(ScInfo.udiLength),BUFFER:=ScRx,DST:=ScAck);
   ScDecode(REQ:=TRUE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=TO_INT(ScInfo.udiLength),BUFFER:=ScRx,DST:=ScAck);
   ScExpected:=CONCAT('{"gatewayId":"NG-HUB-2152-01","ruleId":"',ScRule,'","path":"',ScPath,'","generation":"sim02","offset":');
   ScExpected:=CONCAT(ScExpected,TO_STRING(ScOffset,'{0:d}'),',"nextOffset":',TO_STRING(ScEnd,'{0:d}'),',"status":"STORED"}');
   IF ScDecode.Done AND (ScAck=ScExpected) AND (LEN(ScExpected)=TO_INT(ScInfo.udiLength)) AND (ScEnd>ScOffset) THEN
    CpSave:=TRUE; ScWaiting:=FALSE; ScAcked:=ScAcked+1;
   END_IF;
  END_IF;
 ELSIF NOT ScReceive.xBusy THEN ScPoll:=NOT ScPoll; END_IF;
 IF ScReceive.xError OR ScClient.xError THEN ScNet:=900; END_IF;
END_IF;
ScOpen(Execute:=ScStage=10,Name:=ScPath);
ScSeek(Execute:=ScStage=20,Handle:=ScHandle,Position:=ScPos,Mode:=ScMode);
ScTell(Execute:=(ScStage=15) OR (ScStage=25) OR (ScStage=40),Handle:=ScHandle);
ScRead(Execute:=ScStage=30,Handle:=ScHandle,MaxLength:=ScWant,Buffer:=ScBytes);
ScClose(Execute:=ScStage=50,Handle:=ScHandle);
CASE ScStage OF
0:
 IF NOT ScWaiting AND FileTurnGranted AND NOT Store.FileTurnBusy AND LogActive AND (ScCount>0) AND (LogNow>=ScNext) THEN
  IF CpSave THEN ScBusy:=TRUE; ScStage:=201;
  ELSE
   ScIndex:=ScIndex+1; IF ScIndex>ScCount THEN ScIndex:=1; END_IF;
   ScPath:=ScPaths[ScIndex]; ScRule:=ScRules[ScIndex]; ScOffset:=ScOffsets[ScIndex];
   GlRoot:='/opt/plcnext/custom/';
   GlOk:=FALSE;
   IF (FIND(ScPath,GlRoot)=1) AND (LEN(ScPath)>LEN(GlRoot)) AND (LEN(ScPath)<=70) THEN
    GlBase:=MID(ScPath,LEN(ScPath)-LEN(GlRoot),LEN(GlRoot)+1);
    GlFull:=CONCAT(GlRoot,GlBase);
    GlOk:=(GlFull=ScPaths[ScIndex]) AND (FIND(GlBase,'/')=0) AND (FIND(GlBase,'..')=0) AND (FIND(GlBase,'Sim02')=1);
   END_IF;
   GlPat:='Sim02Run.log';
   IF ScRule='production' THEN GlPat:='Sim02Production-*.log'; END_IF;
   IF ScRule='alarm' THEN GlPat:='Sim02Alarm-?*.log'; END_IF;
   IF GlOk AND (LEN(GlPat)>0) AND (LEN(GlPat)<=80) AND (FIND(GlPat,'..')=0) THEN
    GlBits[0]:=TRUE;
    FOR GlJ:=1 TO LEN(GlBase) DO
     IF FIND('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-',MID(GlBase,1,GlJ))=0 THEN GlOk:=FALSE; END_IF;
     GlBits[GlJ]:=FALSE;
    END_FOR;
    FOR GlI:=1 TO LEN(GlPat) DO
     GlChar:=MID(GlPat,1,GlI);
     IF GlChar='*' THEN
      FOR GlJ:=1 TO LEN(GlBase) DO GlBits[GlJ]:=GlBits[GlJ] OR GlBits[GlJ-1]; END_FOR;
     ELSE
      IF FIND('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-?',GlChar)=0 THEN GlOk:=FALSE; END_IF;
      FOR GlJ:=LEN(GlBase) TO 1 BY -1 DO
       GlBits[GlJ]:=GlBits[GlJ-1] AND ((GlChar='?') OR (GlChar=MID(GlBase,1,GlJ)));
      END_FOR;
      GlBits[0]:=FALSE;
     END_IF;
    END_FOR;
    GlOk:=GlOk AND GlBits[LEN(GlBase)];
   ELSE GlOk:=FALSE; END_IF;
   IF GlOk THEN ScPath:=GlFull;
    IF ScRule='run' THEN GlRun:=TRUE; END_IF;
    IF ScRule='production' THEN GlProd:=TRUE; END_IF;
    IF ScRule='alarm' THEN GlAlarm:=TRUE; END_IF;
   END_IF;
   CpPath:=CONCAT(ScPath,'.sim02.ack');
   ScPeriod:=0;
   IF ScRule='run' THEN ScPeriod:=RunMs;
   ELSIF ScRule='production' THEN ScPeriod:=ProductionMs;
   ELSIF ScRule='alarm' THEN ScPeriod:=AlarmMs; END_IF;
   IF GlOk AND (ScPeriod>0) AND (LogNow>=ScDue[ScIndex]) THEN
    ScBusy:=TRUE; ScGot:=0;
    IF NOT CpLoaded[ScIndex] THEN ScStage:=201;
    ELSE ScStage:=10; ScDue[ScIndex]:=LogNow+TO_ULINT(ScPeriod); ScPolls[ScIndex]:=ScPolls[ScIndex]+1; END_IF;
   END_IF;
  END_IF;
 END_IF;
10: IF ScOpen.Error THEN ScFault:=10; ScStage:=99; ScBusy:=FALSE;
 ELSIF ScOpen.Done THEN ScHandle:=ScOpen.Handle; ScMode:=2; ScPos:=0; ScStage:=20; END_IF;
20: IF ScSeek.Error THEN ScFault:=20; ScStage:=50;
 ELSIF ScSeek.Done THEN IF ScMode=2 THEN ScStage:=15; ELSE ScStage:=25; END_IF; END_IF;
15: IF ScTell.Error THEN ScFault:=15; ScStage:=50;
 ELSIF ScTell.Done THEN ScSize:=ScTell.Position; ScWant:=MIN(DINT#192,ScSize-ScOffset);
 IF ScWant<0 THEN ScFault:=16; ScStage:=50;
 ELSIF ScWant=0 THEN ScStage:=50;
 ELSE ScPos:=ScOffset; ScMode:=0; ScStage:=20; END_IF; END_IF;
25: IF ScTell.Error THEN ScFault:=25; ScStage:=50;
 ELSIF ScTell.Done THEN IF ScTell.Position=ScOffset THEN ScStage:=30; ELSE ScFault:=26; ScStage:=50; END_IF; END_IF;
30: IF ScRead.Error THEN ScFault:=30; ScStage:=50;
 ELSIF ScRead.Done THEN ScGot:=TO_INT(ScRead.LengthRead); ScStage:=40; END_IF;
40: IF ScTell.Error THEN ScFault:=40; ScStage:=50;
 ELSIF ScTell.Done THEN ScEnd:=ScTell.Position;
 IF (ScEnd<>ScOffset+ScGot) OR (ScGot<1) OR (ScGot>192) THEN ScFault:=41; END_IF; ScStage:=50; END_IF;
50: IF ScClose.Error THEN ScFault:=50; ScStage:=99;
 ELSIF ScClose.Done THEN ScBusy:=FALSE;
 IF ScFault<>0 THEN ScStage:=99; ELSIF ScGot=0 THEN ScStage:=0; ELSE
 ScLastByte:=ScBytes[ScGot]; ScStage:=60; ScB64:=''; ScI:=1;
 ScTable:='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
 END_IF; END_IF;
60:
 FOR ScK:=1 TO 8 DO
 IF ScI<=ScGot THEN
 ScA:=TO_INT(ScBytes[ScI]); ScB:=0; ScC:=0;
 IF ScI+1<=ScGot THEN ScB:=TO_INT(ScBytes[ScI+1]); END_IF;
 IF ScI+2<=ScGot THEN ScC:=TO_INT(ScBytes[ScI+2]); END_IF;
 ScB64:=CONCAT(ScB64,MID(ScTable,1,1+ScA/4),MID(ScTable,1,1+(ScA MOD 4)*16+ScB/16));
 IF ScI+1<=ScGot THEN ScB64:=CONCAT(ScB64,MID(ScTable,1,1+(ScB MOD 16)*4+ScC/64)); ELSE ScB64:=CONCAT(ScB64,'='); END_IF;
 IF ScI+2<=ScGot THEN ScB64:=CONCAT(ScB64,MID(ScTable,1,1+ScC MOD 64)); ELSE ScB64:=CONCAT(ScB64,'='); END_IF;
 ScI:=ScI+3;
 END_IF;
 END_FOR;
 IF ScI>ScGot THEN
 ScPayload:=CONCAT('{"gatewayId":"NG-HUB-2152-01","generation":"sim02","ruleId":"',ScRule,'","path":"',ScPath,'","offset":',TO_STRING(ScOffset,'{0:d}'));
 ScPayload:=CONCAT(ScPayload,',"nextOffset":',TO_STRING(ScEnd,'{0:d}'),',"dataBase64":"',ScB64,'"}');
 ScLen:=TO_UDINT(LEN(ScPayload)); ScStage:=70;
 END_IF;
70:
 ScEncode(REQ:=FALSE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=LEN(ScPayload),SRC:=ScPayload,BUFFER:=ScTx);
 ScEncode(REQ:=TRUE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=LEN(ScPayload),SRC:=ScPayload,BUFFER:=ScTx);
 IF ScEncode.Done THEN ScWaiting:=TRUE; ScRetry:=0; ScStage:=0; ELSE ScFault:=70; ScStage:=99; END_IF;
END_CASE;

(* Append-only 8-byte checkpoint per closed writer file and generation. *)
CpOpen(Execute:=ScStage=201,Name:=CpPath);
CpSeek(Execute:=(ScStage=202) OR (ScStage=204),Handle:=CpHandle,Position:=CpPos,Mode:=CpMode);
CpTell(Execute:=ScStage=203,Handle:=CpHandle);
CpRead(Execute:=ScStage=205,Handle:=CpHandle,MaxLength:=INT#8,Buffer:=CpBytes);
CpWrite(Execute:=ScStage=206,Handle:=CpHandle,Length:=INT#8,Buffer:=CpBytes);
CpClose(Execute:=ScStage=207,Handle:=CpHandle);
CASE ScStage OF
201: IF CpOpen.Error THEN ScFault:=201; ScStage:=99; ScBusy:=FALSE;
 ELSIF CpOpen.Done THEN CpHandle:=CpOpen.Handle; CpPos:=0; CpMode:=2; ScStage:=202; END_IF;
202: IF CpSeek.Error THEN ScFault:=202; ScStage:=207;
 ELSIF CpSeek.Done THEN ScStage:=203; END_IF;
203: IF CpTell.Error THEN ScFault:=203; ScStage:=207;
 ELSIF CpTell.Done THEN
  CpSize:=CpTell.Position;
  IF (CpSize<0) OR (CpSize MOD 8<>0) OR (CpSize>=1048576) THEN ScFault:=208; ScStage:=207;
  ELSIF CpSave THEN
   CpBytes[1]:=BYTE#82; CpBytes[2]:=BYTE#2;
   CpBytes[3]:=TO_BYTE(ScEnd MOD 256); CpBytes[4]:=TO_BYTE((ScEnd/256) MOD 256); CpBytes[5]:=TO_BYTE(ScEnd/65536);
   FOR CpI:=3 TO 5 DO CpBytes[CpI+3]:=NOT CpBytes[CpI]; END_FOR;
   ScStage:=206;
  ELSIF CpSize=0 THEN CpValue:=0; ScStage:=207;
  ELSE CpPos:=CpSize-8; CpMode:=0; ScStage:=204; END_IF;
 END_IF;
204: IF CpSeek.Error THEN ScFault:=204; ScStage:=207;
 ELSIF CpSeek.Done THEN ScStage:=205; END_IF;
205: IF CpRead.Error THEN ScFault:=205; ScStage:=207;
 ELSIF CpRead.Done THEN
  IF (CpRead.LengthRead<>8) OR (CpBytes[1]<>BYTE#82) OR (CpBytes[2]<>BYTE#2) THEN ScFault:=209; END_IF;
  FOR CpI:=3 TO 5 DO IF CpBytes[CpI+3]<>(NOT CpBytes[CpI]) THEN ScFault:=210; END_IF; END_FOR;
  CpValue:=TO_DINT(CpBytes[3])+TO_DINT(CpBytes[4])*DINT#256+TO_DINT(CpBytes[5])*DINT#65536;
  ScStage:=207;
 END_IF;
206: IF CpWrite.Error THEN ScFault:=206; ScStage:=207;
 ELSIF CpWrite.Done THEN IF CpWrite.LengthWritten<>8 THEN ScFault:=211; END_IF; ScStage:=207; END_IF;
207: IF CpClose.Error THEN ScFault:=207; ScStage:=99;
 ELSIF CpClose.Done THEN
  ScBusy:=FALSE;
  IF ScFault<>0 THEN ScStage:=99;
  ELSE
   IF CpSave THEN ScOffsets[ScIndex]:=ScEnd; CpSave:=FALSE; CpCommits:=CpCommits+1;
   ELSE ScOffsets[ScIndex]:=CpValue; CpLoaded[ScIndex]:=TRUE;
    IF CpValue>0 THEN CpRestored:=CpRestored+1; CpRecovered[ScIndex]:=CpValue; END_IF;
   END_IF;
   ScStage:=0;
  END_IF;
 END_IF;
END_CASE;

END_IF;
MinuteActive:=Enable AND Ready AND MinuteEnable AND NOT StartupFault
 AND (Bootstrap.GatewayId='NG-HUB-2152-01') AND (Bootstrap.GatewayId=LatchedBootstrap.GatewayId)
 AND (Bootstrap.BrokerUri=LatchedBootstrap.BrokerUri);
IF NOT MinuteReady THEN MinuteRelease:=FALSE; MinuteLatch:=FALSE; END_IF;
MinuteCapability:='DISABLED';
IF MinuteActive THEN MinuteCapability:='minute01'; END_IF;
IF MinuteActive OR (MhStage<>0) THEN
MhClient(EN:=(MhNet>0) AND (MhNet<900),strServerUri:=MhServer,strClientId:=MhId,strPersistDir:='',diMaxBufferedMessages:=DINT#0,ENO=>MhReady);
MhClient.Connect(MhNet=10,MhUser,MhPass,MhOptions,MhConnect);
MhClient.StartConsuming(MhNet=20,MhConsume);
MhClient.Subscribe(MhNet=30,MhSub,DINT#1,MhSubscribe);
MhClient.Publish(MhNet=110,MhTopic,MhTx,MhLen,DINT#1,FALSE,MhPublish);
MhMessage:=MhClient.TryConsumeMessage(MhPoll,MhRxTopic,MhRx,MhInfo,MhReceive);
CASE MhNet OF
0:
 MhServer:=Bootstrap.BrokerUri; MhId:='NG-HUB-2152-01-minute01';
 MhTopic:='ng/NG-HUB-2152-01/log'; MhFilter:=CONCAT(MhTopic,'/ack');
 MhOptions.diConnectTimeout:=5; MhOptions.diKeepAliveInterval:=20;
 MhOptions.xCleanSession:=TRUE; MhOptions.diMqttVersion:=4; MhOptions.diMaxInflight:=4;
 MhNet:=5; MhTimeout:=LogNow+ULINT#20000;
5: IF MhReady THEN MhNet:=10; END_IF;
10: MhNet:=11;
11: IF MhConnect.xDone THEN MhNet:=20; ELSIF MhConnect.xError THEN MhNet:=900; END_IF;
20: MhNet:=21;
21: IF MhConsume.xDone THEN MhSub:=MhFilter; MhNet:=30; ELSIF MhConsume.xError THEN MhNet:=900; END_IF;
29: MhNet:=30;
30: MhNet:=31;
31: IF MhSubscribe.xDone THEN MhNet:=100; ELSIF MhSubscribe.xError THEN MhNet:=900; END_IF;
100: IF MhWaiting AND (LogNow>=MhRetry) THEN MhNet:=110; MhTimeout:=LogNow+ULINT#10000; END_IF;
110: MhNet:=111; MhSent:=MhSent+1;
111: IF MhPublish.xDone THEN MhNet:=100; MhRetry:=LogNow+ULINT#5000;
 ELSIF MhPublish.xError THEN MhNet:=900; END_IF;
900: MhPoll:=FALSE; MhTimeout:=LogNow+ULINT#3000; MhNet:=901;
901: IF NOT MhReady AND NOT MhClient.xBusy AND (LogNow>=MhTimeout) THEN MhNet:=0; END_IF;
END_CASE;
IF (MhNet>0) AND (MhNet<900) AND (MhNet<>100) AND (LogNow>MhTimeout) THEN MhNet:=900; END_IF;
IF (MhNet>=100) AND (MhNet<900) THEN
 IF MhReceive.xDone THEN
  MhPoll:=FALSE;
  IF MhMessage AND MhWaiting AND (MhRxTopic=MhFilter) AND NOT MhInfo.xRetained AND (MhInfo.udiLength<UDINT#512) THEN
   MhDecode(REQ:=FALSE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=TO_INT(MhInfo.udiLength),BUFFER:=MhRx,DST:=MhAck);
   MhDecode(REQ:=TRUE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=TO_INT(MhInfo.udiLength),BUFFER:=MhRx,DST:=MhAck);
   MhExpected:=CONCAT('{"gatewayId":"NG-HUB-2152-01","ruleId":"',MhRule,'","path":"',MhPath,'","generation":"minute01","offset":');
   MhExpected:=CONCAT(MhExpected,TO_STRING(MhOffset,'{0:d}'),',"nextOffset":',TO_STRING(MhEnd,'{0:d}'),',"status":"STORED"}');
   IF MhDecode.Done AND (MhAck=MhExpected) AND (LEN(MhExpected)=TO_INT(MhInfo.udiLength)) AND (MhEnd>MhOffset) THEN
    MhOffsets[MhIndex]:=MhEnd; MhStage:=0; MhWaiting:=FALSE; MhAcked:=MhAcked+1;
   END_IF;
  END_IF;
 ELSIF NOT MhReceive.xBusy THEN MhPoll:=NOT MhPoll; END_IF;
 IF MhReceive.xError OR MhClient.xError THEN MhNet:=900; END_IF;
END_IF;

MhSeek(Execute:=MhStage=20,Handle:=MhHandle,Position:=MhOffset,Mode:=INT#0);
MhRead(Execute:=MhStage=30,Handle:=MhHandle,MaxLength:=MhWant,Buffer:=MhBytes);
MhTell(Execute:=MhStage=40,Handle:=MhHandle);

IF MinuteReady AND NOT MinuteLatch AND ((MhStage=80) OR (MhStage=99)) THEN
 MinuteRelease:=TRUE; MhFault:=81;
END_IF;
CASE MhStage OF
0:

 IF MinuteReady AND NOT MinuteLatch AND MinuteActive THEN
  MinuteLatch:=TRUE;
  MhPath:=MinutePath; MhRule:='minute';
  MhHandle:=MinuteHandle; MhOffset:=MinuteStart; MhWant:=MinuteLength;
  MinuteKey:=MID(MhPath,13,26);
  MinuteValid:=(LEN(MinuteKey)=13) AND (MhPath=CONCAT('/opt/plcnext/custom/test_',MinuteKey,'.log'));
  FOR MhJ:=1 TO LEN(MinuteKey) DO
   MinuteChar:=MID(MinuteKey,1,MhJ);
   IF MhJ=9 THEN MinuteValid:=MinuteValid AND (MinuteChar='_');
   ELSE MinuteValid:=MinuteValid AND (FIND('0123456789',MinuteChar)>0); END_IF;
  END_FOR;
  MhIndex:=0;
  FOR MhJ:=1 TO MhCount DO
   IF MhPaths[MhJ]=MhPath THEN MhIndex:=MhJ; END_IF;
  END_FOR;
  IF MinuteValid AND (MhIndex=0) AND (MhCount<30) AND (MhOffset=0) THEN
   MhCount:=MhCount+1; MhIndex:=MhCount; MhPaths[MhIndex]:=MhPath;
  END_IF;
  IF NOT MinuteValid OR (MhIndex=0) OR (MhWant<1) OR (MhWant>160) THEN
   MhFault:=1; MinuteRelease:=TRUE; MhStage:=99;
  ELSIF MhOffset<>MhOffsets[MhIndex] THEN
   MhFault:=2; MinuteRelease:=TRUE; MhStage:=99;
  ELSE
   MinuteDeadline:=LogNow+ULINT#6500;
   IF MinuteHoldTail THEN MhStage:=10; ELSE MhStage:=20; END_IF;
  END_IF;
 END_IF;
10:
 IF MinuteCurrentKey<>MinuteKey THEN
  MinuteTails:=MinuteTails+1; MinuteTailKey:=MinuteKey; MhStage:=20;
 ELSIF LogNow>MinuteDeadline THEN MinuteRelease:=TRUE; MhFault:=11; MhStage:=99; END_IF;
20:
 IF MhSeek.Error THEN MinuteRelease:=TRUE; MhFault:=20; MhStage:=99;
 ELSIF MhSeek.Done THEN MhStage:=30; END_IF;
30:
 IF MhRead.Error THEN MinuteRelease:=TRUE; MhFault:=30; MhStage:=99;
 ELSIF MhRead.Done THEN MhGot:=TO_INT(MhRead.LengthRead); MhStage:=40; END_IF;
40:
 IF MhTell.Error THEN MinuteRelease:=TRUE; MhFault:=40; MhStage:=99;
 ELSIF MhTell.Done THEN
  MinuteRelease:=TRUE; MhEnd:=MhTell.Position;
  IF (MhGot<>MhWant) OR (MhEnd<>MhOffset+MhGot) THEN MhFault:=41; MhStage:=99;
  ELSE MinuteReads:=MinuteReads+1; MhStage:=60; MhB64:=''; MhI:=1;
   MhTable:='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  END_IF;
 END_IF;
60:
 FOR MhK:=1 TO 8 DO
 IF MhI<=MhGot THEN
 MhA:=TO_INT(MhBytes[MhI]); MhB:=0; MhC:=0;
 IF MhI+1<=MhGot THEN MhB:=TO_INT(MhBytes[MhI+1]); END_IF;
 IF MhI+2<=MhGot THEN MhC:=TO_INT(MhBytes[MhI+2]); END_IF;
 MhB64:=CONCAT(MhB64,MID(MhTable,1,1+MhA/4),MID(MhTable,1,1+(MhA MOD 4)*16+MhB/16));
 IF MhI+1<=MhGot THEN MhB64:=CONCAT(MhB64,MID(MhTable,1,1+(MhB MOD 16)*4+MhC/64)); ELSE MhB64:=CONCAT(MhB64,'='); END_IF;
 IF MhI+2<=MhGot THEN MhB64:=CONCAT(MhB64,MID(MhTable,1,1+MhC MOD 64)); ELSE MhB64:=CONCAT(MhB64,'='); END_IF;
 MhI:=MhI+3;
 END_IF;
 END_FOR;
 IF MhI>MhGot THEN
 MhPayload:=CONCAT('{"gatewayId":"NG-HUB-2152-01","generation":"minute01","ruleId":"',MhRule,'","path":"',MhPath,'","offset":',TO_STRING(MhOffset,'{0:d}'));
 MhPayload:=CONCAT(MhPayload,',"nextOffset":',TO_STRING(MhEnd,'{0:d}'),',"dataBase64":"',MhB64,'"}');
 MhLen:=TO_UDINT(LEN(MhPayload)); MhStage:=70;
 END_IF;
70:
 MhEncode(REQ:=FALSE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=LEN(MhPayload),SRC:=MhPayload,BUFFER:=MhTx);
 MhEncode(REQ:=TRUE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=LEN(MhPayload),SRC:=MhPayload,BUFFER:=MhTx);
 IF MhEncode.Done THEN MhWaiting:=TRUE; MhRetry:=0; MhStage:=80; ELSE MhFault:=70; MhStage:=99; END_IF;
END_CASE;

ELSIF MinuteReady THEN MinuteRelease:=TRUE;
END_IF;
MinuteFault:=MhFault; MinuteStored:=MhAcked;
MinuteProgress:=CONCAT(MinuteCapability,' read=',TO_STRING(MinuteReads,'{0:d}'),' tail=',TO_STRING(MinuteTails,'{0:d}'));
MinuteProgress:=CONCAT(MinuteProgress,' stored=',TO_STRING(MhAcked,'{0:d}'),' fault=',TO_STRING(MhFault,'{0:d}'));
LogFileBusy:=ScBusy;
FileTurnBusy:=Store.FileTurnBusy OR LogFileBusy;
LogRules:=CONCAT(LogCapability,' v',TO_STRING(CfgVersion,'{0:d}'),' run=',TO_STRING(RunMs,'{0:d}'));
LogRules:=CONCAT(LogRules,' production=',TO_STRING(ProductionMs,'{0:d}'),' alarm=',TO_STRING(AlarmMs,'{0:d}'));
LogProgress:=CONCAT('files=',TO_STRING(ScCount,'{0:d}'),' stored=',TO_STRING(ScAcked,'{0:d}'),' cp=',TO_STRING(CpCommits,'{0:d}'));
LogProgress:=CONCAT(LogProgress,' fault=',TO_STRING(ScFault,'{0:d}'));

StoreFinishing:=Store.Done OR (Store.Error AND (SaveReason<>0));
FileBusy:=Store.Busy;
StorageFault:=Store.Error;
IF PendingCommandId<>0 THEN
    IF Store.Done THEN
        CommandAckId:=PendingCommandId; PendingCommandId:=0; CommandResult:='APPLIED';
    ELSIF Store.Error THEN
        CommandAckId:=PendingCommandId; PendingCommandId:=0; CommandResult:='STORAGE_ERROR';
    END_IF;
END_IF;
Save := FALSE;
(* Pure startup assertions reuse the existing parser document/byte buffer.
   They finish before identity persistence, acquisition or MQTT is enabled. *)
TimeChecks(Doc:=Doc,Bytes:=Rx);
IF NOT TimeChecks.Done THEN SnapshotDrainValid:=FALSE; SnapshotValid:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotRestartLossUnknown:=TRUE;
SnapshotBootAccountingComplete:=FALSE;
VerifiedUtcMs:=ULINT#0;
HasHubBaseline:=FALSE;
TelemetryAllowed:=FALSE;
StoreNeedsMigration:=FALSE;
SyncAgeMs:=ULINT#0;
SnapshotValid:=FALSE;
SnapshotBootId:=''; SnapshotActiveVersion:=0;
SnapshotDeviceCount:=0; SnapshotPointCount:=0;
SnapshotSourceSweepEnabled:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotStoredVersion:=0; SnapshotStoredMessageId:=''; SnapshotStoredEnabled:=FALSE;
RETURN; END_IF;
IF (TimeChecks.FailedChecks<>0) OR (TimeChecks.WireFailed<>0) THEN
    StartupFault:=TRUE; StateText:='TIME ASSERTIONS FAILED: no gateway traffic started.'; SnapshotDrainValid:=FALSE; SnapshotValid:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotRestartLossUnknown:=TRUE;
SnapshotBootAccountingComplete:=FALSE;
VerifiedUtcMs:=ULINT#0;
HasHubBaseline:=FALSE;
TelemetryAllowed:=FALSE;
StoreNeedsMigration:=FALSE;
SyncAgeMs:=ULINT#0;
SnapshotValid:=FALSE;
SnapshotBootId:=''; SnapshotActiveVersion:=0;
SnapshotDeviceCount:=0; SnapshotPointCount:=0;
SnapshotSourceSweepEnabled:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotStoredVersion:=0; SnapshotStoredMessageId:=''; SnapshotStoredEnabled:=FALSE;
RETURN;
END_IF;
IF Store.Ready AND NOT Initialized THEN
    IF ExistingOnly AND (Store.Error OR (Store.Active.Generation=0)
        OR (Store.Active.Config.Version<MinimumVersion)
        OR (Store.Active.Bootstrap.GatewayId<>LatchedBootstrap.GatewayId)
        OR (Store.Active.Bootstrap.BrokerUri<>LatchedBootstrap.BrokerUri)) THEN
        StartupFault:=TRUE; StateText:='EXISTING_CONFIG_NOT_VERIFIED'; SnapshotDrainValid:=FALSE; SnapshotValid:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotRestartLossUnknown:=TRUE;
SnapshotBootAccountingComplete:=FALSE;
VerifiedUtcMs:=ULINT#0;
HasHubBaseline:=FALSE;
TelemetryAllowed:=FALSE;
StoreNeedsMigration:=FALSE;
SyncAgeMs:=ULINT#0;
SnapshotValid:=FALSE;
SnapshotBootId:=''; SnapshotActiveVersion:=0;
SnapshotDeviceCount:=0; SnapshotPointCount:=0;
SnapshotSourceSweepEnabled:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotStoredVersion:=0; SnapshotStoredMessageId:=''; SnapshotStoredEnabled:=FALSE;
RETURN;
    END_IF;
    Durable:=Store.Active; Active:=Durable.Config; Bootstrap:=Durable.Bootstrap;
    IF Bootstrap.GatewayId='' THEN
        Bootstrap:=LatchedBootstrap;
        Active.batchIntervalMs:=1000; Active.maxBatchPoints:=32; Durable.Managed:=TRUE;
    END_IF;

    IF Bootstrap.GatewayId<>LatchedBootstrap.GatewayId THEN
        StartupFault:=TRUE; StateText:='STORAGE_IDENTITY_MISMATCH'; SnapshotDrainValid:=FALSE; SnapshotValid:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotRestartLossUnknown:=TRUE;
SnapshotBootAccountingComplete:=FALSE;
VerifiedUtcMs:=ULINT#0;
HasHubBaseline:=FALSE;
TelemetryAllowed:=FALSE;
StoreNeedsMigration:=FALSE;
SyncAgeMs:=ULINT#0;
SnapshotValid:=FALSE;
SnapshotBootId:=''; SnapshotActiveVersion:=0;
SnapshotDeviceCount:=0; SnapshotPointCount:=0;
SnapshotSourceSweepEnabled:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotStoredVersion:=0; SnapshotStoredMessageId:=''; SnapshotStoredEnabled:=FALSE;
RETURN;
    END_IF;
    Bootstrap.ClientId:=Bootstrap.GatewayId;
    Prefix:=CONCAT('iot/v1/gateway/',Bootstrap.GatewayId,'/');
    StateText:='Persisting unique startup identity before MQTT...'; Initialized:=TRUE; StartupStage:=1;
END_IF;
IF NOT Initialized THEN SnapshotDrainValid:=FALSE; SnapshotValid:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotRestartLossUnknown:=TRUE;
SnapshotBootAccountingComplete:=FALSE;
VerifiedUtcMs:=ULINT#0;
HasHubBaseline:=FALSE;
TelemetryAllowed:=FALSE;
StoreNeedsMigration:=FALSE;
SyncAgeMs:=ULINT#0;
SnapshotValid:=FALSE;
SnapshotBootId:=''; SnapshotActiveVersion:=0;
SnapshotDeviceCount:=0; SnapshotPointCount:=0;
SnapshotSourceSweepEnabled:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotStoredVersion:=0; SnapshotStoredMessageId:=''; SnapshotStoredEnabled:=FALSE;
RETURN; END_IF;
// Resources are sampled by the independent IDeviceStatusService test recorder.
IF Resources.Changed THEN ResourcesPending := TRUE; END_IF;
IF Store.Done THEN
    CaptureCompare(A:=Active,B:=Store.Active.Config);
    CaptureConfigChanged:=NOT CaptureCompare.Equal OR (Bootstrap.GatewayId<>Store.Active.Bootstrap.GatewayId);
    Durable := Store.Active; Active := Durable.Config; Bootstrap := Durable.Bootstrap;
    IF ReservedCaptureSlot>0 THEN
        IF ReservedCaptureSlot<>CaptureBuffer.ActiveSlot THEN
            CaptureBuffer.ActiveSlot:=ReservedCaptureSlot;
            IF CaptureBuffer.SamplingGeneration>=ULINT#9007199254740991 THEN CaptureBuffer.CaptureStopped:=TRUE;
            ELSE CaptureBuffer.SamplingGeneration:=CaptureBuffer.SamplingGeneration+1; END_IF;
        END_IF;
        CaptureBuffer.Configs[ReservedCaptureSlot].Reserved:=FALSE; ReservedCaptureSlot:=0;
    END_IF;
    IF (SaveReason = 1) OR (SaveReason = 2) THEN
        ResetMeters := CaptureConfigChanged;
        BatchSweep := FALSE;
        IF CaptureConfigChanged THEN FOR p := 1 TO 320 DO Samples[p] := EmptySample; END_FOR; END_IF;
        StateText := 'APPLIED: configuration saved and activated.'; ConfigResult := StateText;
        HeartbeatPending:=TRUE;
        IF SaveReason = 1 THEN Result := 'APPLIED'; ErrorCode := ''; RxStage := 90; END_IF;
        GetPending := TRUE;
    ELSIF SaveReason = 3 THEN
        IF IdentityChanged THEN
            Initialized:=FALSE; StartupReady:=FALSE; StartupStage:=0; ResetMeters:=TRUE;
            RxStage:=0; AckPending:=FALSE; TxActive:=FALSE; TxKind:=0; TxBatchId:=''; TxBatchGeneration:=0;
            GetPending:=TRUE; HeartbeatPending:=FALSE; StatusPending:=FALSE; DeviceEventPending:=FALSE; ResourcesPending:=FALSE;
            LastGet:=0; LastHeartbeat:=0; LastBatch:=0; TimeBootSeen:='';
            QueueCount:=0; Head:=1; Tail:=1; Sequence:=0; SessionSeen:=0; BatchSweep:=FALSE;
            FOR q:=1 TO 16 DO Outbox[q]:=EmptyPacket; END_FOR;
            FOR p:=1 TO 320 DO Samples[p]:=EmptySample; END_FOR;
            (* Reset volatile capture pipeline in-place (zero extra RAM) so no old-identity
               records, batches or config dictionary slots survive across a GatewayId change. *)
            CaptureBuffer.ActiveSlot:=0; CaptureBuffer.Head:=1; CaptureBuffer.Tail:=1; CaptureBuffer.IngressCount:=0;
            CaptureBuffer.QueueHead[1]:=0; CaptureBuffer.QueueHead[2]:=0; CaptureBuffer.QueueTail[1]:=0; CaptureBuffer.QueueTail[2]:=0;
            CaptureBuffer.FreeHead:=0; CaptureBuffer.HighSlot:=0; CaptureBuffer.OwnedCount:=0;
            CaptureBuffer.Watermark:=0; CaptureBuffer.LastAdmittedSeq:=0; CaptureBuffer.GateWasOpen:=FALSE;
            CaptureBuffer.PreferMaterialize:=1; CaptureBuffer.PreferSend:=1; CaptureBuffer.NextSendAt:=0;
            CaptureBuffer.SourceSweepGeneration:=0; CaptureBuffer.SourceSweepEnabled:=FALSE; CaptureBuffer.StaleCheckAt:=0;
            CaptureBuffer.SamplingGeneration:=CaptureBuffer.SamplingGeneration+1; CaptureBuffer.NextSampleSeq:=0;
            CaptureBuffer.CaptureStopped:=FALSE; CaptureBuffer.DeadRetainedEvents:=0; CaptureBuffer.UncertainRetainedEvents:=0;
            CaptureBuffer.TerminalIndex:=0;
            CaptureBuffer.AuditWriteSeq:=0; CaptureBuffer.AuditReadSeq:=0; CaptureBuffer.AuditAckSeq:=0; CaptureBuffer.AuditAckBootId:=''; CaptureBuffer.AuditDropped:=0;
            CaptureBuffer.AssociationWriteSeq:=0; CaptureBuffer.AssociationReadSeq:=0; CaptureBuffer.AssociationAckSeq:=0; CaptureBuffer.AssociationAckBootId:=''; CaptureBuffer.AssociationDropped:=0;
            FOR i:=1 TO 4 DO
                CaptureBuffer.Configs[i].References:=0; CaptureBuffer.Configs[i].Reserved:=FALSE;
                CaptureBuffer.Configs[i].Generation:=0; CaptureBuffer.Configs[i].GatewayId:=''; CaptureBuffer.Configs[i].CaptureBootId:='';
            END_FOR;
            FOR q:=1 TO 16 DO
                CaptureBuffer.BatchOwners[q].State:=0; CaptureBuffer.BatchOwners[q].Count:=0;
                CaptureBuffer.BatchOwners[q].OrderSeq:=0; CaptureBuffer.BatchOwners[q].ConfigSlot:=0;
            END_FOR;
            FOR i:=1 TO 64 DO
                CaptureBuffer.TerminalOwners[i].Count:=0; CaptureBuffer.TerminalOwners[i].MessageId:=''; CaptureBuffer.TombstoneIds[i]:='';
            END_FOR;
            FOR p:=1 TO 320 DO
                CaptureBuffer.SourceStaleDue[p]:=0;
                CaptureBuffer.Cursors[p].Enabled:=FALSE; CaptureBuffer.Cursors[p].Generation:=0;
                CaptureBuffer.Cursors[p].HasPhysical:=FALSE; CaptureBuffer.Cursors[p].HasPhysicalUtc:=FALSE;
                CaptureBuffer.ReportCursors[p].SamplingGeneration:=0; CaptureBuffer.ReportCursors[p].HasBaseline:=FALSE;
            END_FOR;
            LatchedBootstrap:=Bootstrap; IdentityChanged:=FALSE;
            StateText:='Broker/mode saved; identity changes reset local baseline.';
        ELSE
            StateText:='Broker settings saved; configuration ownership is unchanged.';
        END_IF;
        Reconnect:=TRUE;
    ELSIF SaveReason = 6 THEN
        ResetMeters := CaptureConfigChanged; BatchSweep := FALSE;
        IF CaptureConfigChanged THEN FOR p := 1 TO 320 DO Samples[p] := EmptySample; END_FOR; END_IF;
        HeartbeatPending := TRUE; GetPending := TRUE;
        StateText := 'Management mode saved. Check the ownership guidance above.';
    ELSIF SaveReason = 7 THEN
        ResetMeters:=TRUE; RxStage:=0; AckPending:=FALSE; TxActive:=FALSE; TxKind:=0; TxBatchId:=''; TxBatchGeneration:=0;
        GetPending:=TRUE; HeartbeatPending:=TRUE; StatusPending:=FALSE; DeviceEventPending:=FALSE; ResourcesPending:=FALSE;
        LastGet:=0; LastHeartbeat:=0; LastBatch:=0;
        QueueCount:=0; Head:=1; Tail:=1; Sequence:=0; BatchSweep:=FALSE;
        FOR q:=1 TO 16 DO Outbox[q]:=EmptyPacket; END_FOR;
        FOR p:=1 TO 320 DO Samples[p]:=EmptySample; END_FOR;
        CaptureBuffer.ActiveSlot:=0; CaptureBuffer.Head:=1; CaptureBuffer.Tail:=1; CaptureBuffer.IngressCount:=0;
        CaptureBuffer.QueueHead[1]:=0; CaptureBuffer.QueueHead[2]:=0; CaptureBuffer.QueueTail[1]:=0; CaptureBuffer.QueueTail[2]:=0;
        CaptureBuffer.FreeHead:=0; CaptureBuffer.HighSlot:=0; CaptureBuffer.OwnedCount:=0;
        CaptureBuffer.Watermark:=0; CaptureBuffer.LastAdmittedSeq:=0; CaptureBuffer.GateWasOpen:=FALSE;
        CaptureBuffer.PreferMaterialize:=1; CaptureBuffer.PreferSend:=1; CaptureBuffer.NextSendAt:=0;
        CaptureBuffer.SourceSweepGeneration:=0; CaptureBuffer.SourceSweepEnabled:=FALSE; CaptureBuffer.StaleCheckAt:=0;
        CaptureBuffer.SamplingGeneration:=CaptureBuffer.SamplingGeneration+1; CaptureBuffer.NextSampleSeq:=0;
        CaptureBuffer.CaptureStopped:=FALSE; CaptureBuffer.DeadRetainedEvents:=0; CaptureBuffer.UncertainRetainedEvents:=0;
        CaptureBuffer.TerminalIndex:=0;
        CaptureBuffer.AuditWriteSeq:=0; CaptureBuffer.AuditReadSeq:=0; CaptureBuffer.AuditAckSeq:=0; CaptureBuffer.AuditAckBootId:=''; CaptureBuffer.AuditDropped:=0;
        CaptureBuffer.AssociationWriteSeq:=0; CaptureBuffer.AssociationReadSeq:=0; CaptureBuffer.AssociationAckSeq:=0; CaptureBuffer.AssociationAckBootId:=''; CaptureBuffer.AssociationDropped:=0;
        FOR i:=1 TO 4 DO
            CaptureBuffer.Configs[i].References:=0; CaptureBuffer.Configs[i].Reserved:=FALSE;
            CaptureBuffer.Configs[i].Generation:=0; CaptureBuffer.Configs[i].GatewayId:=''; CaptureBuffer.Configs[i].CaptureBootId:='';
        END_FOR;
        FOR q:=1 TO 16 DO
            CaptureBuffer.BatchOwners[q].State:=0; CaptureBuffer.BatchOwners[q].Count:=0;
            CaptureBuffer.BatchOwners[q].OrderSeq:=0; CaptureBuffer.BatchOwners[q].ConfigSlot:=0;
        END_FOR;
        FOR i:=1 TO 64 DO
            CaptureBuffer.TerminalOwners[i].Count:=0; CaptureBuffer.TerminalOwners[i].MessageId:=''; CaptureBuffer.TombstoneIds[i]:='';
        END_FOR;
        FOR p:=1 TO 320 DO
            CaptureBuffer.SourceStaleDue[p]:=0;
            CaptureBuffer.Cursors[p].Enabled:=FALSE; CaptureBuffer.Cursors[p].Generation:=0;
            CaptureBuffer.Cursors[p].HasPhysical:=FALSE; CaptureBuffer.Cursors[p].HasPhysicalUtc:=FALSE;
            CaptureBuffer.ReportCursors[p].SamplingGeneration:=0; CaptureBuffer.ReportCursors[p].HasBaseline:=FALSE;
        END_FOR;
        Reconnect:=TRUE;
        StateText:='Local configuration and version baseline cleared; requesting fresh config from Hub.';
    ELSIF SaveReason = 5 THEN
        BootId:=CONCAT('ng-',BootNamespace,'-',TO_STRING(Durable.BootCounter,'{0:d}'));
        SessionId:=BootId; StartupReady:=TRUE; StartupStage:=4; StateText:='Startup identity persisted; MQTT starting.';
    END_IF;
    SaveReason := 0;
ELSIF Store.Error AND (SaveReason <> 0) THEN
    IF ReservedCaptureSlot>0 THEN CaptureBuffer.Configs[ReservedCaptureSlot].Reserved:=FALSE; ReservedCaptureSlot:=0; END_IF;
    StateText := 'STORAGE_ERROR: active configuration unchanged.';
    IF SaveReason = 1 THEN Result := 'FAILED'; ErrorCode := 'STORAGE_ERROR'; RxStage := 90; END_IF;
    SaveReason := 0;
END_IF;
BootHash(Execute:=StartupStage=2,Length:=TO_UDINT(LEN(Bootstrap.GatewayId)),Buffer:=Tx);
IF NOT StartupReady THEN
    IF StartupStage=1 THEN
        CopyString(REQ:=FALSE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=LEN(Bootstrap.GatewayId),SRC:=Bootstrap.GatewayId,BUFFER:=Tx);
        CopyString(REQ:=TRUE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=LEN(Bootstrap.GatewayId),SRC:=Bootstrap.GatewayId,BUFFER:=Tx);
        IF CopyString.DONE THEN StartupStage:=2; END_IF;
    ELSIF (StartupStage=2) AND BootHash.Done THEN
        IF Durable.BootCounter>=ULINT#9007199254740990 THEN StateText:='BOOT COUNTER EXHAUSTED: maintenance required.';
        ELSE
            BootNamespace:=LEFT(BootHash.Digest,24); Pending:=Durable;
            Pending.Config:=Active; Pending.Bootstrap:=Bootstrap; Pending.BootCounter:=Durable.BootCounter+1;
            Save:=TRUE; SaveReason:=5; StartupStage:=3; FileBusy:=TRUE;
        END_IF;
    END_IF;
    Mqtt(Enable:=FALSE,Reconnect:=TRUE,NowMs:=NowMs,Bootstrap:=Bootstrap,BootId:=BootId,TxRequest:=FALSE,TxTopic:='',TxLength:=0,TxRetain:=FALSE,RxAccept:=FALSE,TxBuffer:=Tx,RxBuffer:=Rx);
    SnapshotDrainValid:=FALSE; SnapshotValid:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotRestartLossUnknown:=TRUE;
SnapshotBootAccountingComplete:=FALSE;
VerifiedUtcMs:=ULINT#0;
HasHubBaseline:=FALSE;
TelemetryAllowed:=FALSE;
StoreNeedsMigration:=FALSE;
SyncAgeMs:=ULINT#0;
SnapshotValid:=FALSE;
SnapshotBootId:=''; SnapshotActiveVersion:=0;
SnapshotDeviceCount:=0; SnapshotPointCount:=0;
SnapshotSourceSweepEnabled:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotStoredVersion:=0; SnapshotStoredMessageId:=''; SnapshotStoredEnabled:=FALSE;
RETURN;
END_IF;
TelemetryAllowed := NOT Durable.LocalChanges OR NOT Durable.HasHubBaseline;
HubActiveVersion := Active.Version; HubActiveMessageId := Active.MessageId;
IF Durable.LocalChanges AND Durable.HasHubBaseline THEN HubActiveVersion := 0; HubActiveMessageId := ''; END_IF;
IF Durable.Managed AND NOT Durable.HasHubBaseline AND Durable.LocalChanges THEN HubActiveVersion := 0; HubActiveMessageId := ''; TelemetryAllowed := FALSE; END_IF;
IF RxStage=30 THEN
    ProtocolConfig := Active;
    IF Durable.Managed AND NOT Durable.HasHubBaseline AND Durable.LocalChanges THEN ProtocolConfig := BlankConfig; END_IF;
END_IF;
IF Mqtt.SessionCount <> SessionSeen THEN
    SessionSeen := Mqtt.SessionCount; SessionId := CONCAT(BootId,'-',TO_STRING(SessionSeen, '{0:d}')); StatusPending := TRUE; GetPending := TRUE; LastHeartbeat := 0; HeartbeatPending:=TRUE;
    (* Retry deadlines and attempts survive reconnect; no burst/reset. *)
END_IF;
TimeReset:=TimeBootSeen<>BootId; TimeBootSeen:=BootId; SnapshotMonoMs:=NowMs;
NativeClock(Reset:=TimeReset,PlatformMode:=TimeMode,Connected:=Mqtt.Connected,SessionId:=SessionId,NowMs:=NowMs,SystemUtcMs:=SystemUnixMs,
    TimeBasisRef:=TimeBasis,DriftBoundPpm:=TimeDriftPpm,DriftEvidence:=TimeDriftEvidence,HistoryBasisRef:='',HistoryUtcLowerMs:=0,
    RequestSubmitted:=Mqtt.TxSubmitted AND (Mqtt.SubmittedKind=8),RequestSubmittedMonoMs:=Mqtt.TxSubmitMonoMs,
    ResponseReady:=TimeResponsePending,ResponseClientMonoMs:=TimeResponseM1,ResponseReceivedMonoMs:=TimeResponseM4,
    ServerReceivedMs:=TimeResponseT2,ServerSentMs:=TimeResponseT3,
    HeartbeatSubmitted:=Mqtt.TxSubmitted AND (Mqtt.SubmittedKind=4),ConfigGetSubmitted:=Mqtt.TxSubmitted AND (Mqtt.SubmittedKind=2));
TimeResponsePending:=FALSE;
IF TimeMode THEN UnixMs:=NativeClock.UtcMs; END_IF;
CaptureBuffer.PlatformTime:=TimeMode; CaptureBuffer.TimeValid:=NativeClock.TimeValid; CaptureBuffer.ClockRevision:=NativeClock.ClockRevision;
(* Charge an attempt at actual library invocation, including uncertain SDK
   outcomes. A proven Busy/Done submission separately opens control gates. *)
IF Mqtt.TxInvoked AND (Mqtt.SubmittedKind=5) AND (Head>=1) AND (Head<=16) THEN
    IF (CaptureBuffer.BatchGenerations[Head]=TxBatchGeneration) AND (Outbox[Head].MessageId=TxBatchId) THEN
        Outbox[Head].WasSent:=TRUE;
        IF Outbox[Head].Attempts<UDINT#4294967295 THEN Outbox[Head].Attempts:=Outbox[Head].Attempts+1; END_IF;
        AckWaitMs:=60000; IF Outbox[Head].Attempts=1 THEN AckWaitMs:=30000; END_IF;
        Outbox[Head].LastSentMs:=Mqtt.TxSubmitMonoMs; Outbox[Head].RetryAtMs:=Mqtt.TxSubmitMonoMs+AckWaitMs+TO_ULINT(Head)*17;
        CaptureBuffer.NextSendAt:=Mqtt.TxSubmitMonoMs+334;
        CaptureBuffer.PreferSend:=USINT#3-CaptureBuffer.BatchOwners[Head].Category;
    END_IF;
END_IF;
Header := CONCAT('{"schemaVersion":1,"gatewayId":',NG_Quote(Bootstrap.GatewayId),',"timestamp":',TO_STRING(UnixMs, '{0:d}'));
IF Enable AND (RxStage = 0) AND Mqtt.RxReady AND NOT StoreFinishing AND NOT Store.Busy AND (SaveReason = 0) THEN
    RxTopic := Mqtt.RxTopic; RxLength := Mqtt.RxLength; RxRetain := Mqtt.RxRetained;
    RxReceivedMonoMs:=Mqtt.RxReceivedMonoMs;
    IF AckPending AND (RxTopic<>CONCAT(Prefix,'data/ack')) AND (RxTopic<>CONCAT(Prefix,'time/response')) THEN
        (* One bounded pending config ACK. Never block TIME/ACK behind another
           command while unsynced; Hub retry/config-get will reconcile it. *)
        RxAccept:=TRUE; GetPending:=TRUE;
    ELSIF (RxTopic=CONCAT(Prefix,'time/response')) AND ((NOT TimeMode) OR (RxLength>2048)) THEN RxAccept:=TRUE;
    ELSIF (RxLength = 0) OR (RxLength > 131071) THEN RxAccept := TRUE; ConfigResult := 'PAYLOAD_TOO_LARGE';
    ELSE IsPatch := RxTopic = CONCAT(Prefix,'config/patch'); RxStage := 10;
    END_IF;
END_IF;
Parser(Execute := RxStage = 10, Length := RxLength, Buffer := Rx, Doc := Doc);
Hash(Execute := RxStage = 20, Length := RxLength, Buffer := Rx);
Command(Execute := RxStage = 30, IsPatch := IsPatch, Retained := RxRetain, GatewayId := Bootstrap.GatewayId, Doc := Doc, Active := ProtocolConfig);
CASE RxStage OF
10:
    IF Parser.Error THEN ConfigResult := Parser.ErrorText; RxAccept := TRUE; RxStage := 0;
    ELSIF Parser.Done THEN
        IF RxTopic=CONCAT(Prefix,'time/response') THEN
            TimeReader(Length:=RxLength,Retained:=RxRetain,GatewayId:=Bootstrap.GatewayId,BootId:=BootId,SessionId:=SessionId,
                RequestId:=NativeClock.RequestId,ClientMonoMs:=NativeClock.RequestClientMonoMs,Doc:=Doc,Bytes:=Rx);
            IF TimeMode AND TimeReader.Valid AND NativeClock.PendingRequest THEN
                TimeResponseT2:=TimeReader.ServerReceivedMs; TimeResponseT3:=TimeReader.ServerSentMs;
                TimeResponseM1:=NativeClock.RequestClientMonoMs; TimeResponseM4:=RxReceivedMonoMs; TimeResponsePending:=TRUE;
            END_IF;
            RxAccept:=TRUE; RxStage:=0;
        ELSIF RxTopic = CONCAT(Prefix,'data/ack') THEN
            AckReader(GatewayId:=Bootstrap.GatewayId,Doc:=Doc);
            IF AckReader.Valid AND NOT RxRetain THEN
                IF NOT Delivery.AckBusy THEN
                    SubmitDataAck:=TRUE; DataAckId:=AckReader.MessageId;
                    DataAckStored:=AckReader.Stored; DataAckRetryable:=AckReader.Retryable; DataAckCodes:=AckReader.Codes;
                    RxAccept:=TRUE; RxStage:=0;
                END_IF;
            ELSE InvalidAcks:=InvalidAcks+1; ConfigResult:='Invalid data/ack ignored.';
                RxAccept:=TRUE; RxStage:=0;
            END_IF;
        ELSE RxStage := 20; END_IF;
    END_IF;
20: IF Hash.Done THEN RxStage := 30; END_IF;
30:
    IF Command.Done THEN
        RequestId := Command.RequestId; RequestVersion := Command.RequestVersion; ErrorCode := Command.ErrorCode;
        Result := 'REJECTED'; Replay := FALSE; AckMessage := 'Configuration rejected; inspect gateway diagnostics.'; ReceivedConfigs := ReceivedConfigs+1;
        IF NOT Durable.Managed THEN
            ErrorCode := 'VERSION_CONFLICT'; AckMessage := 'Local maintenance is active. Configuration was not applied. Return ownership to Hub, then retry this release.';
        ELSE
        FOR i := 1 TO 32 DO
            IF (RequestId <> '') AND (Durable.Requests[i].MessageId = RequestId) THEN
                IF (Durable.Requests[i].Digest = Hash.Digest) AND (Durable.Requests[i].IsPatch = IsPatch) AND (Durable.Requests[i].Version = RequestVersion) THEN
                    IF IsPatch OR (Active.Version = RequestVersion) THEN Replay := TRUE; Result := 'APPLIED'; ErrorCode := '';
                    ELSE ErrorCode := 'STALE_VERSION'; END_IF;
                ELSE ErrorCode := 'VERSION_CONFLICT'; END_IF;
                EXIT;
            END_IF;
        END_FOR;
        IF NOT Replay AND (ErrorCode = '') THEN
            IF RequestVersion < ProtocolConfig.Version THEN ErrorCode := 'STALE_VERSION';
            ELSIF RequestVersion = ProtocolConfig.Version THEN ErrorCode := 'VERSION_CONFLICT'; END_IF;
        END_IF;
        END_IF;
        IF (ErrorCode = '') AND NOT Replay THEN
            Pending := Durable; Pending.Config := Command.Candidate;
            Pending.HubConfig := Pending.Config; Pending.HasHubBaseline := TRUE; Pending.LocalChanges := FALSE;
            Pending.ReplayIndex := Pending.ReplayIndex+1; IF Pending.ReplayIndex > 32 THEN Pending.ReplayIndex := 1; END_IF;
            i := Pending.ReplayIndex; Pending.Requests[i].MessageId := RequestId; Pending.Requests[i].Version := RequestVersion; Pending.Requests[i].Digest := Hash.Digest; Pending.Requests[i].IsPatch := IsPatch;
            Save := TRUE; SaveReason := 1; RxStage := 40;
        ELSE RxStage := 90; END_IF;
    END_IF;
40: (* Wait for the durable commit. *)
90:
    IF (RequestId <> '') AND (RequestVersion > 0) THEN
        AckPayload := CONCAT(',"messageId":',NG_Quote(RequestId),',"configVersion":',TO_STRING(RequestVersion, '{0:d}'),',"activeConfigVersion":',TO_STRING(HubActiveVersion, '{0:d}'),',"status":',NG_Quote(Result),',"errors":[');
        IF ErrorCode <> '' THEN WireError:=NG_WireCode(ErrorCode,IsPatch); AckPayload := CONCAT(AckPayload,'{"code":',NG_Quote(WireError),',"path":"/","message":',NG_Quote(AckMessage),'}'); END_IF;
        AckPayload := CONCAT(AckPayload,']');
        IF IsPatch THEN
            AckTopic := CONCAT(Prefix,'config/patch/ack');
            IF Result = 'APPLIED' THEN AckPayload := CONCAT(AckPayload,',"appliedConfigVersion":',TO_STRING(RequestVersion, '{0:d}')); ELSE AckPayload := CONCAT(AckPayload,',"appliedConfigVersion":null'); END_IF;
            AckPayload := CONCAT(AckPayload,',"activeMessageId":');
            IF HubActiveVersion > 0 THEN AckPayload := CONCAT(AckPayload,NG_Quote(HubActiveMessageId)); ELSE AckPayload := CONCAT(AckPayload,'null'); END_IF;
        ELSE AckTopic := CONCAT(Prefix,'config/ack'); END_IF;
        AckPayload := CONCAT(AckPayload,'}'); AckPending := TRUE;
        AckActiveVersion:=HubActiveVersion; AckActiveMessageId:=HubActiveMessageId;
    END_IF;
    ConfigResult := CONCAT(Result,': ',ErrorCode); RxAccept := TRUE; RxStage := 0;
END_CASE;
(* One host writer presents a committed request until its acknowledgement.
   IDs strictly increase during a boot. Keep the associated arguments stable. *)
IF (CommandId>CommandAckId) AND (PendingCommandId=0) THEN
    CommandResult:='';
    IF NOT AllowMaintenance OR NOT Enable THEN CommandResult:='DISALLOWED';
    ELSIF NOT StartupReady OR StoreFinishing OR Store.Busy OR (RxStage<>0) OR AckPending OR (SaveReason<>0) THEN CommandResult:='BUSY';
    ELSIF ExpectedGeneration<>Durable.Generation THEN CommandResult:='VERSION_CONFLICT';
    ELSE
        CASE Opcode OF
        1:
            IF Durable.Managed THEN CommandResult:='HUB_MANAGED';
            ELSE
                CommandResult:=NG_CheckConfig(RequestedConfig);
                IF CommandResult='' THEN
                    Pending:=Durable; Pending.Config:=RequestedConfig;
                    Pending.LocalRevision:=Durable.LocalRevision+1; Pending.LocalChanges:=TRUE;
                    Pending.Config.Version:=Active.Version; Pending.Config.MessageId:=Active.MessageId;
                    IF NOT Durable.HasHubBaseline THEN
                        Pending.Config.Version:=Active.Version+1;
                        Pending.Config.MessageId:=CONCAT('local-',TO_STRING(Pending.LocalRevision,'{0:d}'),'-',TO_STRING(UnixMs,'{0:d}'));
                    END_IF;
                    Save:=TRUE; SaveReason:=2;
                END_IF;
            END_IF;
        2:
            Pending:=Durable; Pending.Managed:=ManagedRequest;
            IF Pending.Managed THEN
                IF Durable.HasHubBaseline THEN Pending.Config:=Durable.HubConfig; Pending.LocalChanges:=FALSE;
                ELSIF NOT Durable.Managed THEN
                    Pending.LocalChanges:=TRUE; Pending.ReplayIndex:=0;
                    FOR i:=1 TO 32 DO Pending.Requests[i].MessageId:=''; END_FOR;
                END_IF;
            ELSIF Durable.Managed THEN
                IF NOT Durable.LocalChanges AND (Active.Version>0) THEN
                    Pending.HubConfig:=Active; Pending.HasHubBaseline:=TRUE;
                END_IF;
                IF ClearLocalOnSwitch THEN
                    Pending.Config:=BlankConfig; Pending.Config.Version:=Active.Version;
                    Pending.Config.MessageId:=Active.MessageId;
                    Pending.Config.batchIntervalMs:=1000; Pending.Config.maxBatchPoints:=32;
                    Pending.LocalChanges:=TRUE;
                END_IF;
            END_IF;
            Pending.LocalRevision:=Durable.LocalRevision+1; Save:=TRUE; SaveReason:=6;
        3:
            IF NOT NG_ValidId(RequestedBroker.GatewayId)
                OR (LEN(RequestedBroker.BrokerUri)<=6)
                OR ((LEFT(RequestedBroker.BrokerUri,6)<>'tcp://') AND (LEFT(RequestedBroker.BrokerUri,6)<>'ssl://'))
                OR (RequestedBroker.UtcOffsetMinutes < -840) OR (RequestedBroker.UtcOffsetMinutes > 840) THEN
                CommandResult:='INVALID_BROKER_PROFILE';
            ELSIF (RequestedBroker.GatewayId<>Bootstrap.GatewayId) AND (ExistingOnly OR NOT AllowIdentityChange) THEN
                CommandResult:='IDENTITY_CHANGE_DISALLOWED';
            ELSIF (RequestedBroker.GatewayId<>Bootstrap.GatewayId) AND (Active.enabled OR TxActive
                OR (QueueCount<>0) OR (CaptureBuffer.IngressCount<>0) OR (CaptureBuffer.OwnedCount<>0)
                OR Delivery.AckBusy) THEN CommandResult:='DRAIN_REQUIRED';
            ELSE
                Pending:=Durable; Pending.Bootstrap:=RequestedBroker;
                Pending.Bootstrap.ClientId:=RequestedBroker.GatewayId;
                IdentityChanged:=RequestedBroker.GatewayId<>Bootstrap.GatewayId;
                IF IdentityChanged THEN
                    Pending.HubConfig:=BlankConfig; Pending.HasHubBaseline:=FALSE;
                    Pending.LocalChanges:=FALSE; Pending.LocalRevision:=0;
                    Pending.Config:=BlankConfig; Pending.Config.batchIntervalMs:=1000; Pending.Config.maxBatchPoints:=32;
                    Pending.ReplayIndex:=0;
                    FOR i:=1 TO 32 DO Pending.Requests[i].MessageId:=''; END_FOR;
                ELSIF RequestedBroker.Password='' THEN
                    Pending.Bootstrap.Password:=Bootstrap.Password;
                END_IF;
                Save:=TRUE; SaveReason:=3;
            END_IF;
        4:
            IF ExistingOnly OR NOT AllowReset THEN CommandResult:='RESET_DISALLOWED';
            ELSIF Active.enabled OR TxActive OR (QueueCount<>0) OR (CaptureBuffer.IngressCount<>0)
                OR (CaptureBuffer.OwnedCount<>0) OR Delivery.AckBusy THEN CommandResult:='DRAIN_REQUIRED';
            ELSE
                Pending:=Durable; Pending.Managed:=TRUE; Pending.HubConfig:=BlankConfig;
                Pending.HasHubBaseline:=FALSE; Pending.LocalChanges:=FALSE; Pending.LocalRevision:=0;
                Pending.Config:=BlankConfig; Pending.Config.batchIntervalMs:=1000; Pending.Config.maxBatchPoints:=32;
                Pending.ReplayIndex:=0;
                FOR i:=1 TO 32 DO Pending.Requests[i].MessageId:=''; END_FOR;
                Save:=TRUE; SaveReason:=7;
            END_IF;
        ELSE CommandResult:='INVALID_OPCODE';
        END_CASE;
    END_IF;
    IF Save AND (SaveReason<>1) AND (CommandResult<>'BUSY') AND (CommandResult<>'DISALLOWED')
        AND (CommandResult<>'VERSION_CONFLICT') THEN
        PendingCommandId:=CommandId; CommandResult:='PERSISTING';
    ELSE CommandAckId:=CommandId;
    END_IF;
END_IF;
(* P01 resource fence: actual IEC SIZEOF including existing packet/materialization
   copies and source FB growth; fixed scratch reserve covers call temporaries.
   NG_Durable and the on-disk v4 layout are unchanged. *)
CaptureBuffer.RecordBytes:=SIZEOF(CaptureBuffer.Scratch);
CaptureExtraBytes:=SIZEOF(Outbox)+SIZEOF(Samples)+SIZEOF(Values)+SIZEOF(Item)+SIZEOF(TxPayload)+SIZEOF(EmptyPacket)+SIZEOF(sample)+SIZEOF(point)+SIZEOF(Tx)+SIZEOF(Rx)+SIZEOF(DevicesJson)+SIZEOF(Header)+UDINT#16384+UDINT#135680+UDINT#65536+UDINT#16384+SIZEOF(CaptureSourceEnabled)+SIZEOF(CaptureLivenessStart)+SIZEOF(PipelinePhase);
CaptureBuffer.LayoutBytes:=SIZEOF(CaptureBuffer)+CaptureExtraBytes;
CaptureBuffer.LayoutValid:=(CaptureBuffer.LayoutBytes<=UDINT#4194304);
IF CaptureBuffer.ActiveSlot=0 THEN
    CaptureConfigSelector(GatewayId:=Bootstrap.GatewayId,CaptureBootId:=BootId,Config:=Active,Buffer:=CaptureBuffer);
    CaptureSlot:=CaptureConfigSelector.Slot;
    IF CaptureSlot>0 THEN
        CaptureBuffer.ActiveSlot:=CaptureSlot; CaptureBuffer.Configs[CaptureSlot].Reserved:=FALSE;
        CaptureBuffer.SamplingGeneration:=1;
    END_IF;
END_IF;
(* An identity change persists a new boot before capture restarts. Its reserved
   empty configuration slot has no source events and may be rebound in place. *)
IF CaptureBuffer.ActiveSlot>0 THEN
IF CaptureBuffer.Configs[CaptureBuffer.ActiveSlot].CaptureBootId<>BootId THEN
    IF CaptureBuffer.Configs[CaptureBuffer.ActiveSlot].References=0 THEN
        CaptureBuffer.Configs[CaptureBuffer.ActiveSlot].CaptureBootId:=BootId;
        IF CaptureBuffer.SamplingGeneration>=ULINT#9007199254740991 THEN CaptureBuffer.CaptureStopped:=TRUE;
        ELSE CaptureBuffer.SamplingGeneration:=CaptureBuffer.SamplingGeneration+1; END_IF;
    ELSE CaptureBuffer.CaptureStopped:=TRUE;
    END_IF;
END_IF;
END_IF;
(* Reserve a dictionary slot before the next scan submits the durable save.
   On full dictionary keep both current configuration and captured history. *)
IF Save AND ((SaveReason=1) OR (SaveReason=2) OR (SaveReason=6)) THEN
    CaptureConfigSelector(GatewayId:=Pending.Bootstrap.GatewayId,CaptureBootId:=BootId,Config:=Pending.Config,Buffer:=CaptureBuffer);
    ReservedCaptureSlot:=CaptureConfigSelector.Slot;
    IF ReservedCaptureSlot=0 THEN
        Save:=FALSE; StateText:='RESOURCE_LIMIT: capture configuration dictionary full.';
        IF PendingCommandId<>0 THEN
            CommandAckId:=PendingCommandId; PendingCommandId:=0; CommandResult:='RESOURCE_LIMIT';
        END_IF;
        IF SaveReason=1 THEN Result:='FAILED'; ErrorCode:='RESOURCE_LIMIT'; RxStage:=90; END_IF;
        SaveReason:=0;
    END_IF;
END_IF;
CaptureBuffer.AuditEnabled:=TRUE;
CaptureBuffer.SourceWorkUs:=0; CaptureBuffer.WorkDeadlineUs:=0;
CaptureBuffer.PipelineMarkUs:=GET_MICROSECONDS(TRUE);
AuditDrain(BootId:=BootId,Buffer:=CaptureBuffer);
CaptureBuffer.SourceWorkUs:=GET_MICROSECONDS(TRUE)-CaptureBuffer.PipelineMarkUs;
CaptureReady:=CaptureBuffer.LayoutValid AND NOT CaptureBuffer.CaptureStopped AND (CaptureBuffer.ActiveSlot>0);
(* Initialize all active sources before dispatch; one global timing bracket
   avoids charging hundreds of clock calls against the actual capture work. *)
CaptureBuffer.PipelineMarkUs:=GET_MICROSECONDS(TRUE);
IF NOT ResetMeters AND CaptureReady AND
   ((CaptureBuffer.SourceSweepGeneration<>CaptureBuffer.SamplingGeneration) OR
    (CaptureBuffer.SourceSweepEnabled<>(Enable AND Active.enabled))) THEN
    CaptureBuffer.StaleCheckAt:=ULINT#9007199254740991;
    FOR i:=1 TO Active.DeviceCount DO
        FOR p:=Active.Devices[i].PointStart TO Active.Devices[i].PointStart+Active.Devices[i].PointCount-1 DO
            CaptureSourceEnabled:=Enable AND Active.enabled AND Active.Devices[i].enabled AND Active.Points[p].enabled;
            (* The core owns the same activation/disable guards. Bind the
               checked point references once instead of repeating the guards
               and wrapper/array lookups for every point in this bulk scan. *)
            CaptureActivation(Index:=TO_UINT(p),Enabled:=CaptureSourceEnabled,NowMs:=NowMs,UnixMs:=UnixMs,
                StaleAfterMs:=Active.Points[p].staleAfterMs,CheckStale:=FALSE,
                Cursor:=CaptureBuffer.Cursors[p],Sample:=Samples[p],Buffer:=CaptureBuffer);
        END_FOR;
    END_FOR;
    CaptureBuffer.SourceSweepGeneration:=CaptureBuffer.SamplingGeneration;
    CaptureBuffer.SourceSweepEnabled:=Enable AND Active.enabled;
END_IF;
CaptureBuffer.SourceWorkUs:=CaptureBuffer.SourceWorkUs+GET_MICROSECONDS(TRUE)-CaptureBuffer.PipelineMarkUs;
(* At most two new connections per 20 ms scan: spread 50 activations over
   500 ms, within the frozen 5 s grid. Active I/O/final results stay immediate. *)
CaptureBuffer.ConnectBudget:=2;
(* Start up to 100 point reads/s, twice the frozen 50/s input load. Limit
   new reads only; nominal grids and already-completed results are unchanged. *)
CaptureBuffer.PollStartBudget:=2;
Meter1(Enable := (1 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[1], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[1].StateText, LastError => Meters[1].LastError, LastGoodTimestamp => Meters[1].LastGoodTimestamp, Completed => Meters[1].Completed);
Meter2(Enable := (2 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[2], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[2].StateText, LastError => Meters[2].LastError, LastGoodTimestamp => Meters[2].LastGoodTimestamp, Completed => Meters[2].Completed);
Meter3(Enable := (3 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[3], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[3].StateText, LastError => Meters[3].LastError, LastGoodTimestamp => Meters[3].LastGoodTimestamp, Completed => Meters[3].Completed);
Meter4(Enable := (4 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[4], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[4].StateText, LastError => Meters[4].LastError, LastGoodTimestamp => Meters[4].LastGoodTimestamp, Completed => Meters[4].Completed);
Meter5(Enable := (5 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[5], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[5].StateText, LastError => Meters[5].LastError, LastGoodTimestamp => Meters[5].LastGoodTimestamp, Completed => Meters[5].Completed);
Meter6(Enable := (6 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[6], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[6].StateText, LastError => Meters[6].LastError, LastGoodTimestamp => Meters[6].LastGoodTimestamp, Completed => Meters[6].Completed);
Meter7(Enable := (7 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[7], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[7].StateText, LastError => Meters[7].LastError, LastGoodTimestamp => Meters[7].LastGoodTimestamp, Completed => Meters[7].Completed);
Meter8(Enable := (8 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[8], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[8].StateText, LastError => Meters[8].LastError, LastGoodTimestamp => Meters[8].LastGoodTimestamp, Completed => Meters[8].Completed);
Meter9(Enable := (9 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[9], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[9].StateText, LastError => Meters[9].LastError, LastGoodTimestamp => Meters[9].LastGoodTimestamp, Completed => Meters[9].Completed);
Meter10(Enable := (10 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[10], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[10].StateText, LastError => Meters[10].LastError, LastGoodTimestamp => Meters[10].LastGoodTimestamp, Completed => Meters[10].Completed);
Meter11(Enable := (11 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[11], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[11].StateText, LastError => Meters[11].LastError, LastGoodTimestamp => Meters[11].LastGoodTimestamp, Completed => Meters[11].Completed);
Meter12(Enable := (12 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[12], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[12].StateText, LastError => Meters[12].LastError, LastGoodTimestamp => Meters[12].LastGoodTimestamp, Completed => Meters[12].Completed);
Meter13(Enable := (13 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[13], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[13].StateText, LastError => Meters[13].LastError, LastGoodTimestamp => Meters[13].LastGoodTimestamp, Completed => Meters[13].Completed);
Meter14(Enable := (14 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[14], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[14].StateText, LastError => Meters[14].LastError, LastGoodTimestamp => Meters[14].LastGoodTimestamp, Completed => Meters[14].Completed);
Meter15(Enable := (15 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[15], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[15].StateText, LastError => Meters[15].LastError, LastGoodTimestamp => Meters[15].LastGoodTimestamp, Completed => Meters[15].Completed);
Meter16(Enable := (16 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[16], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[16].StateText, LastError => Meters[16].LastError, LastGoodTimestamp => Meters[16].LastGoodTimestamp, Completed => Meters[16].Completed);
Meter17(Enable := (17 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[17], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[17].StateText, LastError => Meters[17].LastError, LastGoodTimestamp => Meters[17].LastGoodTimestamp, Completed => Meters[17].Completed);
Meter18(Enable := (18 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[18], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[18].StateText, LastError => Meters[18].LastError, LastGoodTimestamp => Meters[18].LastGoodTimestamp, Completed => Meters[18].Completed);
Meter19(Enable := (19 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[19], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[19].StateText, LastError => Meters[19].LastError, LastGoodTimestamp => Meters[19].LastGoodTimestamp, Completed => Meters[19].Completed);
Meter20(Enable := (20 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[20], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[20].StateText, LastError => Meters[20].LastError, LastGoodTimestamp => Meters[20].LastGoodTimestamp, Completed => Meters[20].Completed);
Meter21(Enable := (21 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[21], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[21].StateText, LastError => Meters[21].LastError, LastGoodTimestamp => Meters[21].LastGoodTimestamp, Completed => Meters[21].Completed);
Meter22(Enable := (22 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[22], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[22].StateText, LastError => Meters[22].LastError, LastGoodTimestamp => Meters[22].LastGoodTimestamp, Completed => Meters[22].Completed);
Meter23(Enable := (23 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[23], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[23].StateText, LastError => Meters[23].LastError, LastGoodTimestamp => Meters[23].LastGoodTimestamp, Completed => Meters[23].Completed);
Meter24(Enable := (24 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[24], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[24].StateText, LastError => Meters[24].LastError, LastGoodTimestamp => Meters[24].LastGoodTimestamp, Completed => Meters[24].Completed);
Meter25(Enable := (25 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[25], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[25].StateText, LastError => Meters[25].LastError, LastGoodTimestamp => Meters[25].LastGoodTimestamp, Completed => Meters[25].Completed);
Meter26(Enable := (26 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[26], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[26].StateText, LastError => Meters[26].LastError, LastGoodTimestamp => Meters[26].LastGoodTimestamp, Completed => Meters[26].Completed);
Meter27(Enable := (27 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[27], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[27].StateText, LastError => Meters[27].LastError, LastGoodTimestamp => Meters[27].LastGoodTimestamp, Completed => Meters[27].Completed);
Meter28(Enable := (28 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[28], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[28].StateText, LastError => Meters[28].LastError, LastGoodTimestamp => Meters[28].LastGoodTimestamp, Completed => Meters[28].Completed);
Meter29(Enable := (29 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[29], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[29].StateText, LastError => Meters[29].LastError, LastGoodTimestamp => Meters[29].LastGoodTimestamp, Completed => Meters[29].Completed);
Meter30(Enable := (30 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[30], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[30].StateText, LastError => Meters[30].LastError, LastGoodTimestamp => Meters[30].LastGoodTimestamp, Completed => Meters[30].Completed);
Meter31(Enable := (31 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[31], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[31].StateText, LastError => Meters[31].LastError, LastGoodTimestamp => Meters[31].LastGoodTimestamp, Completed => Meters[31].Completed);
Meter32(Enable := (32 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[32], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[32].StateText, LastError => Meters[32].LastError, LastGoodTimestamp => Meters[32].LastGoodTimestamp, Completed => Meters[32].Completed);
Meter33(Enable := (33 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[33], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[33].StateText, LastError => Meters[33].LastError, LastGoodTimestamp => Meters[33].LastGoodTimestamp, Completed => Meters[33].Completed);
Meter34(Enable := (34 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[34], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[34].StateText, LastError => Meters[34].LastError, LastGoodTimestamp => Meters[34].LastGoodTimestamp, Completed => Meters[34].Completed);
Meter35(Enable := (35 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[35], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[35].StateText, LastError => Meters[35].LastError, LastGoodTimestamp => Meters[35].LastGoodTimestamp, Completed => Meters[35].Completed);
Meter36(Enable := (36 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[36], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[36].StateText, LastError => Meters[36].LastError, LastGoodTimestamp => Meters[36].LastGoodTimestamp, Completed => Meters[36].Completed);
Meter37(Enable := (37 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[37], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[37].StateText, LastError => Meters[37].LastError, LastGoodTimestamp => Meters[37].LastGoodTimestamp, Completed => Meters[37].Completed);
Meter38(Enable := (38 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[38], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[38].StateText, LastError => Meters[38].LastError, LastGoodTimestamp => Meters[38].LastGoodTimestamp, Completed => Meters[38].Completed);
Meter39(Enable := (39 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[39], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[39].StateText, LastError => Meters[39].LastError, LastGoodTimestamp => Meters[39].LastGoodTimestamp, Completed => Meters[39].Completed);
Meter40(Enable := (40 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[40], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[40].StateText, LastError => Meters[40].LastError, LastGoodTimestamp => Meters[40].LastGoodTimestamp, Completed => Meters[40].Completed);
Meter41(Enable := (41 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[41], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[41].StateText, LastError => Meters[41].LastError, LastGoodTimestamp => Meters[41].LastGoodTimestamp, Completed => Meters[41].Completed);
Meter42(Enable := (42 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[42], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[42].StateText, LastError => Meters[42].LastError, LastGoodTimestamp => Meters[42].LastGoodTimestamp, Completed => Meters[42].Completed);
Meter43(Enable := (43 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[43], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[43].StateText, LastError => Meters[43].LastError, LastGoodTimestamp => Meters[43].LastGoodTimestamp, Completed => Meters[43].Completed);
Meter44(Enable := (44 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[44], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[44].StateText, LastError => Meters[44].LastError, LastGoodTimestamp => Meters[44].LastGoodTimestamp, Completed => Meters[44].Completed);
Meter45(Enable := (45 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[45], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[45].StateText, LastError => Meters[45].LastError, LastGoodTimestamp => Meters[45].LastGoodTimestamp, Completed => Meters[45].Completed);
Meter46(Enable := (46 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[46], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[46].StateText, LastError => Meters[46].LastError, LastGoodTimestamp => Meters[46].LastGoodTimestamp, Completed => Meters[46].Completed);
Meter47(Enable := (47 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[47], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[47].StateText, LastError => Meters[47].LastError, LastGoodTimestamp => Meters[47].LastGoodTimestamp, Completed => Meters[47].Completed);
Meter48(Enable := (48 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[48], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[48].StateText, LastError => Meters[48].LastError, LastGoodTimestamp => Meters[48].LastGoodTimestamp, Completed => Meters[48].Completed);
Meter49(Enable := (49 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[49], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[49].StateText, LastError => Meters[49].LastError, LastGoodTimestamp => Meters[49].LastGoodTimestamp, Completed => Meters[49].Completed);
Meter50(Enable := (50 <= Active.DeviceCount) AND Enable AND Active.enabled AND CaptureReady, Reset := ResetMeters, NowMs := NowMs, UnixMs := UnixMs, Device := Active.Devices[50], Points := Active.Points, Samples := Samples, Buffer := CaptureBuffer, StateText => Meters[50].StateText, LastError => Meters[50].LastError, LastGoodTimestamp => Meters[50].LastGoodTimestamp, Completed => Meters[50].Completed);
(* Same-scan final physical results win over stale transitions. *)
CaptureBuffer.PipelineMarkUs:=GET_MICROSECONDS(TRUE);
IF NOT ResetMeters AND CaptureReady AND (NowMs>=CaptureBuffer.StaleCheckAt) THEN
    CaptureBuffer.StaleCheckAt:=ULINT#9007199254740991;
    FOR p:=1 TO Active.PointCount DO
        CaptureLivenessStart:=CaptureBuffer.SourceStaleDue[p];
        IF CaptureLivenessStart>0 THEN
            IF NowMs>=CaptureLivenessStart THEN
                CaptureState(Index:=TO_UINT(p),Enabled:=CaptureBuffer.Cursors[p].Enabled,NowMs:=NowMs,UnixMs:=UnixMs,
                    StaleAfterMs:=Active.Points[p].staleAfterMs,CheckStale:=TRUE,Samples:=Samples,Buffer:=CaptureBuffer);
                CaptureLivenessStart:=CaptureBuffer.SourceStaleDue[p];
            END_IF;
            IF (CaptureLivenessStart>0) AND (CaptureLivenessStart<CaptureBuffer.StaleCheckAt) THEN
                CaptureBuffer.StaleCheckAt:=CaptureLivenessStart;
            END_IF;
        END_IF;
    END_FOR;
END_IF;
CaptureBuffer.SourceWorkUs:=CaptureBuffer.SourceWorkUs+GET_MICROSECONDS(TRUE)-CaptureBuffer.PipelineMarkUs;
IF NowMs >= LastGet+30000 THEN GetPending := TRUE; END_IF;
(* Match IoT's 30-second heartbeat in Hub mode. A 50-device heartbeat causes
   50 state writes in Hub; sending it every five seconds starves telemetry. *)
IF (Durable.Managed AND (NowMs>=LastHeartbeat+30000)) OR
   (NOT Durable.Managed AND (NowMs>=LastHeartbeat+5000)) THEN HeartbeatPending:=TRUE; END_IF;
(* ENQUEUE and SEND are separate. Already admitted histories survive time loss. *)
DataGate:=Enable AND Mqtt.Connected AND TelemetryAllowed AND (UnixMs>0) AND NOT CaptureBuffer.CaptureStopped;
EnqueueGate:=Enable AND TelemetryAllowed AND (UnixMs>0) AND NOT CaptureBuffer.CaptureStopped;
IF TimeMode THEN
    EnqueueGate:=EnqueueGate AND NativeClock.EnqueueAllowed;
    DataGate:=DataGate AND NativeClock.SendAllowed;
END_IF;
(* Mandatory physical capture is never delayed. Share the remaining 825 us.
   Builder plus its first hash consumes about three fifths of isolated cost.
   Five scans grant three builder-first turns and two delivery-first turns;
   the inner two-call priority hold gives send and ACK equal delivery turns. *)
CaptureBuffer.PipelineMarkUs:=GET_MICROSECONDS(TRUE);
CaptureBuffer.WorkDeadlineUs:=CaptureBuffer.PipelineMarkUs+ULINT#1;
IF CaptureBuffer.SourceWorkUs<ULINT#825 THEN CaptureBuffer.WorkDeadlineUs:=CaptureBuffer.WorkDeadlineUs+ULINT#825-CaptureBuffer.SourceWorkUs; END_IF;
PipelinePhase:=TO_USINT(PipelinePhase+1); IF PipelinePhase>5 THEN PipelinePhase:=1; END_IF;
CaptureBuffer.WorkTurn:=(PipelinePhase<>2) AND (PipelinePhase<>4);
BufferMaintenance(GateOpen:=DataGate,NowMs:=NowMs,Buffer:=CaptureBuffer,Packets:=Outbox);
ReportPolicy(DeferCapacity:=TRUE,Buffer:=CaptureBuffer);
IF CaptureBuffer.WorkTurn THEN
BatchBuilder(GateOpen:=EnqueueGate,NowMs:=NowMs,UnixMs:=UnixMs,GatewayId:=Bootstrap.GatewayId,BootId:=BootId,BatchIntervalMs:=Active.batchIntervalMs,Buffer:=CaptureBuffer,Packets:=Outbox,Sequence:=Sequence);
Delivery(GateOpen:=DataGate,NowMs:=NowMs,GatewayId:=Bootstrap.GatewayId,BootId:=BootId,
    SubmitAck:=SubmitDataAck,AckMessageId:=DataAckId,AckStored:=DataAckStored,AckRetryable:=DataAckRetryable,AckCodes:=DataAckCodes,
    Buffer:=CaptureBuffer,Packets:=Outbox);
ELSE
Delivery(GateOpen:=DataGate,NowMs:=NowMs,GatewayId:=Bootstrap.GatewayId,BootId:=BootId,
    SubmitAck:=SubmitDataAck,AckMessageId:=DataAckId,AckStored:=DataAckStored,AckRetryable:=DataAckRetryable,AckCodes:=DataAckCodes,
    Buffer:=CaptureBuffer,Packets:=Outbox);
BatchBuilder(GateOpen:=EnqueueGate,NowMs:=NowMs,UnixMs:=UnixMs,GatewayId:=Bootstrap.GatewayId,BootId:=BootId,BatchIntervalMs:=Active.batchIntervalMs,Buffer:=CaptureBuffer,Packets:=Outbox,Sequence:=Sequence);
END_IF;
QueueCount:=0;
CheckCounters(Buffer:=CaptureBuffer);
Diagnostics(BootId:=BootId,GatewayId:=Bootstrap.GatewayId,NowMs:=NowMs,Force:=FALSE,Buffer:=CaptureBuffer);
CaptureBuffer.WorkLastUs:=CaptureBuffer.SourceWorkUs+GET_MICROSECONDS(TRUE)-CaptureBuffer.PipelineMarkUs;
CaptureBuffer.WorkMaxUs:=MAX(CaptureBuffer.WorkMaxUs,CaptureBuffer.WorkLastUs);
FOR q:=1 TO 16 DO IF CaptureBuffer.BatchOwners[q].State>=2 THEN QueueCount:=QueueCount+1; END_IF; END_FOR;
IF TxActive THEN
    IF Mqtt.TxRejected THEN TxActive:=FALSE;
    ELSIF Mqtt.TxDone THEN
        TxActive := FALSE;
        CASE TxKind OF
            1: AckPending := FALSE; GetPending:=TRUE;
            2: GetPending := FALSE; LastGet := NowMs;
            3: StatusPending := FALSE;
            4:
                HeartbeatPending := FALSE; LastHeartbeat := NowMs;
                (* Heartbeat already carries these device states. Emit
                   device/status only for changes after that snapshot. *)
                DeviceSignatures:=HeartbeatSignatures;
            5:
                (* PUBACK is transport completion only; deadline starts at SDK submission. *)
                PublishedBatches := PublishedBatches+1;
            6: ResourcesPending := FALSE;
            7: DeviceSignatures[EventTxIndex]:=EventTxSignature;
        END_CASE;
    ELSIF NOT Mqtt.Connected THEN TxActive := FALSE; END_IF;
END_IF;
DeviceEventPending:=FALSE;
IF TelemetryAllowed AND (Active.Version>0) AND NOT HeartbeatPending THEN
    FOR d:=1 TO Active.DeviceCount DO
        Status:=Meters[d].StateText; EnabledPoints:=0;
        FOR p:=1 TO Active.Devices[d].PointCount DO IF Active.Points[Active.Devices[d].PointStart+p-1].enabled THEN EnabledPoints:=EnabledPoints+1; END_IF; END_FOR;
        IF NOT Active.enabled OR NOT Active.Devices[d].enabled OR (EnabledPoints=0) THEN Status:='DISABLED'; END_IF;
        DeviceEventSignature:=CONCAT(SessionId,'/',TO_STRING(Active.Version,'{0:d}'),'/',Status,'/',Meters[d].LastError);
        IF DeviceSignatures[d]<>DeviceEventSignature THEN
            DeviceEventPending:=TRUE; DeviceEventIndex:=d;
            LastErrorJson:='null'; LastGoodJson:='null';
            IF Status<>'DISABLED' THEN
                IF Meters[d].LastError<>'' THEN LastErrorJson:=NG_Quote(Meters[d].LastError); END_IF;
                IF Meters[d].LastGoodTimestamp>0 THEN LastGoodJson:=TO_STRING(Meters[d].LastGoodTimestamp,'{0:d}'); END_IF;
            END_IF;
            DevicesJson:=CONCAT('{"deviceId":',NG_Quote(Active.Devices[d].deviceId),',"status":',NG_Quote(Status),',"lastError":',LastErrorJson,',"lastGoodTimestamp":',LastGoodJson,'}');
            EXIT;
        END_IF;
    END_FOR;
END_IF;
Dropped:=CaptureBuffer.DroppedUnsentBatches;
DeadCount:=0; FOR q:=1 TO 16 DO IF Outbox[q].Dead THEN DeadCount:=DeadCount+1; END_IF; END_FOR;
IF Enable AND NOT TxActive AND Mqtt.Connected AND NOT Mqtt.TxBusy THEN
    TxKind := 0; TxRetain := FALSE;
    IF AckPending AND ((AckActiveVersion<>HubActiveVersion) OR (AckActiveMessageId<>HubActiveMessageId)) THEN
        AckPending:=FALSE; GetPending:=TRUE;
    END_IF;
    IF TimeMode AND NativeClock.RequestWanted THEN
        TxKind:=8; TxTopic:=CONCAT(Prefix,'time/request'); TxPayload:='{}';
    ELSIF TimeMode AND NOT NativeClock.ControlAllowed THEN TxKind:=0;
    ELSIF TimeMode AND NOT NativeClock.HeartbeatReady THEN HeartbeatPending:=TRUE;
    ELSIF TimeMode AND NOT NativeClock.ConfigGetReady THEN GetPending:=TRUE; HeartbeatPending:=FALSE;
    END_IF;
    IF (TxKind=0) AND (NOT TimeMode OR NativeClock.ControlAllowed) THEN
    IF AckPending AND (NOT TimeMode OR NativeClock.ConfigGetReady) THEN TxKind := 1; TxPayload := CONCAT(Header,AckPayload); TxTopic := AckTopic;
    ELSIF GetPending AND Durable.Managed AND NOT HeartbeatPending THEN
        TxKind := 2; TxTopic := CONCAT(Prefix,'config/get');
        GetSequence:=GetSequence+1;
        TxPayload := CONCAT(Header,',"messageId":',NG_Quote(CONCAT('g-',BootNamespace,'-',TO_STRING(Durable.BootCounter,'{0:d}'),'-',TO_STRING(GetSequence,'{0:d}'))),',"activeConfigVersion":',TO_STRING(HubActiveVersion, '{0:d}'),',"sessionId":',NG_Quote(SessionId),',"configCapabilities":["devicePatchV1"],"activeMessageId":');
        IF HubActiveVersion = 0 THEN TxPayload := CONCAT(TxPayload,'null}'); ELSE TxPayload := CONCAT(TxPayload,NG_Quote(HubActiveMessageId),'}'); END_IF;
    ELSIF StatusPending AND NOT HeartbeatPending AND (NOT TimeMode OR NativeClock.ConfigGetReady) THEN
        TxKind := 3; TxTopic := CONCAT(Prefix,'status'); TxRetain := TRUE;
        TxPayload := CONCAT(Header,',"online":true,"reason":"connected","sessionId":',NG_Quote(SessionId),'}');
    ELSIF HeartbeatPending THEN
        QueueBytes := 0; FOR q := 1 TO 16 DO IF Outbox[q].MessageId <> '' THEN QueueBytes := QueueBytes+Outbox[q].Length; END_IF; END_FOR;
        TxKind := 4; TxTopic := CONCAT(Prefix,'heartbeat'); DevicesJson := ''; Total := 0; GoodCount := 0;
        IF TelemetryAllowed THEN
        FOR d := 1 TO Active.DeviceCount DO
            IF d>1 THEN DevicesJson := CONCAT(DevicesJson,','); END_IF;
            Status:=Meters[d].StateText; EnabledPoints:=0;
            FOR p:=1 TO Active.Devices[d].PointCount DO IF Active.Points[Active.Devices[d].PointStart+p-1].enabled THEN EnabledPoints:=EnabledPoints+1; END_IF; END_FOR;
            IF NOT Active.enabled OR NOT Active.Devices[d].enabled OR (EnabledPoints=0) THEN Status:='DISABLED'; END_IF;
            HeartbeatSignatures[d]:=CONCAT(SessionId,'/',TO_STRING(Active.Version,'{0:d}'),'/',Status,'/',Meters[d].LastError);
            LastErrorJson := 'null'; IF Meters[d].LastError <> '' THEN LastErrorJson := NG_Quote(Meters[d].LastError); END_IF;
            LastGoodJson := 'null'; IF Meters[d].LastGoodTimestamp>0 THEN LastGoodJson := TO_STRING(Meters[d].LastGoodTimestamp, '{0:d}'); END_IF;
            IF Status='DISABLED' THEN LastErrorJson:='null'; LastGoodJson:='null'; END_IF;
            DevicesJson := CONCAT(DevicesJson,'{"deviceId":',NG_Quote(Active.Devices[d].deviceId),',"status":',NG_Quote(Status),',"lastError":',LastErrorJson,',"lastGoodTimestamp":',LastGoodJson,'}');
            IF Active.enabled AND Active.Devices[d].enabled THEN
                FOR p := 1 TO Active.Devices[d].PointCount DO IF Active.Points[Active.Devices[d].PointStart+p-1].enabled THEN Total := Total+1; IF Samples[Active.Devices[d].PointStart+p-1].Quality='GOOD' THEN GoodCount := GoodCount+1; END_IF; END_IF; END_FOR;
            END_IF;
        END_FOR;
        END_IF;
        IF NOT TelemetryAllowed OR (Active.Version=0) THEN StateName := 'WAITING_CONFIG'; ELSIF Active.enabled THEN StateName := 'RUNNING'; ELSE StateName := 'DISABLED'; END_IF;
        TxPayload := CONCAT(Header,',"sessionId":',NG_Quote(SessionId),',"bootId":',NG_Quote(BootId),',',AgentVersionTag,',"activeConfigVersion":',TO_STRING(HubActiveVersion, '{0:d}'),',"uptimeSeconds":',TO_STRING(NowMs/1000, '{0:d}'),',"agentState":',NG_Quote(StateName),',"devices":[',DevicesJson,'],"points":{"total":',TO_STRING(Total, '{0:d}'),',"good":',TO_STRING(GoodCount, '{0:d}'),',"bad":',TO_STRING(Total-GoodCount, '{0:d}'),'},"queue":{"batches":',TO_STRING(QueueCount, '{0:d}'),',"payloadBytes":',TO_STRING(QueueBytes, '{0:d}'),',"droppedBatches":',TO_STRING(Dropped, '{0:d}'),'}}');
    ELSIF DeviceEventPending AND (NOT TimeMode OR NativeClock.ConfigGetReady) THEN
        TxKind:=7; TxTopic:=CONCAT(Prefix,'device/status');
        EventTxIndex:=DeviceEventIndex; EventTxSignature:=DeviceEventSignature;
        TxPayload:=CONCAT(Header,',"sessionId":',NG_Quote(SessionId),',"configVersion":',TO_STRING(Active.Version,'{0:d}'),',"device":',DevicesJson,'}');
    ELSIF ResourcesPending AND (NOT TimeMode OR NativeClock.SendAllowed) THEN
        TxKind := 6; TxTopic := CONCAT(Prefix,'diagnostics/resources');
        TxPayload := CONCAT(Header,',"bootId":',NG_Quote(BootId),',"uptimeMs":',TO_STRING(NowMs,'{0:d}'),',"memoryValid":',NG_Bool(Resources.MemoryValid),',"cpuValid":',NG_Bool(Resources.CpuValid),',"processValid":',NG_Bool(Resources.ProcessValid),',"totalKiB":',TO_STRING(Resources.TotalKiB,'{0:d}'),',"availableKiB":',TO_STRING(Resources.AvailableKiB,'{0:d}'),',"rssKiB":',TO_STRING(Resources.RssKiB,'{0:d}'),',"cpuPercent":',TO_STRING(TO_LREAL(Resources.CpuPermille)/10.0,'{0:F1}'),',"processName":',NG_Quote(Resources.ProcessName),',"error":',NG_Quote(Resources.ErrorText),',"configBytes":',TO_STRING(SIZEOF(Active),'{0:d}'),',"devices":',TO_STRING(Active.DeviceCount,'{0:d}'),',"points":',TO_STRING(Active.PointCount,'{0:d}'),'}');
    ELSIF DataGate AND (Delivery.SendSlot>0) THEN
        Head:=TO_INT(Delivery.SendSlot);
        IF (CaptureBuffer.BatchGenerations[Head]=Delivery.SendGeneration) AND
           (Outbox[Head].MessageId=Delivery.SendMessageId) AND (CaptureBuffer.BatchOwners[Head].State=2) AND
           (NowMs>=CaptureBuffer.NextSendAt) AND (NowMs>=Outbox[Head].RetryAtMs) THEN
            TxKind:=5; TxPayload:=Outbox[Head].Payload; TxTopic:=CONCAT(Prefix,'data');
            TxBatchGeneration:=Delivery.SendGeneration;
        END_IF;
    END_IF;
    END_IF;
    IF TxKind<>0 THEN
        CopyString(REQ := FALSE,BUF_FORMAT := FALSE,BUF_OFFS := 0,BUF_CNT := LEN(TxPayload),SRC := TxPayload,BUFFER := Tx);
        CopyString(REQ := TRUE,BUF_FORMAT := FALSE,BUF_OFFS := 0,BUF_CNT := LEN(TxPayload),SRC := TxPayload,BUFFER := Tx);
        IF CopyString.DONE AND ((TxKind<>5) OR (DataGate AND (CaptureBuffer.BatchGenerations[Head]=TxBatchGeneration) AND (CaptureBuffer.BatchOwners[Head].State=2))) THEN
            TxLength := TO_UDINT(LEN(TxPayload)); TxRequest := TRUE; TxActive := TRUE;
            TxClockRevision:=NativeClock.ClockRevision; TxConnectionRevision:=NativeClock.ConnectionRevision;
            TxTokenMonoMs:=NowMs; TxBootId:=BootId;
            (* A fast committed business ACK may precede the library PublishDone. *)
            IF TxKind=5 THEN
                TxBatchId:=Outbox[Head].MessageId;
            END_IF;
        END_IF;
    END_IF;
END_IF;
SdkSendGate:=NOT TimeMode OR NativeClock.SendAllowed;
IF TxKind=5 THEN
    SdkSendGate:=DataGate AND (Head>=1) AND (Head<=16);
    IF SdkSendGate THEN SdkSendGate:=(CaptureBuffer.BatchGenerations[Head]=TxBatchGeneration)
        AND (CaptureBuffer.BatchOwners[Head].State=2) AND (Outbox[Head].MessageId=TxBatchId); END_IF;
END_IF;
Mqtt(Enable := Enable AND Initialized AND StartupReady,Reconnect := Reconnect,NowMs := NowMs,Bootstrap := Bootstrap,BootId:=BootId,TxRequest := TxRequest,TxTopic := TxTopic,TxLength := TxLength,TxRetain := TxRetain,RxAccept := RxAccept,TxBuffer := Tx,RxBuffer := Rx,
    PlatformTime:=TimeMode,TxKind:=TxKind,TxClockRevision:=TxClockRevision,TxConnectionRevision:=TxConnectionRevision,TxBootId:=TxBootId,
    ClockRevision:=NativeClock.ClockRevision,ConnectionRevision:=NativeClock.ConnectionRevision,SnapshotMonoMs:=TxTokenMonoMs,
    ControlAllowed:=NativeClock.ControlAllowed,SendAllowed:=SdkSendGate,TimeRequestId:=NativeClock.RequestId);
Ready:=StartupReady AND Initialized;
FileBusy:=Store.Busy OR Save;
IF Ready AND Enable AND (BootId<>'') AND NOT StartupFault THEN
    HasHubBaseline:=Durable.HasHubBaseline;
    StoreNeedsMigration:=Store.NeedsMigration;
    IF TimeMode AND NativeClock.TimeValid THEN SyncAgeMs:=NativeClock.SyncAgeMs; ELSE SyncAgeMs:=ULINT#0; END_IF;
    IF (SnapshotGeneration<>Durable.Generation) OR (SnapshotBroker.GatewayId='') THEN
        SnapshotConfig:=Active;
        SnapshotBroker.GatewayId:=Bootstrap.GatewayId;
        SnapshotBroker.ClientId:=Bootstrap.ClientId;
        SnapshotBroker.BrokerUri:=Bootstrap.BrokerUri;
        SnapshotBroker.UserName:=Bootstrap.UserName;
        SnapshotBroker.UtcOffsetMinutes:=Bootstrap.UtcOffsetMinutes;
        SnapshotBroker.Password:='';
        SnapshotLocalChanges:=Durable.LocalChanges;
        SnapshotHubVersion:=Durable.HubConfig.Version;
        SnapshotGeneration:=Durable.Generation;
    END_IF;
    SnapshotMeters:=Meters;
    SnapshotSamples:=Samples;
    IF SnapshotBootId<>BootId THEN SnapshotBootId:=BootId; END_IF;
    SnapshotActiveVersion:=Active.Version;
    SnapshotDeviceCount:=Active.DeviceCount;
    SnapshotPointCount:=Active.PointCount;
    SnapshotSourceSweepEnabled:=CaptureBuffer.SourceSweepEnabled;
    SnapshotStoredVersion:=Store.Active.Config.Version;
    IF SnapshotStoredMessageId<>Store.Active.Config.MessageId THEN SnapshotStoredMessageId:=Store.Active.Config.MessageId; END_IF;
    SnapshotStoredEnabled:=Store.Active.Config.enabled;
    SnapshotStoredValid:=Store.Ready AND (Store.Active.Generation>0)
        AND NOT Store.Busy AND NOT Store.Error AND NOT Store.NeedsMigration
        AND NOT Save AND (SaveReason=0) AND (PendingCommandId=0)
        AND (Store.Active.Bootstrap.GatewayId=Bootstrap.GatewayId);
    SnapshotIngressCount:=CaptureBuffer.IngressCount;
    SnapshotOwnedCount:=CaptureBuffer.OwnedCount;
    SnapshotNextSampleSeq:=CaptureBuffer.NextSampleSeq;
    SnapshotSamplingGeneration:=CaptureBuffer.SamplingGeneration;
    SnapshotKnownUnsentEventsTotal:=CaptureBuffer.KnownUnsentEventsTotal;
    SnapshotTimeInvalidEventsTotal:=CaptureBuffer.TimeInvalidEventsTotal;
    SnapshotCaptureOverflowEventsTotal:=CaptureBuffer.CaptureOverflowEventsTotal;
    SnapshotUncertainDeliveryEventsTotal:=CaptureBuffer.UncertainDeliveryEventsTotal;
    SnapshotUndecidedLostEventsTotal:=CaptureBuffer.UndecidedLostEventsTotal;
    SnapshotAckBusy:=Delivery.AckBusy;
    SnapshotSequence:=Sequence;
    SnapshotRestartLossUnknown:=CaptureBuffer.RestartLossUnknown;
    SnapshotBootAccountingComplete:=CaptureBuffer.DiagnosticInitialized AND CaptureBuffer.BootAccountingComplete
        AND NOT CaptureBuffer.CounterOverflow AND (CaptureBuffer.UndecidedLostEventsTotal=0);
    SnapshotDrainValid:=SnapshotStoredValid AND NOT StorageFault AND NOT CaptureFault
        AND SnapshotBootAccountingComplete
        AND CaptureBuffer.LayoutValid AND NOT CaptureBuffer.CaptureStopped
        AND (SnapshotGeneration=Store.Active.Generation)
        AND (SnapshotActiveVersion=SnapshotStoredVersion)
        AND (Active.MessageId=SnapshotStoredMessageId)
        AND (Active.enabled=SnapshotStoredEnabled);
    SnapshotValid:=TRUE;
ELSE
SnapshotDrainValid:=FALSE; SnapshotValid:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotRestartLossUnknown:=TRUE;
SnapshotBootAccountingComplete:=FALSE;
VerifiedUtcMs:=ULINT#0;
HasHubBaseline:=FALSE;
TelemetryAllowed:=FALSE;
StoreNeedsMigration:=FALSE;
SyncAgeMs:=ULINT#0;
SnapshotValid:=FALSE;
SnapshotBootId:=''; SnapshotActiveVersion:=0;
SnapshotDeviceCount:=0; SnapshotPointCount:=0;
SnapshotSourceSweepEnabled:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotStoredVersion:=0; SnapshotStoredMessageId:=''; SnapshotStoredEnabled:=FALSE;
END_IF;
Running:=Enable AND Ready;
Connected:=Running AND Mqtt.Connected;
TimeValid:=Running AND ((TimeMode AND NativeClock.TimeValid) OR (NOT TimeMode AND (UnixMs>0)));
IF Running AND TimeMode AND NativeClock.TimeValid THEN VerifiedUtcMs:=NativeClock.UtcMs; ELSE VerifiedUtcMs:=ULINT#0; END_IF;
TimeState:=NativeClock.State;
TimeUncertaintyMs:=NativeClock.UncertaintyMs;
GatewayId:=Bootstrap.GatewayId;
ActiveVersion:=Active.Version;
ActiveMessageId:=Active.MessageId;
StorageGeneration:=Durable.Generation;
LocalRevision:=Durable.LocalRevision;
Managed:=Durable.Managed;
PendingBatches:=QueueCount;
StoredBatches:=CaptureBuffer.StoredBatchesTotal;
DeadBatches:=DeadCount;
CaptureFault:=NOT CaptureBuffer.LayoutValid OR CaptureBuffer.CaptureStopped;
StorageFault:=Store.Error;
LinkFault:=Mqtt.ErrorText;
DiagnosticSummary:=CaptureBuffer.Diagnostics.HmiSummary;
IF NOT Enable THEN StateText:='STOPPED';
ELSIF CaptureFault THEN StateText:='CAPTURE_FAULT';
ELSIF StorageFault THEN StateText:='STORAGE_ERROR';
ELSIF NOT Connected THEN StateText:='CONNECTING';
ELSIF NOT TimeValid THEN StateText:='WAITING_TIME';
ELSIF NOT TelemetryAllowed OR (Active.Version=0) THEN StateText:='WAITING_CONFIG';
ELSE StateText:='READY';
END_IF;
