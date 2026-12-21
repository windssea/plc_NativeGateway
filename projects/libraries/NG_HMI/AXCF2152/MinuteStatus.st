(* Source overlay for the unpublished minute-handle Core.
   Run once after the host rebuilds UiLiveStatus. No writable controls. *)
IF AgentEnable AND (AgentCore.AgentVersion=AgentVersion)
    AND (AgentCore.MinuteCapability='minute01') THEN
    HMI.UiLiveStatus:=CONCAT_WSTRING(HMI.UiLiveStatus," | ");
    HMI.UiLiveStatus:=CONCAT_WSTRING(HMI.UiLiveStatus,TO_WSTRING(AgentCore.MinuteProgress,""));
END_IF;
