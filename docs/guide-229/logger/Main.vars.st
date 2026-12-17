VAR
    Logger : CustomerLogWriter;
    LogEnabled : BOOL := TRUE;
    DirectoryDraft : STRING := '/opt/plcnext/custom' { EHMI };
    DirectoryAction : USINT { EHMI };
    ActiveDirectoryStatus : STRING;
    LastWriteSummary : STRING[180];
    LogStatusSummary : STRING[180];
    LogDirectoryRequestId : UDINT;
    LogUseDefaultDirectory : BOOL;
    LogRequestedDirectory : STRING;
    DirectoryInitialized : BOOL;
END_VAR

VAR_EXTERNAL
    CustomerStatus : CustomerLogStatus;
END_VAR

VAR
    AgentCore : NG_Core;
    AgentPanel : NG_HMI_Bridge;
    AgentInitial : NG_Bootstrap;
    AgentRequested : NG_Config;
    AgentBroker : NG_Bootstrap;
    AgentView : NG_Config;
    AgentViewBroker : NG_Bootstrap;
    AgentMeters : ARRAY[1..50] OF NG_MeterState;
    AgentSamples : ARRAY[1..320] OF NG_Sample;
    GW_Load : BOOL;
    GW_LoadPoint : BOOL;
    GW_Apply : BOOL;
    GW_SaveBroker : BOOL;
    AgentEnable : BOOL;
    AgentStorageStem : STRING[160];
    AgentMaintenancePermit : BOOL;
    AgentSessionAuthorized : BOOL;
    AgentExclusiveSession : BOOL;
    AgentSessionId : ULINT;
    AgentPermitUntilMs : ULINT;
    AgentNowMs : ULINT;
    AgentPriorSession : ULINT;
    AgentCanEdit : BOOL;
    AgentTransactionBusy : BOOL;
    AgentBrokerPermit : BOOL;
    AgentResetPermit : BOOL;
    AgentIdentityPermit : BOOL;
    AgentClearPermit : BOOL;
    AgentCommand : ULINT;
    AgentOpcode : USINT;
    AgentExpectedGeneration : ULINT;
    AgentNewMode : BOOL;
    AgentClear : BOOL;
    AgentOwner : ULINT;
    AgentLastAck : ULINT;
    AgentReason : NG_Text;
    AgentAllowDelivery : BOOL;
    AgentCommandText : NG_Text;
    AgentVersion : STRING[80];
    AgentUtcFromCore : BOOL;
    AgentLogUtcMs : ULINT;
    AgentSampledAt : ULINT;
    AgentValid : BOOL;
    AgentDevice : INT;
    AgentPoint : INT;
    AgentIndex : INT;
    AgentMinimumStoredVersion : ULINT;
    AgentRequireExistingStore : BOOL;
END_VAR
VAR_EXTERNAL
    HMI : NG_Hmi;
    GW_SaveDevice : BOOL;
    GW_SavePoint : BOOL;
    GW_RemoveDevice : BOOL;
    GW_RemovePoint : BOOL;
    GW_Nav : INT;
END_VAR
