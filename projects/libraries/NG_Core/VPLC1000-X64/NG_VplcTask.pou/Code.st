// Enable only in the separately reviewed isolated test build.
EnableGateway := FALSE;

ProfileReady := (Bootstrap.GatewayId = 'NG-LAB-VPLC1000-01')
    AND (LEN(Bootstrap.BrokerUri) > 6)
    AND (TimeBasisRef <> '') AND (DriftEvidence <> '');

Gateway(
    Enable := EnableGateway AND ProfileReady,
    InitialBootstrap := Bootstrap,
    StorageStem := '/opt/plcnext/custom/NG-LAB-VPLC1000-01',
    TimeBasisRef := TimeBasisRef,
    DriftEvidence := DriftEvidence,
    AllowMaintenance := FALSE,
    RequestedBroker := UnusedBroker,
    RequestedConfig := UnusedConfig
);

GatewayReady := Gateway.Ready;
GatewayRunning := Gateway.Running;
GatewayConnected := Gateway.Connected;
GatewayTimeValid := Gateway.TimeValid;
GatewayState := Gateway.StateText;
PendingBatches := Gateway.PendingBatches;
PublishedBatches := Gateway.PublishedBatches;
StoredBatches := Gateway.StoredBatches;
