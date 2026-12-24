TargetIdentity := 'NG-HUB-2152-01';
BuildMarker := '"agentVersion":"native-0.8.9-dev.7740670992b53a31"';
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
AgentVersion:='native-0.8.9-dev.8dbd76f51664631f';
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
    AgentCore(LogSimEnable:=TRUE, LogRunFile:='', LogProductionFile:='', LogAlarmFile:='',
        FileTurnGranted:=NOT MinWriter.Busy AND NOT Logger.Busy AND NOT Sim1.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy, Enable:=AgentEnable, InitialBootstrap:=AgentInitial, StorageStem:='/opt/plcnext/NativeGateway',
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
    FileTurnGranted := NOT MinWriter.Busy AND NOT AgentCore.FileTurnBusy AND NOT Sim1.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy,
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

(* Preserve the connection and queue summary. Hub owns sim02 periods. *)
IF AgentEnable AND (AgentCore.AgentVersion=AgentVersion) AND (AgentCore.LogCapability='sim02') THEN
    HMI.UiLiveStatus:=CONCAT_WSTRING(HMI.UiLiveStatus," | ");
    HMI.UiLiveStatus:=CONCAT_WSTRING(HMI.UiLiveStatus,TO_WSTRING(AgentCore.LogRules,""));
    HMI.UiLiveStatus:=CONCAT_WSTRING(HMI.UiLiveStatus," | ");
    HMI.UiLiveStatus:=CONCAT_WSTRING(HMI.UiLiveStatus,TO_WSTRING(AgentCore.LogProgress,""));
END_IF;

(* Local RTC, not asserted UTC. Tick at :06 through :56. *)
MinClock(EN:=TRUE);
MinRtc:=MinClock.CDT;
MinTick:=FALSE;
IF MinClock.Q AND (LEFT(MinRtc,3)='DT#') AND (LEN(MinRtc)>=22) THEN
 MinKey:=CONCAT(MID(MinRtc,4,4),MID(MinRtc,2,9),MID(MinRtc,2,12),'_',MID(MinRtc,2,15),MID(MinRtc,2,18));
 MinSecond:=(FIND('0123456789',MID(MinRtc,1,21))-1)*10+FIND('0123456789',MID(MinRtc,1,22))-1;
 IF MinPrev='' THEN MinPrev:=MinKey; END_IF;
 IF (MinKey<>MinPrev) AND (MinPhase<5) THEN
  MinPrev:=MinKey; MinPhase:=MinPhase+1; MinSlot:=0;
  IF MinPhase=1 THEN MinStartMs:=AgentNowMs; END_IF;
  IF MinPhase=5 THEN MinStopMs:=AgentNowMs; ELSE MinKeys[MinPhase]:=MinKey; END_IF;
 END_IF;
 IF (MinPhase>=1) AND (MinPhase<=4) AND (MinSlot<6) AND (MinSecond>=6+MinSlot*10) THEN
  MinSlot:=MinSlot+1;
  IF MinPhase=3 THEN MinSkip:=MinSkip+1;
  ELSIF (MinPhase=2) AND (MinSlot<=2) THEN MinDelay:=MinDelay+1;
  ELSIF ScFault=0 THEN
   MinTick:=TRUE; MinTicks[MinPhase]:=MinTicks[MinPhase]+1;
   MinHold:=MinSlot=6; MinDeadline:=AgentNowMs+ULINT#6500;
  END_IF;
 END_IF;
END_IF;
MinWriter(SimKind:=USINT#4,EnableLogging:=TRUE,MinuteTick:=MinTick,MinuteKey:=MinKey,MinuteRelease:=MinRelease,
 FileTurnGranted:=NOT AgentCore.FileTurnBusy AND NOT Logger.Busy);
MinRelease:=FALSE;
MinWritten:=MinWriter.LastWrittenSequence; MinOpens:=MinWriter.MinuteOpens; MinMiss:=MinWriter.MissedSamples;
ScClient(EN:=(ScNet>0) AND (ScNet<900),strServerUri:=ScServer,strClientId:=ScId,strPersistDir:='',diMaxBufferedMessages:=DINT#0,ENO=>ScReady);
ScClient.Connect(ScNet=10,ScUser,ScPass,ScOptions,ScConnect);
ScClient.StartConsuming(ScNet=20,ScConsume);
ScClient.Subscribe(ScNet=30,ScSub,DINT#1,ScSubscribe);
ScClient.Publish(ScNet=110,ScTopic,ScTx,ScLen,DINT#1,FALSE,ScPublish);
ScMessage:=ScClient.TryConsumeMessage(ScPoll,ScRxTopic,ScRx,ScInfo,ScReceive);
CASE ScNet OF
0:
 ScServer:=Bootstrap.BrokerUri; ScId:='NG-HUB-2152-01-minute01';
 ScTopic:='ng/NG-HUB-2152-01/log'; ScFilter:=CONCAT(ScTopic,'/ack');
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
31: IF ScSubscribe.xDone THEN ScNet:=100; ELSIF ScSubscribe.xError THEN ScNet:=900; END_IF;
100: IF ScWaiting AND (AgentNowMs>=ScRetry) THEN ScNet:=110; ScTimeout:=AgentNowMs+ULINT#10000; END_IF;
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
  IF ScMessage AND ScWaiting AND (ScRxTopic=ScFilter) AND NOT ScInfo.xRetained AND (ScInfo.udiLength<UDINT#512) THEN
   ScDecode(REQ:=FALSE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=TO_INT(ScInfo.udiLength),BUFFER:=ScRx,DST:=ScAck);
   ScDecode(REQ:=TRUE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=TO_INT(ScInfo.udiLength),BUFFER:=ScRx,DST:=ScAck);
   ScExpected:=CONCAT('{"gatewayId":"NG-HUB-2152-01","ruleId":"',ScRule,'","path":"',ScPath,'","generation":"minute01","offset":');
   ScExpected:=CONCAT(ScExpected,TO_STRING(ScOffset,'{0:d}'),',"nextOffset":',TO_STRING(ScEnd,'{0:d}'),',"status":"STORED"}');
   IF ScDecode.Done AND (ScAck=ScExpected) AND (LEN(ScExpected)=TO_INT(ScInfo.udiLength)) AND (ScEnd>ScOffset) THEN
    ScOffsets[ScIndex]:=ScEnd; ScStage:=0; ScWaiting:=FALSE; ScAcked:=ScAcked+1;
   END_IF;
  END_IF;
 ELSIF NOT ScReceive.xBusy THEN ScPoll:=NOT ScPoll; END_IF;
 IF ScReceive.xError OR ScClient.xError THEN ScNet:=900; END_IF;
END_IF;

ScSeek(Execute:=ScStage=20,Handle:=ScHandle,Position:=ScOffset,Mode:=INT#0);
ScRead(Execute:=ScStage=30,Handle:=ScHandle,MaxLength:=ScWant,Buffer:=ScBytes);
ScTell(Execute:=ScStage=40,Handle:=ScHandle);
IF MinWriter.BorrowReady AND ((ScStage=80) OR (ScStage=99)) THEN
 MinRelease:=TRUE; ScFault:=81;
END_IF;
CASE ScStage OF
0:
 IF MinWriter.BorrowReady THEN
  ScIndex:=MinPhase;
  IF MinHold AND (MinWriter.BorrowPath<>CONCAT('/opt/plcnext/custom/test_',MinKey,'.log')) THEN ScIndex:=MinPhase-1; END_IF;
  IF (ScIndex<1) OR (ScIndex>4) THEN ScFault:=1; MinRelease:=TRUE; ScStage:=99;
  ELSE
   ScPath:=MinWriter.BorrowPath; ScRule:='minute';
   ScHandle:=MinWriter.BorrowHandle; ScOffset:=MinWriter.BorrowStart; ScWant:=MinWriter.BorrowLength;
   IF (ScPath<>CONCAT('/opt/plcnext/custom/test_',MinKeys[ScIndex],'.log')) OR (ScOffset<>ScOffsets[ScIndex]) OR (ScWant<1) OR (ScWant>160) THEN
    ScFault:=2; MinRelease:=TRUE; ScStage:=99;
   ELSE ScPaths[ScIndex]:=ScPath; ScStage:=10; END_IF;
  END_IF;
 END_IF;
10:
 IF NOT MinHold THEN ScStage:=20;
 ELSIF MinKey<>MinKeys[ScIndex] THEN
  MinTail:=MinTail+1; MinTailAt:=MinRtc; MinTailPath:=ScPath; ScStage:=20;
 ELSIF AgentNowMs>MinDeadline THEN MinRelease:=TRUE; ScFault:=11; ScStage:=99; END_IF;
20:
 IF ScSeek.Error THEN MinRelease:=TRUE; ScFault:=20; ScStage:=99;
 ELSIF ScSeek.Done THEN ScStage:=30; END_IF;
30:
 IF ScRead.Error THEN MinRelease:=TRUE; ScFault:=30; ScStage:=99;
 ELSIF ScRead.Done THEN ScGot:=TO_INT(ScRead.LengthRead); ScStage:=40; END_IF;
40:
 IF ScTell.Error THEN MinRelease:=TRUE; ScFault:=40; ScStage:=99;
 ELSIF ScTell.Done THEN
  MinRelease:=TRUE; ScEnd:=ScTell.Position;
  IF (ScGot<>ScWant) OR (ScEnd<>ScOffset+ScGot) THEN ScFault:=41; ScStage:=99;
  ELSE MinReads:=MinReads+1; ScStage:=60; ScB64:=''; ScI:=1;
   ScTable:='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  END_IF;
 END_IF;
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
 ScPayload:=CONCAT('{"gatewayId":"NG-HUB-2152-01","generation":"minute01","ruleId":"',ScRule,'","path":"',ScPath,'","offset":',TO_STRING(ScOffset,'{0:d}'));
 ScPayload:=CONCAT(ScPayload,',"nextOffset":',TO_STRING(ScEnd,'{0:d}'),',"dataBase64":"',ScB64,'"}');
 ScLen:=TO_UDINT(LEN(ScPayload)); ScStage:=70;
 END_IF;
70:
 ScEncode(REQ:=FALSE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=LEN(ScPayload),SRC:=ScPayload,BUFFER:=ScTx);
 ScEncode(REQ:=TRUE,BUF_FORMAT:=FALSE,BUF_OFFS:=0,BUF_CNT:=LEN(ScPayload),SRC:=ScPayload,BUFFER:=ScTx);
 IF ScEncode.Done THEN ScWaiting:=TRUE; ScRetry:=0; ScStage:=80; ELSE ScFault:=70; ScStage:=99; END_IF;
END_CASE;
