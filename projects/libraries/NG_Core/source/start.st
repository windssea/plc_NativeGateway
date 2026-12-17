SnapshotRestartLossUnknown:=TRUE;
SnapshotBootAccountingComplete:=FALSE;
VerifiedUtcMs:=ULINT#0;
AgentVersion:=MID(AgentVersionTag,LEN(AgentVersionTag)-17,17);
HasHubBaseline:=FALSE;
TelemetryAllowed:=FALSE;
StoreNeedsMigration:=FALSE;
SyncAgeMs:=ULINT#0;
SnapshotValid:=FALSE;
SnapshotBootId:=''; SnapshotActiveVersion:=0;
SnapshotDeviceCount:=0; SnapshotPointCount:=0;
SnapshotSourceSweepEnabled:=FALSE; SnapshotStoredValid:=FALSE;
SnapshotStoredVersion:=0; SnapshotStoredMessageId:=''; SnapshotStoredEnabled:=FALSE;
IF NOT StartLatched THEN
    IF NOT Enable THEN RETURN; END_IF;
    IF NOT NG_ValidId(InitialBootstrap.GatewayId)
        OR (LEN(InitialBootstrap.BrokerUri)<=6)
        OR ((LEFT(InitialBootstrap.BrokerUri,6)<>'tcp://') AND (LEFT(InitialBootstrap.BrokerUri,6)<>'ssl://'))
        OR (LEN(StorageStem)<=20) OR (LEFT(StorageStem,20)<>'/opt/plcnext/custom/')
        OR NOT NG_ValidId(RIGHT(StorageStem,MAX(0,LEN(StorageStem)-20)))
        OR (InitialBootstrap.UtcOffsetMinutes < -840) OR (InitialBootstrap.UtcOffsetMinutes > 840) THEN
        StartupFault:=TRUE; StateText:='INVALID_STARTUP_PROFILE'; RETURN;
    END_IF;
    LatchedBootstrap:=InitialBootstrap;
    LatchedBootstrap.ClientId:=InitialBootstrap.GatewayId;
    LatchedStem:=StorageStem;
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
