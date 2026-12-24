TargetIdentity := 'NG-HUB-2152-01';
BuildMarker := '"agentVersion":"native-0.8.9-dev.0a11da7442479309"';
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
    AgentCore(LogSimEnable:=TRUE, LogRunFile:=Sim1.LastFile, LogProductionFile:=Sim2.LastFile, LogAlarmFile:=Sim3.LastFile,
        FileTurnGranted:=NOT Logger.Busy AND NOT Sim1.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy, Enable:=AgentEnable, InitialBootstrap:=AgentInitial, StorageStem:='/opt/plcnext/NativeGateway',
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
    FileTurnGranted := NOT AgentCore.FileTurnBusy AND NOT Sim1.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy,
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

Sim1(SimKind:=USINT#1, EnableLogging:=LogEnabled AND (Sim1.LastWrittenSequence<ULINT#120), VerifiedUtcMs:=AgentLogUtcMs, FileTurnGranted:=NOT AgentCore.FileTurnBusy AND NOT Logger.Busy AND NOT Sim2.Busy AND NOT Sim3.Busy);

Sim2(SimKind:=USINT#2, EnableLogging:=LogEnabled AND (Sim2.LastWrittenSequence<ULINT#120), VerifiedUtcMs:=AgentLogUtcMs, FileTurnGranted:=NOT AgentCore.FileTurnBusy AND NOT Logger.Busy AND NOT Sim1.Busy AND NOT Sim3.Busy);

Sim3(SimKind:=USINT#3, EnableLogging:=LogEnabled AND (Sim3.LastWrittenSequence<ULINT#120), VerifiedUtcMs:=AgentLogUtcMs, FileTurnGranted:=NOT AgentCore.FileTurnBusy AND NOT Logger.Busy AND NOT Sim1.Busy AND NOT Sim2.Busy);


(* Preserve the connection and queue summary. Hub owns sim02 periods. *)
IF AgentEnable AND (AgentCore.AgentVersion=AgentVersion) AND (AgentCore.LogCapability='sim02') THEN
    HMI.UiLiveStatus:=CONCAT_WSTRING(HMI.UiLiveStatus," | ");
    HMI.UiLiveStatus:=CONCAT_WSTRING(HMI.UiLiveStatus,TO_WSTRING(AgentCore.LogRules,""));
    HMI.UiLiveStatus:=CONCAT_WSTRING(HMI.UiLiveStatus," | ");
    HMI.UiLiveStatus:=CONCAT_WSTRING(HMI.UiLiveStatus,TO_WSTRING(AgentCore.LogProgress,""));
END_IF;
