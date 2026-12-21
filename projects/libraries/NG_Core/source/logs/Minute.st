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
 MhServer:=LatchedBootstrap.BrokerUri; MhId:='NG-HUB-2152-01-minute01';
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
