// Authorization comes only from the host. Drop stale actions at both session edges.
Submit:=FALSE; SubmitMode:=FALSE; SubmitBroker:=FALSE; SubmitReset:=FALSE;
IF NOT MaintenanceAuthorized OR NOT PreviouslyAuthorized THEN
    GW_Nav:=0; GW_Load:=FALSE; GW_LoadPoint:=FALSE; GW_SaveDevice:=FALSE;
    GW_SavePoint:=FALSE; GW_RemoveDevice:=FALSE; GW_RemovePoint:=FALSE;
    GW_Apply:=FALSE; GW_SaveBroker:=FALSE;
    Hmi.Navigation:=''; Hmi.Load:=TRUE; Hmi.LoadPoint:=FALSE;
    Hmi.SaveDevice:=FALSE; Hmi.SavePoint:=FALSE; Hmi.RemoveDevice:=FALSE;
    Hmi.RemovePoint:=FALSE; Hmi.Apply:=FALSE; Hmi.SaveBroker:=FALSE;
    Hmi.SwitchMode:=FALSE; Hmi.Password:=''; Hmi.View:=0;
    PreviouslyAuthorized:=MaintenanceAuthorized;
    IF NOT MaintenanceAuthorized THEN
        Hmi.Status:='DISALLOWED';
        RETURN;
    END_IF;
    Hmi.BrokerGatewayId:=Bootstrap.GatewayId;
    Hmi.BrokerUri:=Bootstrap.BrokerUri; Hmi.UserName:=Bootstrap.UserName;
    Hmi.UtcOffsetMinutes:=TO_STRING(Bootstrap.UtcOffsetMinutes,'{0:d}');
END_IF;
HMI.Load := HMI.Load OR GW_Load; GW_Load := FALSE;
CASE GW_Nav OF
1: HMI.Navigation := 'LIST';
2: HMI.Navigation := 'MQTT';
3: HMI.Navigation := 'DEDIT';
4: HMI.Navigation := 'PEDIT';
5: HMI.Navigation := 'DPREV';
6: HMI.Navigation := 'DNEXT';
7: HMI.Navigation := 'PPREV';
8: HMI.Navigation := 'PNEXT';
9: HMI.Navigation := 'DDEL';
10: HMI.Navigation := 'PDEL';
11: HMI.Navigation := 'CANCEL';
12: HMI.Navigation := 'DNEW';
13: HMI.Navigation := 'PNEW';
14: HMI.Navigation := 'PERIOD';
15: HMI.Navigation := 'D1';
16: HMI.Navigation := 'D2';
17: HMI.Navigation := 'D3';
18: HMI.Navigation := 'D4';
19: HMI.Navigation := 'D5';
20: HMI.Navigation := 'D6';
21: HMI.Navigation := 'D7';
22: HMI.Navigation := 'D8';
23: HMI.Navigation := 'P1';
24: HMI.Navigation := 'P2';
25: HMI.Navigation := 'P3';
26: HMI.Navigation := 'P4';
27: HMI.Navigation := 'P5';
28: HMI.Navigation := 'P6';
29: HMI.Navigation := 'P7';
30: HMI.Navigation := 'P8';
31: HMI.Navigation := 'ZH';
32: HMI.Navigation := 'EN';
33: HMI.Navigation := 'REFRESH';
34: HMI.Navigation := 'DISCARD';
35: HMI.Navigation := 'REVIEW';
36: HMI.Navigation := 'COMMIT';
37: HMI.Navigation := 'DEVON';
38: HMI.Navigation := 'DEVOFF';
39: HMI.Navigation := 'POINTON';
40: HMI.Navigation := 'POINTOFF';
41: HMI.Navigation := 'MODEHUB';
42: HMI.Navigation := 'MODELOCAL';
43: HMI.Navigation := 'CYCLIC';
44: HMI.Navigation := 'CHANGE';
45: HMI.Navigation := 'BOTH';
46: HMI.Navigation := 'HOLDING';
47: HMI.Navigation := 'INPUT';
48: HMI.Navigation := 'COIL';
49: HMI.Navigation := 'DISCRETE';
50: HMI.Navigation := 'UINT16';
51: HMI.Navigation := 'INT16';
52: HMI.Navigation := 'UINT32';
53: HMI.Navigation := 'INT32';
54: HMI.Navigation := 'FLOAT32';
55: HMI.Navigation := 'BOOL';
56: HMI.Navigation := 'ADVANCED';
57: HMI.Navigation := 'BROKERREVIEW';
58: HMI.Navigation := 'BROKERCOMMIT';
59: HMI.Navigation := 'HELP';
60: HMI.Navigation := 'TYPEPICK';
61: HMI.Navigation := 'AREAPICK';
62: HMI.Navigation := 'REPORTPICK';
63: HMI.Navigation := 'GATEWAY';
64: HMI.Navigation := 'POINTBACK';
65: HMI.Navigation := 'MODEPAGE';
66: HMI.Navigation := 'MODEKEEP';
67: HMI.Navigation := 'MODECLEAR';
68: HMI.Navigation := 'MODECOMMIT';
69: HMI.Navigation := 'RESETPAGE';
70: HMI.Navigation := 'RESETCOMMIT';
END_CASE; GW_Nav := 0;
HMI.LoadPoint := HMI.LoadPoint OR GW_LoadPoint; GW_LoadPoint := FALSE;
HMI.SaveDevice := HMI.SaveDevice OR GW_SaveDevice; GW_SaveDevice := FALSE;
HMI.SavePoint := HMI.SavePoint OR GW_SavePoint; GW_SavePoint := FALSE;
HMI.RemoveDevice := HMI.RemoveDevice OR GW_RemoveDevice; GW_RemoveDevice := FALSE;
HMI.RemovePoint := HMI.RemovePoint OR GW_RemovePoint; GW_RemovePoint := FALSE;
HMI.Apply := HMI.Apply OR GW_Apply; GW_Apply := FALSE;
HMI.SaveBroker := HMI.SaveBroker OR GW_SaveBroker; GW_SaveBroker := FALSE;

Panel(Managed:=Managed, LocalRevision:=LocalRevision, Busy:=Busy, StoreBusy:=StoreBusy,
      NowMs:=NowMs, Hmi:=Hmi, Active:=Active, Bootstrap:=Bootstrap, States:=States, Samples:=Samples);
IF Panel.Submit AND NOT Managed AND NOT Busy THEN
    Draft:=Panel.Draft; Submit:=TRUE;
ELSIF Panel.SubmitMode AND NOT StoreBusy THEN
    NewManaged:=Panel.NewManaged; ClearConfig:=Panel.ClearConfig; SubmitMode:=TRUE;
ELSIF Panel.SubmitBroker AND NOT StoreBusy THEN
    IF (Panel.NewBroker.GatewayId=Bootstrap.GatewayId) OR IdentityAuthorized THEN
        NewBroker:=Panel.NewBroker; SubmitBroker:=TRUE;
    ELSE
        Hmi.Status:='IDENTITY_CHANGE_DISALLOWED';
    END_IF;
ELSIF Panel.SubmitReset AND NOT StoreBusy THEN
    IF ResetAuthorized THEN SubmitReset:=TRUE;
    ELSE Hmi.Status:='RESET_DISALLOWED';
    END_IF;
END_IF;
