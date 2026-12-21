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
LogFileBusy:=ScBusy;
FileTurnBusy:=Store.FileTurnBusy OR LogFileBusy;
LogRules:=CONCAT(LogCapability,' v',TO_STRING(CfgVersion,'{0:d}'),' run=',TO_STRING(RunMs,'{0:d}'));
LogRules:=CONCAT(LogRules,' production=',TO_STRING(ProductionMs,'{0:d}'),' alarm=',TO_STRING(AlarmMs,'{0:d}'));
LogProgress:=CONCAT('files=',TO_STRING(ScCount,'{0:d}'),' stored=',TO_STRING(ScAcked,'{0:d}'),' cp=',TO_STRING(CpCommits,'{0:d}'));
LogProgress:=CONCAT(LogProgress,' fault=',TO_STRING(ScFault,'{0:d}'));
