// SessionId and deadline are inputs from a trusted, exclusive host channel.
// Never bind either input, the permits, or the command receipt to a writable tag.
Submit:=FALSE; SubmitMode:=FALSE; SubmitBroker:=FALSE; SubmitReset:=FALSE;
ClearConfig:=FALSE; NewManaged:=FALSE; NewBroker.Password:=''; Denied:='';
Authorized:=MaintenanceAuthorized AND (SessionId<>0) AND (PermitUntilMs>NowMs);
IF Authorized THEN Authorized:=(PermitUntilMs-NowMs)<=ULINT#300000; END_IF;
IF NOT Authorized OR (SessionId<>BoundSession) THEN
    GW_Nav:=0; GW_Load:=FALSE; GW_LoadPoint:=FALSE; GW_SaveDevice:=FALSE;
    GW_SavePoint:=FALSE; GW_RemoveDevice:=FALSE; GW_RemovePoint:=FALSE;
    GW_Apply:=FALSE; GW_SaveBroker:=FALSE;
    IF PreviouslyAuthorized OR Authorized THEN
        Panel(Purge:=TRUE, Hmi:=Hmi, Active:=Active, Bootstrap:=Bootstrap, States:=States, Samples:=Samples);
        Draft:=EmptyDraft; NewBroker:=EmptyBroker; Hmi:=EmptyHmi;
        LastReceipt:=''; LastReceiptId:=CommandAckId;
    END_IF;
    Hmi.Password:=''; Hmi.Navigation:=''; Hmi.View:=0;
    PreviouslyAuthorized:=FALSE; BoundSession:=0;
    IF NOT Authorized THEN
        Hmi.Status:='DISALLOWED'; Hmi.UiStatus:=NG_UiText(Hmi.Status,Hmi.English);
        RETURN;
    END_IF;
    IF Busy OR StoreBusy OR (CommandId<>CommandAckId) THEN
        Hmi.Status:='WAITING_FOR_SNAPSHOT'; RETURN;
    END_IF;
    BoundSession:=SessionId; PreviouslyAuthorized:=TRUE;
    Hmi.BrokerGatewayId:=Bootstrap.GatewayId; Hmi.GatewayId:=Bootstrap.GatewayId;
    Hmi.BrokerUri:=Bootstrap.BrokerUri; Hmi.UserName:=Bootstrap.UserName;
    Hmi.UtcOffsetMinutes:=TO_STRING(Bootstrap.UtcOffsetMinutes,'{0:d}');
    Hmi.Load:=TRUE;
END_IF;
Hmi.AgentVersion:=LEFT(AgentVersion,64);
IF Managed THEN Hmi.ManagementMode:='HUB_MANAGED'; ELSE Hmi.ManagementMode:='STANDALONE'; END_IF;
ReceiptReady:=(CommandId=CommandAckId) AND (CommandAckId>LastReceiptId);
Blocked:=Busy OR StoreBusy OR (CommandId<>CommandAckId);
IF Blocked THEN
    IF (GW_Nav<>0) OR GW_Load OR GW_LoadPoint OR GW_SaveDevice OR GW_SavePoint OR GW_RemoveDevice OR GW_RemovePoint OR GW_Apply OR GW_SaveBroker THEN
        Hmi.Status:='BUSY'; Hmi.UiStatus:=NG_UiText(Hmi.Status,Hmi.English);
    END_IF;
    GW_Nav:=0; GW_Load:=FALSE; GW_LoadPoint:=FALSE; GW_SaveDevice:=FALSE;
    GW_SavePoint:=FALSE; GW_RemoveDevice:=FALSE; GW_RemovePoint:=FALSE;
    GW_Apply:=FALSE; GW_SaveBroker:=FALSE;
    RETURN;
END_IF;
IF (GW_Nav=70) AND NOT ResetAuthorized THEN Denied:='RESET_DISALLOWED'; GW_Nav:=0; END_IF;
IF (GW_Nav=67) AND NOT ClearAuthorized THEN Denied:='CLEAR_DISALLOWED'; GW_Nav:=0; END_IF;
IF (GW_Nav=68) AND Hmi.ClearOnMaintenance AND NOT ClearAuthorized THEN Denied:='CLEAR_DISALLOWED'; GW_Nav:=0; END_IF;
IF ((GW_Nav=58) OR GW_SaveBroker) AND NOT BrokerAuthorized THEN
    Denied:='BROKER_DISALLOWED'; GW_Nav:=0; GW_SaveBroker:=FALSE; Hmi.Password:='';
END_IF;
(* NAVIGATION *)
Panel(Purge:=FALSE, ReceiptReady:=ReceiptReady, ReceiptApplied:=CommandResult='APPLIED',
    Managed:=Managed, LocalRevision:=LocalRevision, Busy:=FALSE, StoreBusy:=FALSE, NowMs:=NowMs,
    Hmi:=Hmi, Active:=Active, Bootstrap:=Bootstrap, States:=States, Samples:=Samples);
IF Panel.Submit AND NOT Managed THEN
    Draft:=Panel.Draft; Submit:=TRUE;
ELSIF Panel.SubmitMode THEN
    IF Panel.ClearConfig AND NOT ClearAuthorized THEN Denied:='CLEAR_DISALLOWED';
    ELSE NewManaged:=Panel.NewManaged; ClearConfig:=Panel.ClearConfig; SubmitMode:=TRUE; END_IF;
ELSIF Panel.SubmitBroker THEN
    IF NOT BrokerAuthorized THEN Denied:='BROKER_DISALLOWED';
    ELSIF (Panel.NewBroker.GatewayId<>Bootstrap.GatewayId) AND NOT IdentityAuthorized THEN
        Denied:='IDENTITY_CHANGE_DISALLOWED';
    ELSE NewBroker:=Panel.NewBroker; SubmitBroker:=TRUE;
    END_IF;
ELSIF Panel.SubmitReset THEN
    IF ResetAuthorized THEN SubmitReset:=TRUE; ELSE Denied:='RESET_DISALLOWED'; END_IF;
END_IF;
IF ReceiptReady THEN
    LastReceipt:=CommandResult; LastReceiptId:=CommandAckId;
    Hmi.Status:=CommandResult;
END_IF;
IF Denied<>'' THEN Hmi.Status:=Denied; END_IF;
Hmi.UiStatus:=NG_UiText(Hmi.Status,Hmi.English);
