"""Replay the published and development NG_Modbus worksheets. No network or PLC."""
import struct
from pathlib import Path
from types import SimpleNamespace as Obj

from test_ng_088_matrix import Stub, load, modbus, translate

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'projects/libraries/AXCF2152-2.2.10/NG_Core.pcwlx'
PIN = '164f025ebac9c445d1b4d0addf42852d3738ac4bf1bef6f4e8b6cf207c6aab34'


def response(tid, value=230.5, exception=None):
    pdu = (bytes([132, exception]) if exception is not None
           else b'\x04\x04' + struct.pack('>f', value))
    return struct.pack('>HHHB', tid, 0, len(pdu)+1, 1) + pdu


def matrix(st):
    # The legacy matrix alternates a whole write with its exact peer read.
    data = bytearray()

    def read(n):
        block = bytes(data[:n])
        del data[:n]
        return block

    wire = Obj(getsockname=lambda: ('127.0.0.1', 502), sendall=data.extend, recv=read)
    cases = modbus(st, wire, wire)
    assert not data
    return cases


class Rig:
    def __init__(self, st, scan_ms=20):
        if scan_ms <= 0:
            raise ValueError('Positive scan interval required')
        self.scan_ms = scan_ms
        self.results, self.requests = [], []

        def emit(Index, Samples, Quality, Value, NowMs, **kw):
            Samples[Index].Quality = Quality
            self.results.append((NowMs, Quality, Value))

        def poll(Cursor, PeriodMs, **kw):
            Cursor.NextDueMonoMs += PeriodMs

        def real(REQ, BUFFER, **kw):
            if REQ:
                self.fb.ns['FloatValue'] = struct.unpack('>f', bytes(BUFFER))[0]

        self.fb = translate(st,
            Socket=Stub(ACTIVE=True, HANDLE=1, BUSY=False), Send=Stub(ERROR=False, DONE=True),
            Receive=Stub(ERROR=False, NDR=False), ToFloat=Stub(fn=real),
            PollSlot=Stub(fn=poll, NominalDueMs=0), SourceResult=Stub(fn=emit, Accepted=True),
            Enable=True, Reset=False, MaxMergeGap=16, MaxGapSpan=40, State=15, LastRttMs=780,
            MaxTimeoutRetries=2, InterFrameGapMs=0, FloatValue=0, UnixMs=1800000000000,
            Device=Obj(host='127.0.0.1', enabled=True, unitId=1, port=502, retryCount=2,
                       PointCount=1, PointStart=1, requestTimeoutMs=2000, connectTimeoutMs=3000,
                       maxReadRegisters=120, hasMaxRegisterGap=False),
            Points=[None, Obj(enabled=True, area='input_register', address=0, dataType='float32',
                              byteOrder='ABCD', scale=1, offset=0, pollIntervalMs=8000)],
            Buffer=Obj(PollStartBudget=2, ConnectBudget=2, SourceWorkUs=0, ActiveSlot=1,
                       SamplingGeneration=1, Configs={1: Obj(Generation=1)},
                       Cursors={1: Obj(NextDueMonoMs=0)}), Samples={1: Obj(NextPollMs=0)},
            Tx=[0]*12, Rx=[0]*520, Decode=[0]*4, LateIds=[0]*11,
            BlockIndices=[0]*65, SavedNextDue=[0]*65, BlockNominalDue=[0]*65)
        self.now = 0

    def run(self, until, chunks):
        fb = self.fb
        while self.now <= until:
            data = chunks.get(self.now, b'')
            if data:
                assert fb.State == 30 and len(data) <= 260, (self.now, fb.State)
            fb.Receive.NDR, fb.Receive.DATA_CNT = bool(data), len(data)
            fb.Buffer.PollStartBudget = 2
            if fb.State == 20:
                tid, proto, size, unit, fc, addr, count = struct.unpack('>HHHBBHH', bytes(fb.Tx))
                assert (proto, size, unit, fc, addr, count) == (0, 6, 1, 4, 0, 2)
                self.requests.append((self.now, tid))
            fb(NowMs=self.now, Chunk=data)
            self.now += self.scan_ms
        return self


def scenarios(st):
    # First slot succeeds on retry. Its missing response arrives before the next valid reply.
    def previous(chunks):
        return Rig(st).run(14800, {2980: response(2), **chunks})

    old, new = response(1, 1.0), response(3)
    return {
        'previous': previous({8080: old, 8780: new}),
        'new_then_old': previous({8780: new+old}),
        'old_then_new': previous({8780: old+new}),
        'partial_timeout': Rig(st).run(6600, {2000: old[:6], 2980: old[6:]+response(2)}),
        'last_retry': Rig(st).run(6600, {4900: new+response(2, 1.0)+old}),
        'exception_prefix': Rig(st).run(6600, {2980: response(2, exception=11)+old[:5],
                                               4000: old[5:]+new}),
        'exception_then_silence': Rig(st).run(6600, {80: response(1, exception=11)}),
        'no_response': Rig(st).run(6600, {}),
        'exceptions': Rig(st).run(6600, {780: response(1, exception=11),
            1780: response(2, exception=11), 2780: response(3, exception=11)}),
    }


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    frozen = load(CORE.read_bytes(), PIN)['NG_Modbus']
    current = (ROOT/'src/NG_Modbus.st').read_text(encoding='utf8').rsplit('END_VAR\n', 1)[1]
    current = current.rstrip().removesuffix('END_FUNCTION_BLOCK')
    baseline = matrix(frozen)
    assert matrix(current) == baseline
    print(len(baseline), 'unchanged Modbus matrix cases')
    before, after = scenarios(frozen), scenarios(current)
    for key, case in after.items():
        print(key, before[key].results, '->', case.results, case.requests)
    assert before['previous'].results[-1] == (12540, 'BAD_TIMEOUT', 0.0)
    assert after['exception_prefix'].results == [(4020, 'GOOD', 230.5)]
    assert before['exception_then_silence'].results == after['exception_then_silence'].results == [
        (4540, 'BAD_TIMEOUT', 0.0)]
    assert before['last_retry'].results == [(4920, 'BAD_PROTOCOL', 0.0)]
    assert after['last_retry'].results == [(4920, 'GOOD', 230.5)]
    assert after['previous'].requests == [(40, 1), (2260, 2), (8040, 3)]
    for case in ('previous', 'new_then_old', 'old_then_new'):
        assert after[case].results == [(3000, 'GOOD', 230.5), (8800, 'GOOD', 230.5)]
    assert after['partial_timeout'].results == [(3000, 'GOOD', 230.5)]
    for key, quality in [('no_response','BAD_TIMEOUT'), ('exceptions','BAD_PROTOCOL')]:
        assert after[key].results == before[key].results and after[key].results[0][1] == quality
        assert len(after[key].requests) == 3

    for split in range(1, 13):
        old = response(1, 1.0)
        rig = Rig(current).run(6600, {2000: old[:split], 2980: old[split:]+response(2)})
        assert rig.results == [(3000, 'GOOD', 230.5)]
        rig = Rig(current).run(6600, {780: old[:split], 800: old[split:]})
        assert rig.results == [(820, 'GOOD', 1.0)]
        # A partial late suffix may straddle the next poll on this same connection.
        rig = Rig(current).run(9000, {2980: response(2)+old[:split], 8780: old[split:]+response(3)})
        assert rig.results == [(3000, 'GOOD', 230.5), (8800, 'GOOD', 230.5)]

    # An unexpected ID, duplicate, bad MBAP, wrong unit or function is never a value.
    good = response(1)
    for bad in (response(9), good+good, good[:3]+b'\x01'+good[4:],
                good[:4]+b'\x01\x00'+good[6:], good[:6]+b'\x02'+good[7:],
                good[:7]+b'\x03'+good[8:]):
        rig = Rig(current)
        rig.fb.Device.retryCount = 0
        rig.run(900, {780: bad})
        assert len(rig.results) == 1 and rig.results[0][1:] == ('BAD_PROTOCOL', 0.0)
    rig = Rig(current).run(6600, {2980: response(1, 1.0)})
    assert rig.results == [(6460, 'BAD_TIMEOUT', 0.0)]
    assert rig.fb.State == 90 and rig.fb.RetryAt == 8585 and rig.fb.LateCount == 0
    rig = Rig(current)
    rig.fb.ns.update(Transaction=65535, LateCount=1)
    rig.fb.LateIds[1] = 0
    rig.run(900, {780: response(0)})
    assert rig.results == [(800, 'GOOD', 230.5)] and rig.fb.LateCount == 0
    # A full receive chunk after a prefix must still fit, even with a fresh ADU.
    large = struct.pack('>HHHBBB', 1, 0, 243, 1, 4, 240) + bytes(240)
    rig = Rig(current).run(3200, {2000: large[:2], 2980: large[2:]+response(2)})
    assert rig.results == [(3000, 'GOOD', 230.5)]
    print('All stream checks passed')


if __name__ == '__main__':
    main()
