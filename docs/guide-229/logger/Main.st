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



// These local, non-EHMI inputs require a trusted, authenticated host session.
// They default to FALSE/zero. Supplying an HMI tag as a permit is unsupported.
AgentNowMs:=GET_MICROSECONDS(TRUE) / ULINT#1000;
AgentVersion:='native-0.8.9-dev.165feb3a5fb2b4f6';
AgentCanEdit:=(AgentCore.InterfaceVersion=UINT#22)
    AND (AgentPanel.InterfaceVersion=UINT#21) AND (AgentCore.AgentVersion=AgentVersion) AND AgentEnable AND AgentSessionAuthorized AND AgentExclusiveSession AND AgentMaintenancePermit
    AND (AgentSessionId<>ULINT#0) AND (AgentPermitUntilMs>AgentNowMs)
    AND (AgentPermitUntilMs<=AgentNowMs+ULINT#300000)
    AND (AgentPriorSession=AgentSessionId);
AgentPriorSession:=AgentSessionId;
AgentAllowDelivery:=AgentCanEdit AND (AgentOwner=AgentSessionId)
    AND ((AgentOpcode<>USINT#3) OR (AgentBrokerPermit AND
         ((AgentBroker.GatewayId=AgentViewBroker.GatewayId) OR AgentIdentityPermit)))
    AND ((AgentOpcode<>USINT#4) OR AgentResetPermit)
    AND (NOT AgentClear OR AgentClearPermit);
IF NOT AgentCanEdit THEN
    HMI.Password:=''; AgentBroker.Password:=''; AgentOwner:=ULINT#0;
    AgentReason:='DISALLOWED';
END_IF;
    AgentCore(FileTurnGranted:=NOT Logger.Busy, Enable:=AgentEnable, InitialBootstrap:=AgentInitial, StorageStem:=AgentStorageStem, RequireExistingStore:=AgentRequireExistingStore, MinimumStoredVersion:=AgentMinimumStoredVersion,
        AllowMaintenance:=AgentAllowDelivery, AllowIdentityChange:=AgentAllowDelivery AND AgentIdentityPermit,
        AllowReset:=AgentAllowDelivery AND AgentResetPermit,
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
    MigrationFloorBytes := UDINT#524288,
    VerifiedUtcMs := AgentLogUtcMs,
    FileTurnGranted := NOT AgentCore.FileTurnBusy,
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
CustomerStatus.ActiveDirectory := ActiveDirectoryStatus;
CustomerStatus.LastWriteSummary := LastWriteSummary;
CustomerStatus.LogStatusSummary := LogStatusSummary;

AgentTransactionBusy:=Logger.Busy OR AgentCore.FileBusy OR NOT AgentCore.Ready
    OR NOT AgentCore.SnapshotValid OR (AgentCommand<>AgentCore.CommandAckId);
IF AgentCore.SnapshotValid THEN
    AgentView:=AgentCore.SnapshotConfig;
    AgentViewBroker:=AgentCore.SnapshotBroker;
    AgentMeters:=AgentCore.SnapshotMeters;
    AgentSamples:=AgentCore.SnapshotSamples;
END_IF;
AgentPanel(MaintenanceAuthorized:=AgentCanEdit, IdentityAuthorized:=AgentIdentityPermit AND AgentBrokerPermit, ResetAuthorized:=AgentResetPermit,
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
IF AgentCanEdit AND NOT AgentTransactionBusy AND (AgentCommand<ULINT#18446744073709551615) THEN
    AgentOpcode:=USINT#0; AgentClear:=FALSE;
    IF AgentPanel.Submit AND NOT AgentCore.Managed THEN
        AgentRequested:=AgentPanel.Draft; AgentOpcode:=USINT#1;
    ELSIF AgentPanel.SubmitMode THEN
        IF AgentPanel.ClearConfig AND NOT AgentClearPermit THEN
            AgentReason:='CLEAR_DISALLOWED'; HMI.Status:=AgentReason;
        ELSE
            AgentNewMode:=AgentPanel.NewManaged; AgentClear:=AgentPanel.ClearConfig; AgentOpcode:=USINT#2;
        END_IF;
    ELSIF AgentPanel.SubmitBroker THEN
        IF NOT AgentBrokerPermit THEN
            AgentReason:='BROKER_DISALLOWED'; HMI.Status:=AgentReason;
        ELSIF (AgentPanel.NewBroker.GatewayId<>AgentViewBroker.GatewayId) AND NOT AgentIdentityPermit THEN
            AgentReason:='IDENTITY_CHANGE_DISALLOWED'; HMI.Status:=AgentReason;
        ELSE
            AgentBroker:=AgentPanel.NewBroker; AgentOpcode:=USINT#3;
        END_IF;
    ELSIF AgentPanel.SubmitReset THEN
        IF AgentResetPermit THEN AgentOpcode:=USINT#4;
        ELSE AgentReason:='RESET_DISALLOWED'; HMI.Status:=AgentReason; END_IF;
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
