(* Wiring excerpt for the unpublished minute-handle supplier.
   Merge these named inputs into the single existing AgentCore call.
   MinuteWriter is the sole creator and closer. Do not bind inputs to HMI. *)
MinuteEnable:=MinuteTestEnabled,
MinuteReady:=MinuteWriter.BorrowReady,
MinuteHandle:=MinuteWriter.BorrowHandle,
MinutePath:=MinuteWriter.BorrowPath,
MinuteStart:=MinuteWriter.BorrowStart,
MinuteLength:=MinuteWriter.BorrowLength,
MinuteHoldTail:=MinuteHoldTail,
MinuteCurrentKey:=MinuteCurrentKey,
FileTurnGranted:=NOT Logger.Busy AND NOT MinuteWriter.Busy,
