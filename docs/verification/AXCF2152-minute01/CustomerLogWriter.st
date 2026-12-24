IF NOT Initialized THEN
    ActiveDirectory := '/opt/plcnext/custom';
    IF SavedDirectoryMode = USINT#1 THEN
        ActiveDirectory := '/opt/plcnext/custom/customer-log';
    END_IF;
    LogResult := 'DISABLED';
    DirectoryResult := 'READY';
    IF NOT EnableLogging THEN RETURN; END_IF;
    // Host supplies a verified upper bound for earlier sessions after cold replacement.
    IF TotalBytesReserved < MigrationFloorBytes THEN
        TotalBytesReserved := MigrationFloorBytes;
    END_IF;
    SessionNumber := SessionNumber + ULINT#1;
    Initialized := TRUE;
    LogResult := 'WAITING';
END_IF;

Busy := Stage <> USINT#0;
MonotonicUs := GET_MICROSECONDS(TRUE);
LogDue := FALSE;
IF SimKind=USINT#4 THEN
    IF MinuteTick AND EnableLogging AND (LEN(MinuteKey)=13) AND (FIND(MinuteKey,'/')=0) AND (FIND(MinuteKey,'..')=0) THEN
        Sequence:=Sequence+ULINT#1; LogDue:=TRUE;
    END_IF;
ELSIF NOT EnableLogging THEN
    NextLogDueUs := ULINT#0;
ELSIF NextLogDueUs = ULINT#0 THEN
    NextLogDueUs := MonotonicUs + LogPeriodUs;
ELSIF MonotonicUs >= NextLogDueUs THEN
    // Advance the original schedule. Retire elapsed slots without a write burst.
    ElapsedSlots := (MonotonicUs - NextLogDueUs) / LogPeriodUs + ULINT#1;
    NextLogDueUs := NextLogDueUs + ElapsedSlots * LogPeriodUs;
    Sequence := Sequence + ElapsedSlots;
    LogDue := TRUE;
    IF ElapsedSlots > ULINT#1 THEN
        MissedSamples := TO_UDINT(MIN(ULINT#4294967295, TO_ULINT(MissedSamples) + ElapsedSlots - ULINT#1));
        LastMissedSequence := Sequence - ULINT#1;
        LastMissedReason := 'DEADLINE_SKIPPED';
        LastMissedError := UINT#0;
    END_IF;
END_IF;

IF LogDue THEN
    IF PendingLog OR WriterHalted THEN
        MissedSamples := TO_UDINT(MIN(ULINT#4294967295, TO_ULINT(MissedSamples) + ULINT#1));
        LastMissedSequence := Sequence;
        LastMissedError := UINT#0;
        IF WriterHalted THEN
            LastMissedReason := 'WRITER_HALTED';
        ELSE
            LastMissedReason := 'WAITING_FILE_TURN';
        END_IF;
    END_IF;
END_IF;

StartDirectoryCheck := (Stage = USINT#0) AND EnableLogging AND NOT WriterHalted AND NOT PendingLog
    AND (NextLogDueUs > MonotonicUs + ULINT#1000000)
    AND NOT LogDue AND FileTurnGranted AND (DirectoryRequestId > DirectoryAckId);
IF (LogDue AND NOT PendingLog AND NOT WriterHalted) OR StartDirectoryCheck THEN
    DateKey := 'unsynced';
    CaptureTimestamp := CONCAT('mono_ms=', TO_STRING(MonotonicUs / ULINT#1000, '{0:d}'));
    CaptureQuality := 'UNSYNCED';
    // LDT and LTIME use signed 64-bit nanoseconds. Keep the multiplication in range.
    IF (VerifiedUtcMs > ULINT#0) AND (VerifiedUtcMs <= ULINT#9223372036854) THEN
        UtcText := TO_STRING(ADD_LDT_LTIME(LDT#1970-01-01-00:00:00,
            TO_LTIME(TO_LINT(VerifiedUtcMs) * LINT#1000000)), '{0:I}');
        IF (LEN(UtcText) >= 23) AND (LEFT(UtcText, 4) = 'LDT#') THEN
            DateKey := MID(UtcText, 10, 5);
            CaptureTimestamp := CONCAT(DateKey, 'T', MID(UtcText, 8, 16), 'Z');
            CaptureQuality := 'UTC_SYNCED';
        END_IF;
    END_IF;
    FileSuffix := CONCAT(CONCAT('/CustomerLog-', DateKey), '.log');

    IF DateKey='unsynced' THEN DateKey:='UNSYNCED'; END_IF;
    CASE SimKind OF
    4: FileSuffix:=CONCAT('/test_',MinuteKey,'.log');
    1: FileSuffix:='/Sim02Run.log';
    2: FileSuffix:=CONCAT('/Sim02Production-',DateKey,'.log');
    3:
        IF CaptureQuality='UTC_SYNCED' THEN DateKey:=CONCAT(DateKey,'-',MID(UtcText,2,16)); END_IF;
        FileSuffix:=CONCAT('/Sim02Alarm-',DateKey,'.log');
    END_CASE;
    IF LogDue THEN
        // Snapshot the slot even while the single file owner is doing another operation.
        QueuedSequence := Sequence;
        QueuedFile := CONCAT(ActiveDirectory, FileSuffix);
        QueuedLine := CONCAT(CaptureTimestamp, CONCAT(' quality=', CaptureQuality));
        QueuedLine := CONCAT(QueuedLine, CONCAT(' session=', TO_STRING(SessionNumber, '{0:d}')));
        QueuedLine := CONCAT(QueuedLine, CONCAT(' seq=', TO_STRING(QueuedSequence, '{0:d}')));
        CASE SimKind OF
        4: QueuedLine:=CONCAT(QueuedLine,' INFO Minute RTC_LOCAL ',MinuteKey);
        1: QueuedLine:=CONCAT(QueuedLine,' INFO Runtime RUN001 SIM cycle complete');
        2: QueuedLine:=CONCAT(QueuedLine,' WARN Production PRD002 SIM low inventory');
        3: QueuedLine:=CONCAT(QueuedLine,' ERROR Alarm ALM003 SIM sensor timeout');
        END_CASE;
        QueuedLine := CONCAT(QueuedLine, ' ');
        PendingLog := TRUE;
    ELSE
        PendingRequest := DirectoryRequestId;
        PendingDirectory := DirectoryDraft;
        IF UseDefaultDirectory THEN
            PendingDirectory := '/opt/plcnext/custom';
        END_IF;

        IF PendingDirectory = '/opt/plcnext/custom' THEN
            PendingMode := USINT#0;
        ELSIF PendingDirectory = '/opt/plcnext/custom/customer-log' THEN
            PendingMode := USINT#1;
        ELSE
            DirectoryAckId := PendingRequest;
            DirectoryResult := 'PATH_NOT_ALLOWED';
            LastDirectoryError := UINT#0;
            RETURN;
        END_IF;
        TargetFile := CONCAT(PendingDirectory, FileSuffix);
        TestingDirectory := TRUE;
        DirectoryResult := 'CHECKING';
        Stage := USINT#10;
    END_IF;

END_IF;

IF Stage = USINT#0 AND PendingLog AND FileTurnGranted AND EnableLogging AND NOT WriterHalted THEN
    PendingLog := FALSE;
    IF TotalBytesReserved > UDINT#8388608 - TO_UDINT(LEN(QueuedLine)) THEN
        MissedSamples := TO_UDINT(MIN(ULINT#4294967295, TO_ULINT(MissedSamples) + ULINT#1));
        LogResult := 'TOTAL_LIMIT';
        IF QueuedSequence >= LastMissedSequence THEN
            LastMissedSequence := QueuedSequence;
            LastMissedReason := LogResult;
            LastMissedError := UINT#0;
        END_IF;
    ELSE
        PendingSequence := QueuedSequence;
        TargetFile := QueuedFile;
        RecordLine := QueuedLine;
        Timestamp := CaptureTimestamp;
        Quality := CaptureQuality;
        TestingDirectory := FALSE;
        Stage := USINT#10;
    END_IF;
END_IF;

IF Stage = USINT#10 AND NOT Busy THEN
    IF SimKind=4 THEN MinuteOpens:=MinuteOpens+1; END_IF;
    OperationSucceeded := FALSE;
    PartNo:=0;
    PartBase:=LEFT(TargetFile,LEN(TargetFile)-4);
    LineWritten := FALSE;
    OperationResult := '';
    OperationError := UINT#0;
END_IF;

OpenLog(Execute := Stage = USINT#10, Name := TargetFile);
SeekEnd(Execute := Stage = USINT#20, Handle := FileHandle, Position := DINT#0, Mode := INT#2);
TellEnd(Execute := Stage = USINT#30, Handle := FileHandle);
EncodeLine(REQ := Stage = USINT#40, BUF_FORMAT := FALSE, BUF_OFFS := 0,
    BUF_CNT := LEN(RecordLine), SRC := RecordLine, BUFFER := Buffer);
WriteLog(Execute := Stage = USINT#50, Handle := FileHandle, Length := LEN(RecordLine), Buffer := Buffer);
CloseLog(Execute := Stage = USINT#60, Handle := FileHandle);

CASE Stage OF
    10:
        IF OpenLog.Error THEN
            OperationResult := 'OPEN_ERROR';
            OperationError := OpenLog.ErrorID;
            Stage := USINT#70;
        ELSIF OpenLog.Done THEN
            FileHandle := OpenLog.Handle;
            Stage := USINT#20;
        END_IF;
    20:
        IF SeekEnd.Error THEN
            OperationResult := 'SEEK_ERROR';
            OperationError := SeekEnd.ErrorID;
            Stage := USINT#60;
        ELSIF SeekEnd.Done THEN
            Stage := USINT#30;
        END_IF;
    30:
        IF TellEnd.Error THEN
            OperationResult := 'TELL_ERROR';
            OperationError := TellEnd.ErrorID;
            Stage := USINT#60;
        ELSIF TellEnd.Done THEN
            CurrentSize:=TellEnd.Position;
            IF PartNo=0 THEN BaseSize:=CurrentSize; END_IF;
            IF CurrentSize < 0 THEN
                OperationResult:='NEG_POSITION'; Stage:=60;
            ELSIF (CurrentSize > DINT#1048416) OR ((SimKind>0) AND (CurrentSize>DINT#1048416)) THEN
                OperationResult := 'FILE_LIMIT';
                Stage := USINT#60;
            ELSIF TestingDirectory THEN
                OperationSucceeded := TRUE;
                Stage := USINT#60;
            ELSE
                Stage := USINT#40;
            END_IF;
        END_IF;
    40:
        IF EncodeLine.Error THEN
            OperationResult := 'ENCODE_ERROR';
            Stage := USINT#60;
        ELSIF EncodeLine.Done THEN
            Buffer[LEN(RecordLine)]:=BYTE#10;
            // Charge the full record before writing, including uncertain writes.
            TotalBytesReserved := TotalBytesReserved + TO_UDINT(LEN(RecordLine));
            Stage := USINT#50;
        END_IF;
    50:
        IF WriteLog.Error OR WriteLog.Done THEN
            IF WriteLog.Error OR WriteLog.LengthWritten <> TO_UDINT(LEN(RecordLine)) THEN
                OperationResult := 'WRITE_UNCERTAIN';
                OperationError := WriteLog.ErrorID;
                WriterHalted := TRUE;
            ELSE
                LineWritten := TRUE;
                OperationSucceeded := TRUE;
            END_IF;
            Stage := USINT#60;
        END_IF;
            IF (SimKind=4) AND OperationSucceeded AND LineWritten THEN
                BorrowHandle:=FileHandle; BorrowStart:=CurrentSize; BorrowLength:=LEN(RecordLine);
                BorrowPath:=TargetFile; BorrowReady:=TRUE; Stage:=55;
            END_IF;
    55:
        IF MinuteRelease THEN BorrowReady:=FALSE; Stage:=60; END_IF;
    60:
        IF CloseLog.Error THEN
            OperationSucceeded := FALSE;
            OperationResult := 'CLOSE_ERROR';
            OperationError := CloseLog.ErrorID;
            WriterHalted := TRUE;
            Stage := USINT#70;
        ELSIF CloseLog.Done THEN
            IF (OperationResult='FILE_LIMIT') AND (((SimKind=0) AND (PartNo<8)) OR ((SimKind>0) AND (SimKind<4) AND (PartNo<3))) THEN
                PartNo:=PartNo+UINT#1;
                TargetFile:=CONCAT(PartBase,'-',TO_STRING(PartNo,'{0:d}'),'.log');
                OperationResult:=''; Stage:=10;
            ELSE Stage:=70; END_IF;
        END_IF;
    70:
        IF TestingDirectory THEN
            LastDirectoryError := OperationError;
            DirectoryAckId := PendingRequest;
            IF OperationSucceeded THEN
                SavedDirectoryMode := PendingMode;
                ActiveDirectory := PendingDirectory;
                DirectoryResult := 'APPLIED';
            ELSE
                DirectoryResult := OperationResult;
            END_IF;
        ELSIF OperationSucceeded AND LineWritten THEN
            LastFileError := OperationError;
            LastFile := TargetFile;
            LastWriteTimestamp := Timestamp;
            LastWriteQuality := Quality;
            LastWrittenSequence := PendingSequence;
            LogResult := 'APPENDED';
        ELSE
            LastFileError := OperationError;
            MissedSamples := TO_UDINT(MIN(ULINT#4294967295, TO_ULINT(MissedSamples) + ULINT#1));
            LogResult := OperationResult;
            // An older operation can fail on the same scan as a newer missed tick.
            IF PendingSequence >= LastMissedSequence THEN
                LastMissedSequence := PendingSequence;
                LastMissedReason := OperationResult;
                LastMissedError := OperationError;
            END_IF;
        END_IF;
        Stage := USINT#0;
END_CASE;

IF WriterHalted AND PendingLog THEN
    PendingLog := FALSE;
    MissedSamples := TO_UDINT(MIN(ULINT#4294967295, TO_ULINT(MissedSamples) + ULINT#1));
    IF QueuedSequence >= LastMissedSequence THEN
        LastMissedSequence := QueuedSequence;
        LastMissedReason := 'WRITER_HALTED';
        LastMissedError := UINT#0;
    END_IF;
END_IF;

Busy := Stage <> USINT#0;
