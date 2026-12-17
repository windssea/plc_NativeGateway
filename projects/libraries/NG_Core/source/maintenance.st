(* One host writer presents a committed request until its acknowledgement.
   IDs strictly increase during a boot. Keep the associated arguments stable. *)
IF (CommandId>CommandAckId) AND (PendingCommandId=0) THEN
    CommandResult:='';
    IF NOT AllowMaintenance OR NOT Enable THEN CommandResult:='DISALLOWED';
    ELSIF NOT StartupReady OR Store.Busy OR (RxStage<>0) OR AckPending OR (SaveReason<>0) THEN CommandResult:='BUSY';
    ELSIF ExpectedGeneration<>Durable.Generation THEN CommandResult:='VERSION_CONFLICT';
    ELSE
        CASE Opcode OF
        1:
            IF Durable.Managed THEN CommandResult:='HUB_MANAGED';
            ELSE
                CommandResult:=NG_CheckConfig(RequestedConfig);
                IF CommandResult='' THEN
                    Pending:=Durable; Pending.Config:=RequestedConfig;
                    Pending.LocalRevision:=Durable.LocalRevision+1; Pending.LocalChanges:=TRUE;
                    Pending.Config.Version:=Active.Version; Pending.Config.MessageId:=Active.MessageId;
                    IF NOT Durable.HasHubBaseline THEN
                        Pending.Config.Version:=Active.Version+1;
                        Pending.Config.MessageId:=CONCAT('local-',TO_STRING(Pending.LocalRevision,'{0:d}'),'-',TO_STRING(UnixMs,'{0:d}'));
                    END_IF;
                    Save:=TRUE; SaveReason:=2;
                END_IF;
            END_IF;
        2:
            Pending:=Durable; Pending.Managed:=ManagedRequest;
            IF Pending.Managed THEN
                IF Durable.HasHubBaseline THEN Pending.Config:=Durable.HubConfig; Pending.LocalChanges:=FALSE;
                ELSIF NOT Durable.Managed THEN
                    Pending.LocalChanges:=TRUE; Pending.ReplayIndex:=0;
                    FOR i:=1 TO 32 DO Pending.Requests[i].MessageId:=''; END_FOR;
                END_IF;
            ELSIF Durable.Managed THEN
                IF NOT Durable.LocalChanges AND (Active.Version>0) THEN
                    Pending.HubConfig:=Active; Pending.HasHubBaseline:=TRUE;
                END_IF;
                IF ClearLocalOnSwitch THEN
                    Pending.Config:=BlankConfig; Pending.Config.Version:=Active.Version;
                    Pending.Config.MessageId:=Active.MessageId;
                    Pending.Config.batchIntervalMs:=1000; Pending.Config.maxBatchPoints:=32;
                    Pending.LocalChanges:=TRUE;
                END_IF;
            END_IF;
            Pending.LocalRevision:=Durable.LocalRevision+1; Save:=TRUE; SaveReason:=6;
        3:
            IF NOT NG_ValidId(RequestedBroker.GatewayId)
                OR (LEN(RequestedBroker.BrokerUri)<=6)
                OR ((LEFT(RequestedBroker.BrokerUri,6)<>'tcp://') AND (LEFT(RequestedBroker.BrokerUri,6)<>'ssl://'))
                OR (RequestedBroker.UtcOffsetMinutes < -840) OR (RequestedBroker.UtcOffsetMinutes > 840) THEN
                CommandResult:='INVALID_BROKER_PROFILE';
            ELSIF (RequestedBroker.GatewayId<>Bootstrap.GatewayId) AND NOT AllowIdentityChange THEN
                CommandResult:='IDENTITY_CHANGE_DISALLOWED';
            ELSIF (RequestedBroker.GatewayId<>Bootstrap.GatewayId) AND (Active.enabled OR TxActive
                OR (QueueCount<>0) OR (CaptureBuffer.IngressCount<>0) OR (CaptureBuffer.OwnedCount<>0)
                OR Delivery.AckBusy) THEN CommandResult:='DRAIN_REQUIRED';
            ELSE
                Pending:=Durable; Pending.Bootstrap:=RequestedBroker;
                Pending.Bootstrap.ClientId:=RequestedBroker.GatewayId;
                IdentityChanged:=RequestedBroker.GatewayId<>Bootstrap.GatewayId;
                IF IdentityChanged THEN
                    Pending.HubConfig:=BlankConfig; Pending.HasHubBaseline:=FALSE;
                    Pending.LocalChanges:=FALSE; Pending.LocalRevision:=0;
                    Pending.Config:=BlankConfig; Pending.Config.batchIntervalMs:=1000; Pending.Config.maxBatchPoints:=32;
                    Pending.ReplayIndex:=0;
                    FOR i:=1 TO 32 DO Pending.Requests[i].MessageId:=''; END_FOR;
                ELSIF RequestedBroker.Password='' THEN
                    Pending.Bootstrap.Password:=Bootstrap.Password;
                END_IF;
                Save:=TRUE; SaveReason:=3;
            END_IF;
        4:
            IF NOT AllowReset THEN CommandResult:='RESET_DISALLOWED';
            ELSIF Active.enabled OR TxActive OR (QueueCount<>0) OR (CaptureBuffer.IngressCount<>0)
                OR (CaptureBuffer.OwnedCount<>0) OR Delivery.AckBusy THEN CommandResult:='DRAIN_REQUIRED';
            ELSE
                Pending:=Durable; Pending.Managed:=TRUE; Pending.HubConfig:=BlankConfig;
                Pending.HasHubBaseline:=FALSE; Pending.LocalChanges:=FALSE; Pending.LocalRevision:=0;
                Pending.Config:=BlankConfig; Pending.Config.batchIntervalMs:=1000; Pending.Config.maxBatchPoints:=32;
                Pending.ReplayIndex:=0;
                FOR i:=1 TO 32 DO Pending.Requests[i].MessageId:=''; END_FOR;
                Save:=TRUE; SaveReason:=7;
            END_IF;
        ELSE CommandResult:='INVALID_OPCODE';
        END_CASE;
    END_IF;
    IF Save AND (SaveReason<>1) AND (CommandResult<>'BUSY') AND (CommandResult<>'DISALLOWED')
        AND (CommandResult<>'VERSION_CONFLICT') THEN
        PendingCommandId:=CommandId; CommandResult:='PERSISTING';
    ELSE CommandAckId:=CommandId;
    END_IF;
END_IF;
