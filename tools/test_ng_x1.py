"""X1 offline regressions against pinned customer worksheets. RAM and transport doubles only."""
import re
from types import SimpleNamespace as Obj

from test_ng_088_matrix import Stub, ack, config_ack, limits, load, policy, translate
from test_ng_modbus_stream import Rig, matrix, response, scenarios
from test_ng_replay import replay
from test_ng_writer_stall import run as writer_stall

from ng_common import ROOT, PINS, PANELS, HOSTS


def host_checks(route, folder):
    name, pin = HOSTS[route]
    host = load((folder/name).read_bytes(), pin)
    assert writer_stall(host['CustomerLogWriter'])['short_write_halted']
    if route == 'P6-ext':
        return  # This test bench uses a different local maintenance permit.
    main = host['Main']
    permit = translate(main[main.index('AgentCanEdit:='):main.index('AgentPriorSession:=')],
                       AgentCore=Obj(InterfaceVersion=22, AgentVersion='test'), AgentPanel=Obj(InterfaceVersion=21),
                       AgentVersion='test', AgentEnable=True, AgentSessionAuthorized=True, AgentExclusiveSession=True,
                       AgentMaintenancePermit=True, AgentSessionId=1, AgentPriorSession=1, AgentNowMs=100)
    assert permit(AgentPermitUntilMs=101).AgentCanEdit
    assert not permit(AgentPermitUntilMs=100).AgentCanEdit
    assert not permit(AgentPermitUntilMs=300101).AgentCanEdit
    assert not permit(AgentPermitUntilMs=101, AgentPriorSession=2).AgentCanEdit
    assert not permit(AgentPriorSession=1, AgentExclusiveSession=False).AgentCanEdit
    assert not permit(AgentExclusiveSession=True, AgentSessionAuthorized=False).AgentCanEdit


def clock_session(st):
    # The translator recognizes CASE labels at line starts. Seed a synchronized clock at zero elapsed time.
    body = re.sub(r' (\d+: DelayMs)', r'\n\1', st['NG_PlatformTime'])
    clock = translate(body, MIN=min, ABS=abs, TRUNC_LINT=int, NG_ValidId=lambda _:True,
                      CONCAT=lambda *x:''.join(x), TO_STRING=lambda n,f:str(n), Reset=False,
                      TimeBasisRef='basis', DriftEvidence='test', PlatformMode=True, DriftBoundPpm=1000,
                      Connected=True, SessionId='s1', HistoryBasisRef='', HistoryUtcLowerMs=0,
                      RequestSubmitted=False, ResponseReady=False, HeartbeatSubmitted=False, ConfigGetSubmitted=False)
    clock(NowMs=100)
    assert clock.ConnectionRevision == 1 and not clock.SendAllowed
    clock(HasAnchor=True, Anchor=1000000, BaseError=10, LastSync=100, State=2, SessionChecked=True,
          NextSync=9999, HeartbeatSubmitted=True, ConfigGetSubmitted=True)
    assert clock.SendAllowed and clock.TimeValid
    clock(SessionId='s2', HeartbeatSubmitted=False, ConfigGetSubmitted=False)
    assert (clock.ConnectionRevision, clock.State, clock.TimeValid, clock.SendAllowed) == (2, 3, True, False)
    clock(NowMs=99)
    assert clock.State == 6 and not clock.SendAllowed and not clock.TimeValid
    assert clock.ErrorText == 'CLOCK_CONTINUITY_REQUIRES_MAINTENANCE'


def quality(st):
    events = []
    capture = Stub(Accepted=True, fn=lambda Kind, Quality, NowMs, **kw: events.append((Kind, Quality, NowMs)))
    code = translate(st['NG_QualityCode'])
    point = Obj(staleAfterMs=1000)
    buffer = Obj(SamplingGeneration=1, SourceStaleDue={}, StaleCheckAt=99999, ActiveSlot=1,
                 Configs={1: Obj(Generation=1, Config=Obj(Points={1: point}))})
    cursor, sample = Obj(Generation=0, Enabled=False), Obj()
    args = dict(Index=1, Buffer=buffer, Sample=sample, Cursor=cursor, Capture=capture)
    state = translate(st['NG_SourceStateCore'], Enabled=True, CheckStale=True, StaleAfterMs=1000, **args)
    result = translate(st['NG_SourceResultCore'], ConfigSlot=1, SamplingGeneration=1, ConfigGeneration=1,
                       NG_QualityCode=lambda s: code(Quality=s).NG_QualityCode, ABS=abs, NominalDueMs=0, **args)
    state(NowMs=0, UnixMs=10000)
    result(NowMs=100, UnixMs=10100, Quality='GOOD', Value=7)
    result(NowMs=200, UnixMs=10200, Quality='BAD_TIMEOUT', Value=0)
    for t in (1199, 1200, 1201):
        state(NowMs=t, UnixMs=10000+t)
        assert (sample.Quality == 'STALE') == (t >= 1200)
    assert (sample.Value, sample.LastGoodMs, cursor.LastPhysicalMonoMs, sample.Timestamp) == (7, 100, 200, 11200)
    result(NowMs=1300, UnixMs=11300, Quality='GOOD', Value=8)
    assert events == [(2, 1, 0), (1, 2, 100), (1, 5, 200), (2, 3, 1200), (1, 2, 1300)]
    assert (sample.Value, sample.LastGoodMs) == (8, 1300)


def admission(st):
    # Translate the two WORD bit tests using Python bitwise AND.
    body = st['NG_ReportPolicy'].replace('Event.Flags AND WORD#', 'Event.Flags & ').replace('WORD#0', '0')
    decisions = []
    select = translate(body, DeferCapacity=True, ABS=abs, Gap=Stub(),
                       AuditDecision=Stub(fn=lambda Reason, **kw: decisions.append(Reason)))
    cursor = Obj(HasBaseline=True, Quality=2, Value=7, SamplingGeneration=1, ConfigGeneration=1,
                 TimePresent=True, ClockRevision=1, NextDue=5000)
    point = Obj(reportMode='change', deadband=1, dataType='uint16')
    event = Obj(ConfigSlot=1, ConfigGeneration=1, SamplingGeneration=1, PointIndex=1, Kind=1, Quality=2,
                Flags=7, ClockRevision=1, NominalDueMonoMs=100, SampleSeq=1)
    b = Obj(WorkDeadlineUs=0, FreeHead=0, HighSlot=0, ActiveSlot=1, SamplingGeneration=1,
            Cursors={1: Obj(Enabled=True, ActivatedMonoMs=0, NextDueMonoMs=100)}, ReportCursors={1: cursor},
            Configs={1: Obj(Generation=1, References=5, Config=Obj(Points={1: point}))},
            PlatformTime=True, TimeValid=True, ClockRevision=1, PolicyFilteredEventsTotal=0, EligibleEventsTotal=0,
            KnownUnsentEventsTotal=0, TimeInvalidEventsTotal=0, UndecidedLostEventsTotal=0, AccountingComplete=True)
    for seq, value in enumerate((7, 8, 7, 8, 8), 1):
        event.Value, event.SampleSeq = value, seq
        b.TimeValid, b.ActiveSlot = seq != 4, 2 if seq == 5 else 1
        b.Head, b.IngressCount, b.Ingress = 1, 1, {1: event}
        select(Buffer=b)
    assert decisions == [0, 0, 0, 4, 2] and b.PolicyFilteredEventsTotal == 3
    assert b.KnownUnsentEventsTotal == b.TimeInvalidEventsTotal == b.UndecidedLostEventsTotal == 1
    assert not b.AccountingComplete


def disable_sampling(st):
    main = st['NG_Core'] if 'NG_Core' in st else st['Main']
    meters = re.findall(r'Meter\d+\(Enable := ([^,]+)', main)
    assert len(meters) == 50 and all('Active.enabled AND CaptureReady' in gate for gate in meters)
    sweep = re.search(r'CaptureSourceEnabled:=.*?;', main).group()
    gates = main[main.index('DataGate:='):main.index('(* Mandatory physical capture')]
    device = Obj(enabled=True)
    active = Obj(enabled=False, Devices={1:device}, Points={1:device})
    fb = translate(sweep+gates, Active=active, i=1, p=1, Enable=True, Mqtt=Obj(Connected=True),
                   UnixMs=100, CaptureBuffer=Obj(CaptureStopped=False), TimeMode=True,
                   NativeClock=Obj(EnqueueAllowed=True, SendAllowed=True))
    fb(TelemetryAllowed=True)
    assert not fb.CaptureSourceEnabled and fb.EnqueueGate and fb.DataGate
    assert not fb(TelemetryAllowed=False).DataGate
    if 'NG_Core' in st:
        assert not fb(TelemetryAllowed=True, Enable=False).DataGate


def reclaim(st):
    gaps = []
    gap = Stub(fn=lambda Reason, **kw: gaps.append(Reason))
    free = translate(st['NG_FreeRecord'])
    prune = translate(st['NG_PruneTerminal'], Free=free)
    end = translate(st['NG_EndBatch'], Free=free, Prune=prune, Gap=gap)
    maintain = translate(st['NG_BufferMaintenance'], GateOpen=False, MIN=min, Free=free, EndBatch=end,
                         Prune=prune, Gap=gap)
    for batch, sent in [(False, False), (True, False), (True, True)]:
        for age, full in [(899999, False), (900000, False), (900001, False), (1, True)]:
            gaps.clear()
            owned = 28800 if full else 1
            first = 0 if batch else 1
            b = Obj(WorkDeadlineUs=0, QueueHead={1:first, 2:0}, QueueTail={1:first, 2:0},
                    BatchOwners={i:Obj(State=0) for i in range(1,17)}, TerminalOwners={i:Obj(Count=0) for i in range(1,65)},
                    HighSlot=owned, OwnedCount=owned, IngressCount=int(full), FreeHead=0, FreeSlots={1:0},
                    Records={1:Obj(ConfigSlot=1, SampleSeq=1, CompletedMonoMs=50)}, Configs={1:Obj(References=owned)},
                    BatchRefs={1:1}, BatchGenerations={1:1}, RecordStates={1:2 if batch else 1},
                    RecordGenerations={1:1}, BatchRefGenerations={1:1}, TerminalIndex=0, TerminalRefs={},
                    TerminalRefGenerations={}, KnownUnsentEventsTotal=0, UncertainDeliveryEventsTotal=0,
                    UncertainRetainedEvents=0, DroppedUnsentBatches=0, TombstonePrunedBatchesTotal=0)
            if batch:
                b.BatchOwners[1] = Obj(State=2, Count=1, OrderSeq=1, CreatedMs=100, Digest='fixture')
            end.ns['Dropped'] = 0
            maintain(Buffer=b, Dropped=0, NowMs=age+(100 if batch else 50), Packets={1:Obj(WasSent=sent, MessageId='batch-1')})
            expired = age >= 900000
            removed = full or expired
            assert gaps == ([6] if expired else [5] if full else [])
            assert b.KnownUnsentEventsTotal == int(removed and not sent)
            assert b.UncertainDeliveryEventsTotal == int(removed and sent)
            assert b.UncertainRetainedEvents == int(expired and sent)
            assert b.TombstonePrunedBatchesTotal == int(full and sent)
            assert b.DroppedUnsentBatches == int('NG_Core' in st and batch and not sent and removed)
            if 'Dropped:=Dropped+UDINT#1' in st['NG_EndBatch']:
                assert end.Dropped == int(batch and not sent and removed)
            assert b.OwnedCount == owned - int(removed and (not sent or full))


def slow_link(route, st):
    slow, fast = Rig(st), Rig(st)
    for t in range(0, 6601, 20):
        slow.run(t, {})
        fast.run(t, {80: response(1)})
    assert fast.results == [(100, 'GOOD', 230.5)]
    if route in ('P3', 'P5'):
        assert slow.results == [(2020, 'BAD_TIMEOUT', 0.0)]
        assert Rig(st).run(2100, {2000: response(1)[:6]}).results == slow.results
        return 'single, timeout 2020'
    assert slow.results == [(6460, 'BAD_TIMEOUT', 0.0)]
    assert len(matrix(st)) == 52
    cases = scenarios(st)
    if route == 'P6-ext':
        source = (ROOT/'src/NG_Modbus.st').read_text(encoding='utf8')
        assert st == source.rsplit('END_VAR\n', 1)[1].rstrip().removesuffix('END_FUNCTION_BLOCK').strip()
        assert cases['partial_timeout'].results == [(3000, 'GOOD', 230.5)]
        for key in ('previous', 'old_then_new', 'new_then_old'):
            assert cases[key].results == [(3000, 'GOOD', 230.5), (8800, 'GOOD', 230.5)]
    else:
        assert cases['partial_timeout'].results == [(5200, 'BAD_TIMEOUT', 0.0)]
        assert cases['previous'].results[-1] == (12540, 'BAD_TIMEOUT', 0.0)
        for key in ('old_then_new', 'new_then_old'):
            assert cases[key].results[-1] == (13240, 'BAD_TIMEOUT', 0.0)
    return [cases[key].results[-1] for key in ('partial_timeout', 'previous', 'old_then_new')]


if __name__ == '__main__':
    for route, (path, pin) in PINS.items():
        if route == 'P6-ext' and not path.is_file():
            print('SKIP P6-ext, external release not available')
            continue
        st = load(path.read_bytes(), pin)
        panel = load(path.with_name('NG_HMI.pcwlx').read_bytes(), PANELS[route]) if route in PANELS else st
        if route in HOSTS:
            host_checks(route, path.parent)
        limits(st, panel)
        assert (len(ack(st)), len(config_ack(st)), len(policy(st['NG_ReportPolicy']))) == (19, 5, 12)
        quality(st)
        clock_session(st)
        disable_sampling(st)
        admission(st)
        reclaim(st)
        result = replay(route, st)
        print(route, 'PASS, sends', result['send_times_ms'], 'stream', slow_link(route, st['NG_Modbus']))
