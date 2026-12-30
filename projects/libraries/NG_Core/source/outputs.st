Ready:=StartupReady AND Initialized;
FileBusy:=Store.Busy OR Save;
IF Ready AND Enable AND (BootId<>'') AND NOT StartupFault THEN
    HasHubBaseline:=Durable.HasHubBaseline;
    StoreNeedsMigration:=Store.NeedsMigration;
    IF TimeMode AND NativeClock.TimeValid THEN SyncAgeMs:=NativeClock.SyncAgeMs; END_IF;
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
    SnapshotBootId:=BootId;
    SnapshotActiveVersion:=Active.Version;
    SnapshotDeviceCount:=Active.DeviceCount;
    SnapshotPointCount:=Active.PointCount;
    SnapshotSourceSweepEnabled:=CaptureBuffer.SourceSweepEnabled;
    SnapshotStoredVersion:=Store.Active.Config.Version;
    SnapshotStoredMessageId:=Store.Active.Config.MessageId;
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
        AND Durable.HasHubBaseline AND Store.Active.HasHubBaseline
        AND NOT Durable.LocalChanges AND NOT Store.Active.LocalChanges AND NOT SnapshotLocalChanges
        AND (SnapshotStoredVersion>0) AND (SnapshotStoredMessageId<>'')
        AND (SnapshotHubVersion=SnapshotStoredVersion)
        AND (Durable.HubConfig.Version=SnapshotStoredVersion)
        AND (Store.Active.HubConfig.Version=SnapshotStoredVersion)
        AND (Durable.HubConfig.MessageId=SnapshotStoredMessageId)
        AND (Store.Active.HubConfig.MessageId=SnapshotStoredMessageId)
        AND (Durable.HubConfig.enabled=SnapshotStoredEnabled)
        AND (Store.Active.HubConfig.enabled=SnapshotStoredEnabled)
        AND (Durable.Config.Version=SnapshotStoredVersion)
        AND (Durable.Config.MessageId=SnapshotStoredMessageId)
        AND (Durable.Config.enabled=SnapshotStoredEnabled)
        AND (SnapshotConfig.Version=SnapshotStoredVersion)
        AND (SnapshotConfig.MessageId=SnapshotStoredMessageId)
        AND (SnapshotConfig.enabled=SnapshotStoredEnabled)
        AND (SnapshotActiveVersion=SnapshotStoredVersion)
        AND (Active.MessageId=SnapshotStoredMessageId)
        AND (Active.enabled=SnapshotStoredEnabled);
    SnapshotValid:=TRUE;
ELSE
    TelemetryAllowed:=FALSE;
END_IF;
Running:=Enable AND Ready;
Connected:=Running AND Mqtt.Connected;
TimeValid:=Running AND ((TimeMode AND NativeClock.TimeValid) OR (NOT TimeMode AND (UnixMs>0)));
IF Running AND TimeMode AND NativeClock.TimeValid THEN VerifiedUtcMs:=NativeClock.UtcMs; END_IF;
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
