TargetIdentity := 'NG-HUB-2152-01';
BuildMarker := '"agentVersion":"native-0.8.9-dev.2031ac7b445db032"';
// Only the primary cyclic task calls either file owner. It gives an in-flight
// record or store operation the task until that owner has closed its file.
Bootstrap.GatewayId := 'NG-HUB-2152-01';
Bootstrap.ClientId := Bootstrap.GatewayId;
Bootstrap.BrokerUri := 'tcp://broker.invalid:1883';

AgentEnable:=GatewayEnabled;
AgentInitial:=Bootstrap;
AgentMinimumStoredVersion:=ULINT#47;
AgentUtcFromCore:=TRUE;
IF NOT DirectoryInitialized AND (Logger.ActiveDirectory <> '') THEN
    DirectoryDraft := Logger.ActiveDirectory;
    DirectoryInitialized := TRUE;
END_IF;

IF DirectoryAction <> USINT#0 THEN
    IF (LogDirectoryRequestId = Logger.DirectoryAckId) AND DirectoryInitialized THEN
        CASE DirectoryAction OF
            1, 2:
                LogRequestedDirectory := DirectoryDraft;
                LogUseDefaultDirectory := DirectoryAction = USINT#2;
                LogDirectoryRequestId := LogDirectoryRequestId + UDINT#1;
        END_CASE;
        DirectoryAction := USINT#0;
    END_IF;
END_IF;



// Local test installation only. No authentication or exclusive-user assertion.
AgentNowMs:=GET_MICROSECONDS(TRUE) / ULINT#1000;
AgentVersion:='native-0.8.9-dev.165feb3a5fb2b4f6';
AgentCanEdit:=LocalTestEnabled AND AgentEnable AND AgentCore.Ready
    AND AgentCore.SnapshotValid AND NOT AgentCore.StorageFault AND NOT AgentCore.StartupFault
    AND NOT AgentCore.CaptureFault AND NOT AgentCore.StoreNeedsMigration
    AND (AgentCore.InterfaceVersion=UINT#22) AND (AgentPanel.InterfaceVersion=UINT#21)
    AND (AgentCore.AgentVersion=AgentVersion) AND (AgentCore.GatewayId=Bootstrap.GatewayId)
    AND (AgentCore.SnapshotBroker.GatewayId=Bootstrap.GatewayId)
    AND (AgentCore.SnapshotBroker.BrokerUri=Bootstrap.BrokerUri)
    AND (AgentCore.SnapshotBroker.ClientId=Bootstrap.ClientId);
IF AgentCanEdit THEN
    IF AgentSessionId=ULINT#0 THEN AgentSessionId:=MAX(ULINT#1,AgentNowMs); END_IF;
    AgentPermitUntilMs:=AgentNowMs+ULINT#30000;
ELSE
    AgentSessionId:=ULINT#0; AgentPermitUntilMs:=ULINT#0;
END_IF;
AgentBrokerPermit:=AgentCanEdit;
AgentClearPermit:=FALSE;
AgentAllowDelivery:=AgentCanEdit AND (AgentOwner=AgentSessionId) AND NOT AgentClear
    AND (AgentExpectedGeneration=AgentCore.SnapshotGeneration)
    AND (((AgentOpcode=USINT#1) AND NOT AgentCore.Managed AND TestDraftAllowed)
        OR (AgentOpcode=USINT#2)
        OR ((AgentOpcode=USINT#3) AND (AgentBroker.GatewayId=Bootstrap.GatewayId)
            AND (AgentBroker.ClientId=Bootstrap.ClientId)
            AND (AgentBroker.BrokerUri=Bootstrap.BrokerUri)
            AND (AgentBroker.UserName=AgentCore.SnapshotBroker.UserName)
            AND (AgentBroker.Password='') AND (AgentBroker.UtcOffsetMinutes>=-840)
            AND (AgentBroker.UtcOffsetMinutes<=840)));
IF NOT AgentCanEdit THEN
    HMI.Password:=''; AgentBroker.Password:=''; AgentOwner:=ULINT#0;
    AgentReason:='DISALLOWED';
END_IF;
    AgentInitial.GatewayId:='NG-HUB-2152-01';
    AgentCore(FileTurnGranted:=NOT ScBusy AND NOT Logger.Busy AND NOT Sim1.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy, Enable:=AgentEnable, InitialBootstrap:=AgentInitial, StorageStem:='/opt/plcnext/NativeGateway',
        RequireExistingStore:=TRUE, MinimumStoredVersion:=AgentMinimumStoredVersion,
        AllowMaintenance:=AgentAllowDelivery, AllowIdentityChange:=AgentAllowDelivery AND FALSE,
        AllowReset:=AgentAllowDelivery AND FALSE,
        CommandId:=AgentCommand, Opcode:=AgentOpcode, ExpectedGeneration:=AgentExpectedGeneration,
        ManagedRequest:=AgentNewMode, ClearLocalOnSwitch:=AgentClear AND AgentClearPermit,
        RequestedConfig:=AgentRequested, RequestedBroker:=AgentBroker);
AgentSampledAt:=AgentNowMs;
AgentLogUtcMs:=ULINT#0;
AgentNowMs:=GET_MICROSECONDS(TRUE)/ULINT#1000;
IF AgentUtcFromCore AND AgentEnable AND AgentCore.Running AND AgentCore.TimeValid
    AND (AgentCore.VerifiedUtcMs>ULINT#0) AND (AgentSampledAt>ULINT#0)
    AND (AgentNowMs>=AgentSampledAt) AND (AgentNowMs<=AgentSampledAt+ULINT#500) THEN
    AgentLogUtcMs:=AgentCore.VerifiedUtcMs;
END_IF;
Logger(
    EnableLogging := LogEnabled,
    MigrationFloorBytes := UDINT#2097152,
    VerifiedUtcMs := AgentLogUtcMs,
    FileTurnGranted := NOT ScBusy AND NOT AgentCore.FileTurnBusy AND NOT Sim1.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy,
    DirectoryDraft := LogRequestedDirectory,
    DirectoryRequestId := LogDirectoryRequestId,
    UseDefaultDirectory := LogUseDefaultDirectory
);

ActiveDirectoryStatus := Logger.ActiveDirectory;
LastWriteSummary := CONCAT(Logger.LastWriteTimestamp, CONCAT(' ', Logger.LastWriteQuality));
LastWriteSummary := CONCAT(LastWriteSummary, CONCAT(' seq=', TO_STRING(Logger.LastWrittenSequence, '{0:d}')));
LogStatusSummary := CONCAT(Logger.DirectoryResult, CONCAT(' / ', Logger.LogResult));
LogStatusSummary := CONCAT(LogStatusSummary, CONCAT(' dirErr=', TO_STRING(Logger.LastDirectoryError, '{0:d}')));
LogStatusSummary := CONCAT(LogStatusSummary, CONCAT(' error=', TO_STRING(Logger.LastFileError, '{0:d}')));
LogStatusSummary := CONCAT(LogStatusSummary, CONCAT(' missed=', TO_STRING(Logger.MissedSamples, '{0:d}')));
GatewayStatusSummary := CONCAT(AgentCore.GatewayId, CONCAT(' ', AgentCore.StateText));
GatewayStatusSummary := CONCAT(GatewayStatusSummary, CONCAT(' mqtt=', TO_STRING(AgentCore.Connected, '{0}')));
GatewayStatusSummary := CONCAT(GatewayStatusSummary, CONCAT(' time=', TO_STRING(AgentCore.TimeValid, '{0}')));
GatewayQueueSummary := CONCAT('pending=', TO_STRING(AgentCore.PendingBatches, '{0:d}'));
GatewayQueueSummary := CONCAT(GatewayQueueSummary, CONCAT(' stored=', TO_STRING(AgentCore.StoredBatches, '{0:d}')));
GatewayQueueSummary := CONCAT(GatewayQueueSummary, CONCAT(' published=', TO_STRING(AgentCore.PublishedBatches, '{0:d}')));

CustomerStatus.ActiveDirectory := ActiveDirectoryStatus;
CustomerStatus.LastWriteSummary := LastWriteSummary;
CustomerStatus.LogStatusSummary := LogStatusSummary;
CustomerStatus.GatewayStatusSummary := GatewayStatusSummary;
CustomerStatus.GatewayQueueSummary := GatewayQueueSummary;

AgentTransactionBusy:=Logger.Busy OR AgentCore.FileBusy OR NOT AgentCore.Ready
    OR NOT AgentCore.SnapshotValid OR (AgentCommand<>AgentCore.CommandAckId);
IF AgentCore.SnapshotValid THEN
    AgentView:=AgentCore.SnapshotConfig;
    AgentViewBroker.GatewayId:=AgentCore.SnapshotBroker.GatewayId;
    AgentViewBroker.ClientId:=AgentCore.SnapshotBroker.ClientId;
    AgentViewBroker.BrokerUri:=AgentCore.SnapshotBroker.BrokerUri;
    AgentViewBroker.UtcOffsetMinutes:=AgentCore.SnapshotBroker.UtcOffsetMinutes;
    AgentViewBroker.UserName:=''; AgentViewBroker.Password:='';
    AgentMeters:=AgentCore.SnapshotMeters;
    AgentSamples:=AgentCore.SnapshotSamples;
END_IF;
TestRejected:=(GW_Nav=9) OR (GW_Nav=10) OR (GW_Nav=12) OR (GW_Nav=13)
    OR (GW_Nav=67) OR (GW_Nav=69) OR (GW_Nav=70) OR GW_RemoveDevice OR GW_RemovePoint
    OR HMI.RemoveDevice OR HMI.RemovePoint OR (HMI.UserName<>'') OR (HMI.Password<>'')
    OR (HMI.Navigation='DNEW') OR (HMI.Navigation='PNEW') OR (HMI.Navigation='DDEL')
    OR (HMI.Navigation='PDEL') OR (HMI.Navigation='MODECLEAR') OR (HMI.Navigation='RESETCOMMIT');
HMI.UserName:=''; HMI.Password:='';
IF TestRejected THEN
    GW_Nav:=0; GW_RemoveDevice:=FALSE; GW_RemovePoint:=FALSE; GW_SaveBroker:=FALSE;
    HMI.RemoveDevice:=FALSE; HMI.RemovePoint:=FALSE; HMI.Navigation:=''; HMI.SaveBroker:=FALSE;
END_IF;
AgentPanel(MaintenanceAuthorized:=AgentCanEdit, IdentityAuthorized:=FALSE AND AgentBrokerPermit, ResetAuthorized:=FALSE,
    Busy:=AgentTransactionBusy, StoreBusy:=AgentTransactionBusy, Managed:=AgentCore.Managed,
    LocalRevision:=AgentCore.LocalRevision, NowMs:=AgentNowMs,
    SessionId:=AgentSessionId, PermitUntilMs:=AgentPermitUntilMs,
    CommandId:=AgentCommand, CommandAckId:=AgentCore.CommandAckId, CommandResult:=AgentCore.CommandResult,
    ClearAuthorized:=AgentClearPermit, BrokerAuthorized:=AgentBrokerPermit, AgentVersion:=AgentVersion,
    GW_Load:=GW_Load, GW_LoadPoint:=GW_LoadPoint, GW_SaveDevice:=GW_SaveDevice,
    GW_SavePoint:=GW_SavePoint, GW_RemoveDevice:=GW_RemoveDevice, GW_RemovePoint:=GW_RemovePoint,
    GW_Apply:=GW_Apply, GW_SaveBroker:=GW_SaveBroker, GW_Nav:=GW_Nav,
    Hmi:=HMI, Active:=AgentView, Bootstrap:=AgentViewBroker, States:=AgentMeters, Samples:=AgentSamples);

IF (AgentCore.CommandAckId=AgentCommand) AND (AgentCommand>AgentLastAck) THEN
    AgentLastAck:=AgentCommand;
    IF AgentCanEdit AND (AgentOwner=AgentSessionId) THEN
        AgentReason:=AgentCore.CommandResult;
        HMI.Status:=AgentReason;
    END_IF;
    AgentBroker.Password:=''; AgentOwner:=ULINT#0;
END_IF;
IF AgentCanEdit AND NOT TestRejected AND NOT AgentTransactionBusy AND (AgentCommand<ULINT#18446744073709551615) THEN
    AgentOpcode:=USINT#0; AgentClear:=FALSE;
    IF AgentPanel.Submit AND NOT AgentCore.Managed THEN
        TestDraftAllowed:=(AgentPanel.Draft.DeviceCount=AgentView.DeviceCount)
            AND (AgentPanel.Draft.PointCount=AgentView.PointCount)
            AND (AgentPanel.Draft.enabled=AgentView.enabled)
            AND (AgentView.DeviceCount>=1) AND (AgentView.DeviceCount<=50)
            AND (AgentView.PointCount>=1) AND (AgentView.PointCount<=320);
        IF TestDraftAllowed THEN
            FOR TestIndex:=1 TO AgentView.DeviceCount DO
                TestDraftAllowed:=TestDraftAllowed
                    AND (AgentPanel.Draft.Devices[TestIndex].deviceId=AgentView.Devices[TestIndex].deviceId)
                    AND (AgentPanel.Draft.Devices[TestIndex].host=AgentView.Devices[TestIndex].host)
                    AND (AgentPanel.Draft.Devices[TestIndex].port=AgentView.Devices[TestIndex].port)
                    AND (AgentPanel.Draft.Devices[TestIndex].unitId=AgentView.Devices[TestIndex].unitId)
                    AND (AgentPanel.Draft.Devices[TestIndex].PointStart=AgentView.Devices[TestIndex].PointStart)
                    AND (AgentPanel.Draft.Devices[TestIndex].PointCount=AgentView.Devices[TestIndex].PointCount);
            END_FOR;
            FOR TestIndex:=1 TO AgentView.PointCount DO
                TestDraftAllowed:=TestDraftAllowed
                    AND (AgentPanel.Draft.Points[TestIndex].pointId=AgentView.Points[TestIndex].pointId);
            END_FOR;
        END_IF;
        IF TestDraftAllowed THEN AgentRequested:=AgentPanel.Draft; AgentOpcode:=USINT#1;
        ELSE TestRejected:=TRUE; END_IF;
    ELSIF AgentPanel.SubmitMode AND NOT AgentPanel.ClearConfig THEN
        AgentNewMode:=AgentPanel.NewManaged; AgentOpcode:=USINT#2;
    ELSIF AgentPanel.SubmitBroker THEN
        IF AgentBrokerPermit AND (AgentPanel.NewBroker.GatewayId=Bootstrap.GatewayId)
            AND (AgentPanel.NewBroker.BrokerUri=Bootstrap.BrokerUri)
            AND (AgentPanel.NewBroker.ClientId=Bootstrap.ClientId)
            AND (AgentPanel.NewBroker.Password='') AND (AgentPanel.NewBroker.UserName='')
            AND (AgentPanel.NewBroker.UtcOffsetMinutes>=-840) AND (AgentPanel.NewBroker.UtcOffsetMinutes<=840) THEN
            AgentBroker:=AgentCore.SnapshotBroker;
            AgentBroker.Password:='';
            AgentBroker.UtcOffsetMinutes:=AgentPanel.NewBroker.UtcOffsetMinutes;
            AgentOpcode:=USINT#3;
        ELSE TestRejected:=TRUE; END_IF;
    ELSIF AgentPanel.SubmitMode OR AgentPanel.SubmitReset THEN TestRejected:=TRUE;
    END_IF;
    IF AgentOpcode<>USINT#0 THEN
        AgentOwner:=AgentSessionId; AgentExpectedGeneration:=AgentCore.SnapshotGeneration;
        AgentCommand:=AgentCommand+ULINT#1; AgentReason:='PENDING'; HMI.Status:=AgentReason;
    END_IF;
END_IF;
AgentValid:=AgentEnable AND AgentCore.Ready AND AgentCore.SnapshotValid
    AND NOT AgentCore.StartupFault AND NOT AgentCore.StorageFault AND NOT AgentCore.CaptureFault;
HMI.AgentVersion:=AgentVersion;
HMI.GatewayId:=AgentCore.GatewayId;
HMI.Managed:=AgentCore.Managed;
HMI.LocalChanges:=AgentCore.SnapshotLocalChanges;
HMI.ActiveVersion:=TO_STRING(AgentCore.ActiveVersion,'{0:d}');
HMI.ActiveMessageId:=AgentCore.ActiveMessageId;
HMI.LocalRevision:=TO_STRING(AgentCore.LocalRevision,'{0:d}');
HMI.HubBaselineVersion:=TO_STRING(AgentCore.SnapshotHubVersion,'{0:d}');
HMI.ConfigResult:=AgentCore.ConfigResult;
HMI.PublishedBatches:=AgentCore.PublishedBatches;
HMI.ProtocolStatus:=CONCAT(AgentCore.StateText,CONCAT(' time=',TO_STRING(AgentCore.TimeState,'{0:d}')));
HMI.ProtocolStatus:=CONCAT(HMI.ProtocolStatus,CONCAT(' uncertainty_ms=',TO_STRING(AgentCore.TimeUncertaintyMs,'{0:d}')));
HMI.ResourceStatus:=AgentCore.DiagnosticSummary;
HMI.InvalidAcks:=AgentCore.InvalidAcks;
HMI.ConfirmedBatches:=TO_UDINT(MIN(AgentCore.StoredBatches,ULINT#4294967295));
IF AgentValid THEN HMI.Dropped:=TO_STRING(AgentCore.Dropped,'{0:d}'); ELSE HMI.Dropped:='N/A'; END_IF;
HMI.LastValue:=''; HMI.LastTimestamp:=''; HMI.LastQuality:='UNKNOWN'; HMI.DeviceStatus:='UNCONFIGURED';
IF NOT AgentEnable THEN HMI.Connection:='DISABLED';
ELSIF AgentCore.StartupFault THEN HMI.Connection:='STARTUP_ERROR';
ELSIF AgentCore.StorageFault THEN HMI.Connection:='STORAGE_ERROR';
ELSIF AgentCore.CaptureFault THEN HMI.Connection:='CAPTURE_ERROR';

ELSIF NOT AgentCore.Ready THEN HMI.Connection:='STARTING';
ELSIF NOT AgentCore.SnapshotValid THEN HMI.Connection:='NO_SNAPSHOT';
ELSIF AgentCore.LinkFault<>'' THEN HMI.Connection:=LEFT(AgentCore.LinkFault,24);
ELSIF AgentCore.Connected THEN HMI.Connection:='CONNECTED';
ELSE HMI.Connection:='DISCONNECTED'; END_IF;
IF AgentValid THEN
    HMI.QueueCount:=TO_STRING(AgentCore.PendingBatches,'{0:d}');
    HMI.DeadBatches:=TO_STRING(AgentCore.DeadBatches,'{0:d}');
    HMI.DeviceCount:=TO_STRING(AgentView.DeviceCount,'{0:d}');
    HMI.TotalPoints:=TO_STRING(AgentView.PointCount,'{0:d}');
    IF NG_Range(HMI.DeviceIndex,1,50,TRUE) AND NG_Range(HMI.PointIndex,1,32,TRUE) THEN
        AgentDevice:=TO_INT(HMI.DeviceIndex); AgentPoint:=TO_INT(HMI.PointIndex);
        IF (AgentDevice>=1) AND (AgentDevice<=50) AND (AgentDevice<=AgentView.DeviceCount) THEN
            IF (AgentPoint>=1) AND (AgentPoint<=AgentView.Devices[AgentDevice].PointCount) THEN
                AgentIndex:=AgentView.Devices[AgentDevice].PointStart+AgentPoint-1;
                IF (AgentIndex>=1) AND (AgentIndex<=320) AND (AgentIndex<=AgentView.PointCount) THEN
                    HMI.DeviceStatus:=AgentMeters[AgentDevice].StateText;
                    IF (AgentSamples[AgentIndex].Timestamp>ULINT#0) AND AgentCore.TimeValid THEN
                        HMI.LastTimestamp:=TO_STRING(AgentSamples[AgentIndex].Timestamp,'{0:d}');
                        HMI.LastValue:=TO_STRING(AgentSamples[AgentIndex].Value,'{0:F6}');
                        HMI.LastQuality:=AgentSamples[AgentIndex].Quality;
                        IF NOT AgentSamples[AgentIndex].Fresh THEN HMI.LastQuality:='STALE'; END_IF;
                    END_IF;
                END_IF;
            END_IF;
        END_IF;
    END_IF;
ELSE
    HMI.QueueCount:='N/A'; HMI.DeviceCount:='N/A'; HMI.TotalPoints:='N/A'; HMI.DeadBatches:='N/A';
    HMI.LastQuality:='STALE'; HMI.DeviceStatus:='UNAVAILABLE';
    HMI.ActiveVersion:='N/A'; HMI.LocalRevision:='N/A'; HMI.HubBaselineVersion:='N/A';
END_IF;
HMI.UiConnection:=NG_UiText(HMI.Connection,HMI.English);
HMI.UiQuality:=NG_UiText(HMI.LastQuality,HMI.English);
IF NOT AgentCanEdit THEN HMI.UiMaintenance:=NG_UiText('DISALLOWED',HMI.English);
ELSIF NOT AgentValid THEN HMI.UiMaintenance:=NG_UiText(HMI.Connection,HMI.English);
ELSIF AgentCore.Managed THEN HMI.UiMaintenance:=NG_UiText('Hub owns configuration. Local maintenance requires manual confirmation.',HMI.English);
ELSE HMI.UiMaintenance:=NG_UiText('Local maintenance active. Hub configuration is locked until you return ownership.',HMI.English); END_IF;
HMI.Persistence:=CONCAT('generation=',TO_STRING(AgentCore.StorageGeneration,'{0:d}'));
IF NOT AgentEnable THEN HMI.Persistence:='DISABLED';
ELSIF AgentCore.StorageFault THEN HMI.Persistence:='STORAGE_ERROR';
ELSIF AgentCore.FileBusy THEN HMI.Persistence:='PERSISTING';
ELSIF NOT AgentValid THEN HMI.Persistence:='UNAVAILABLE'; END_IF;
AgentCommandText:=CONCAT('cmd=',TO_STRING(AgentCommand,'{0:d}'));
AgentCommandText:=CONCAT(AgentCommandText,CONCAT(' ack=',TO_STRING(AgentLastAck,'{0:d}')));
AgentCommandText:=CONCAT(AgentCommandText,CONCAT(' ',AgentReason));
HMI.UiPersistence:=TO_WSTRING(CONCAT(HMI.Persistence,CONCAT(' ',AgentCommandText)),"");
HMI.UiLiveStatus:=TO_WSTRING(CONCAT(HMI.Connection,CONCAT(' queue=',HMI.QueueCount)),"");
HMI.UiStatus:=NG_UiText(HMI.Status,HMI.English);

// AgentVersion is supplied by the same public core instance as the heartbeat.
IF AgentCore.InterfaceVersion<>UINT#22 OR AgentPanel.InterfaceVersion<>UINT#21 THEN
    HMI.AgentVersion:='INTERFACE_MISMATCH'; HMI.Status:='INTERFACE_MISMATCH';
ELSIF AgentCore.AgentVersion<>AgentVersion THEN
    HMI.AgentVersion:='VERSION_MISMATCH'; HMI.Status:='VERSION_MISMATCH';
ELSE
    HMI.AgentVersion:=AgentCore.AgentVersion;
END_IF;
HMI.ReceivedConfigs:=AgentCore.ReceivedConfigs;
IF AgentValid THEN
    IF AgentCore.TimeValid THEN
        HMI.ProtocolStatus:=CONCAT(HMI.ProtocolStatus,CONCAT(' age_ms=',TO_STRING(AgentCore.SyncAgeMs,'{0:d}')));
        HMI.ProtocolStatus:=CONCAT(HMI.ProtocolStatus,CONCAT(' basis=',AgentCore.TimeBasis));
    ELSE HMI.ProtocolStatus:=CONCAT(HMI.ProtocolStatus,' UTC_UNVERIFIED'); END_IF;
    IF AgentCanEdit AND AgentCore.Managed AND NOT AgentCore.HasHubBaseline AND AgentCore.SnapshotLocalChanges THEN
        HMI.UiMaintenance:=NG_UiText('Waiting for initial Hub configuration.',HMI.English);
    END_IF;
    IF AgentCore.Connected AND NOT AgentCore.TelemetryAllowed THEN
        HMI.UiLiveStatus:=NG_UiText('Local changes active. Acquisition continues; Hub data reporting is paused.',HMI.English);
    END_IF;
    IF AgentCore.StoreNeedsMigration AND NOT AgentCore.StorageFault THEN
        HMI.Persistence:='MIGRATION_REQUIRED';
        HMI.UiPersistence:=TO_WSTRING(CONCAT(HMI.Persistence,CONCAT(' ',AgentCommandText)),"");
    END_IF;
END_IF;
HMI.UiStatus:=NG_UiText(HMI.Status,HMI.English);

HMI.UserName:=''; HMI.Password:='';
IF TestRejected THEN
    HMI.Status:='TEST_POLICY_REJECTED'; HMI.UiStatus:=NG_UiText(HMI.Status,HMI.English);
END_IF;

Sim1(SimKind:=USINT#1, EnableLogging:=LogEnabled AND (Sim1.LastWrittenSequence<ULINT#120), VerifiedUtcMs:=AgentLogUtcMs, FileTurnGranted:=NOT ScBusy AND NOT AgentCore.FileTurnBusy AND NOT Logger.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy);

Sim2(SimKind:=USINT#2, EnableLogging:=LogEnabled AND (Sim2.LastWrittenSequence<ULINT#120), VerifiedUtcMs:=AgentLogUtcMs, FileTurnGranted:=NOT ScBusy AND NOT AgentCore.FileTurnBusy AND NOT Logger.Busy AND NOT Sim1.Busy AND NOT Sim3.Busy);

Sim3(SimKind:=USINT#3, EnableLogging:=LogEnabled AND (Sim3.LastWrittenSequence<ULINT#120), VerifiedUtcMs:=AgentLogUtcMs, FileTurnGranted:=NOT ScBusy AND NOT AgentCore.FileTurnBusy AND NOT Logger.Busy AND NOT Sim1.Busy AND NOT Sim2.Busy);

IF (Sim1.LastWrittenSequence>0) AND (Sim1.LastFile<>'') AND (ScCount<30) THEN
 ScFound:=FALSE;
 FOR ScJ:=1 TO ScCount DO IF ScPaths[ScJ]=Sim1.LastFile THEN ScFound:=TRUE; END_IF; END_FOR;
 IF NOT ScFound THEN ScCount:=ScCount+1; ScPaths[ScCount]:=Sim1.LastFile; ScRules[ScCount]:='run'; END_IF;
END_IF;

IF (Sim2.LastWrittenSequence>0) AND (Sim2.LastFile<>'') AND (ScCount<30) THEN
 ScFound:=FALSE;
 FOR ScJ:=1 TO ScCount DO IF ScPaths[ScJ]=Sim2.LastFile THEN ScFound:=TRUE; END_IF; END_FOR;
 IF NOT ScFound THEN ScCount:=ScCount+1; ScPaths[ScCount]:=Sim2.LastFile; ScRules[ScCount]:='production'; END_IF;
END_IF;

IF (Sim3.LastWrittenSequence>0) AND (Sim3.LastFile<>'') AND (ScCount<30) THEN
 ScFound:=FALSE;
 FOR ScJ:=1 TO ScCount DO IF ScPaths[ScJ]=Sim3.LastFile THEN ScFound:=TRUE; END_IF; END_FOR;
 IF NOT ScFound THEN ScCount:=ScCount+1; ScPaths[ScCount]:=Sim3.LastFile; ScRules[ScCount]:='alarm'; END_IF;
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
 ScServer:=Bootstrap.BrokerUri; ScId:='NG-HUB-2152-01-sim02';
 ScTopic:='ng/NG-HUB-2152-01/log'; ScFilter:=CONCAT(ScTopic,'/ack'); CfgTopic:=CONCAT(ScTopic,'/config'); CfgReply:=CONCAT(CfgTopic,'/ack'); CfgNext:=0;
 ScOptions.diConnectTimeout:=5; ScOptions.diKeepAliveInterval:=20;
 ScOptions.xCleanSession:=TRUE; ScOptions.diMqttVersion:=4; ScOptions.diMaxInflight:=4;
 ScNet:=5; ScTimeout:=AgentNowMs+ULINT#20000;
5: IF ScReady THEN ScNet:=10; END_IF;
10: ScNet:=11;
11: IF ScConnect.xDone THEN ScNet:=20; ELSIF ScConnect.xError THEN ScNet:=900; END_IF;
20: ScNet:=21;
21: IF ScConsume.xDone THEN ScSub:=ScFilter; ScNet:=30; ELSIF ScConsume.xError THEN ScNet:=900; END_IF;
29: ScNet:=30;
30: ScNet:=31;
31: IF ScSubscribe.xDone THEN IF ScSub=ScFilter THEN ScSub:=CfgTopic; ScNet:=29; ELSE ScNet:=100; END_IF; ELSIF ScSubscribe.xError THEN ScNet:=900; END_IF;
100: IF AgentNowMs>=CfgNext THEN
 CfgStatus:='READY'; IF CfgVersion>0 THEN CfgStatus:='APPLIED'; END_IF;
 CfgOut:=CONCAT('{"gatewayId":"NG-HUB-2152-01","profile":"sim02","version":',TO_STRING(CfgVersion,'{0:d}'),',"status":"',CfgStatus,'","message":"SIM_ONLY","run":',TO_STRING(RunMs,'{0:d}'));
 CfgOut:=CONCAT(CfgOut,',"production":',TO_STRING(ProductionMs,'{0:d}'),',"alarm":',TO_STRING(AlarmMs,'{0:d}'),'}');
 CfgEncode(REQ:=FALSE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=LEN(CfgOut),SRC:=CfgOut,BUFFER:=CfgTx);
 CfgEncode(REQ:=TRUE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=LEN(CfgOut),SRC:=CfgOut,BUFFER:=CfgTx);
 IF CfgEncode.Done THEN ScNet:=120; ScTimeout:=AgentNowMs+ULINT#10000; CfgNext:=AgentNowMs+ULINT#10000; END_IF;
ELSIF ScWaiting AND (AgentNowMs>=ScRetry) THEN ScNet:=110; ScTimeout:=AgentNowMs+ULINT#10000; END_IF;
120: ScNet:=121;
121: IF ScPublish.xDone THEN ScNet:=100; CfgSent:=CfgSent+1; ELSIF ScPublish.xError THEN ScNet:=900; END_IF;
110: ScNet:=111; ScSent:=ScSent+1;
111: IF ScPublish.xDone THEN ScNet:=100; ScRetry:=AgentNowMs+ULINT#5000;
 ELSIF ScPublish.xError THEN ScNet:=900; END_IF;
900: ScPoll:=FALSE; ScTimeout:=AgentNowMs+ULINT#3000; ScNet:=901;
901: IF NOT ScReady AND NOT ScClient.xBusy AND (AgentNowMs>=ScTimeout) THEN ScNet:=0; END_IF;
END_CASE;
IF (ScNet>0) AND (ScNet<900) AND (ScNet<>100) AND (AgentNowMs>ScTimeout) THEN ScNet:=900; END_IF;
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
 IF NOT ScWaiting AND NOT AgentCore.FileTurnBusy AND NOT Logger.Busy AND NOT Sim1.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy AND (ScCount>0) AND (AgentNowMs>=ScNext) THEN
  IF CpSave THEN ScBusy:=TRUE; ScStage:=201;
  ELSE
   ScIndex:=ScIndex+1; IF ScIndex>ScCount THEN ScIndex:=1; END_IF;
   ScPath:=ScPaths[ScIndex]; ScRule:=ScRules[ScIndex]; ScOffset:=ScOffsets[ScIndex];
   GlRoot:='/opt/plcnext/custom/';
   GlDay:=CONCAT('Sim02Production-',MID('2026-12-21T08:15:00',10,1),'.log');
   GlHour:=CONCAT('Sim02Alarm-',MID('2026-12-21T08:15:00',10,1),'-',MID('2026-12-21T08:15:00',2,12),'.log');
   GlTemplate:=(GlDay='Sim02Production-2026-12-21.log') AND (GlHour='Sim02Alarm-2026-12-21-08.log');
   GlOk:=FALSE;
   IF (FIND(ScPath,GlRoot)=1) AND (LEN(ScPath)>LEN(GlRoot)) AND (LEN(ScPath)<=70) THEN
    GlBase:=MID(ScPath,LEN(ScPath)-LEN(GlRoot),LEN(GlRoot)+1);
    GlFull:=CONCAT(GlRoot,GlBase);
    GlOk:=(GlFull=ScPaths[ScIndex]) AND (FIND(GlBase,'/')=0) AND (FIND(GlBase,'..')=0) AND (FIND(GlBase,'Sim02')=1);
   END_IF;
   GlPat:='Sim02R?n.log';
   IF ScRule='production' THEN GlPat:='Sim02Production-*.log'; END_IF;
   IF ScRule='alarm' THEN GlPat:='Sim02Alarm-?*.log'; END_IF;
   IF GlProbe=0 THEN GlPat:='Sim02*.csv'; END_IF;
   IF GlProbe=1 THEN GlPat:='Sim02?un.csv'; END_IF;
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
   IF GlProbe<2 THEN
    IF GlOk THEN GlFault:=TRUE; ELSE GlDenied:=GlDenied+1; END_IF;
    GlProbe:=GlProbe+1; GlOk:=FALSE;
   END_IF;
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
   IF GlOk AND (ScPeriod>0) AND (AgentNowMs>=ScDue[ScIndex]) THEN
    ScBusy:=TRUE; ScGot:=0;
    IF NOT CpLoaded[ScIndex] THEN ScStage:=201;
    ELSE ScStage:=10; ScDue[ScIndex]:=AgentNowMs+TO_ULINT(ScPeriod); ScPolls[ScIndex]:=ScPolls[ScIndex]+1; END_IF;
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
