// The clean sample is a compile fixture with no live gateway profile.
Gateway(Enable:=FALSE, InitialBootstrap:=Bootstrap, AllowMaintenance:=FALSE,
    RequestedConfig:=RequestedConfig, RequestedBroker:=RequestedBroker);
GatewayReady:=Gateway.Ready;
GatewayState:=Gateway.StateText;
