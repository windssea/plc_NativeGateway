// Only the primary cyclic task calls either file owner. It gives an in-flight
// record or store operation the task until that owner has closed its file.
Bootstrap.GatewayId := 'NG-HUB-2152-01';
Bootstrap.ClientId := Bootstrap.GatewayId;
Bootstrap.BrokerUri := 'tcp://192.168.0.2:1883';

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

LogUtcMs := ULINT#0;
IF NOT Logger.Busy THEN
    Gateway(
        Enable := GatewayEnabled,
        InitialBootstrap := Bootstrap,
        StorageStem := '/opt/plcnext/NativeGateway',
        RequireExistingStore := TRUE,
        RequestedConfig := UnusedConfig,
        RequestedBroker := UnusedBroker,
        AllowMaintenance := FALSE
    );
    LogUtcMs := Gateway.VerifiedUtcMs;
END_IF;

Logger(
    EnableLogging := LogEnabled,
    MigrationFloorBytes := UDINT#524288,
    VerifiedUtcMs := LogUtcMs,
    FileTurnGranted := NOT Gateway.FileBusy,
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
GatewayStatusSummary := CONCAT(Gateway.GatewayId, CONCAT(' ', Gateway.StateText));
GatewayStatusSummary := CONCAT(GatewayStatusSummary, CONCAT(' mqtt=', TO_STRING(Gateway.Connected, '{0}')));
GatewayStatusSummary := CONCAT(GatewayStatusSummary, CONCAT(' time=', TO_STRING(Gateway.TimeValid, '{0}')));
GatewayQueueSummary := CONCAT('pending=', TO_STRING(Gateway.PendingBatches, '{0:d}'));
GatewayQueueSummary := CONCAT(GatewayQueueSummary, CONCAT(' stored=', TO_STRING(Gateway.StoredBatches, '{0:d}')));
GatewayQueueSummary := CONCAT(GatewayQueueSummary, CONCAT(' published=', TO_STRING(Gateway.PublishedBatches, '{0:d}')));

CustomerStatus.ActiveDirectory := ActiveDirectoryStatus;
CustomerStatus.LastWriteSummary := LastWriteSummary;
CustomerStatus.LogStatusSummary := LogStatusSummary;
CustomerStatus.GatewayStatusSummary := GatewayStatusSummary;
CustomerStatus.GatewayQueueSummary := GatewayQueueSummary;
