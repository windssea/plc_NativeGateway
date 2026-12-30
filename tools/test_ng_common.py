"""Exercise the A4 shared worksheets with the route's real capture and simulated RAM."""
import csv
import json
import re
from types import SimpleNamespace as Obj
from unittest import TestCase, main

import ng_common as common
from test_ng_088_matrix import Stub, translate
from test_ng_x1 import admission, clock_session, disable_sampling, reclaim
from test_ng_replay import replay


def exercise(st):
    cursor, sample = Obj(Enabled=False, Generation=0), Obj(Value=88, Timestamp=100, LastGoodMs=99)
    point = Obj(staleAfterMs=1000)
    buffer = Obj(Cursors={1:cursor}, ActiveSlot=1, SamplingGeneration=1, TimeValid=True, PlatformTime=True,
                 Configs={1:Obj(Generation=1, Config=Obj(Points={1:point}), References=0)},
                 LayoutValid=True, CaptureStopped=False, SourceStaleDue={}, StaleCheckAt=9999, NextSampleSeq=0,
                 ClockRevision=1, Scratch=Obj(), IngressCount=0, Tail=1, Ingress={}, CapturedEventsTotal=0,
                 CancelledReadsTotal=0, SourceTimestampRepeatTotal=0)
    capture = st['NG_CaptureCore'].replace('Flags OR WORD#','Flags | ').replace('Flags AND WORD#','Flags & ')
    core = translate(capture.replace('WORD#',''), Audit=Stub())
    code = translate(st['NG_QualityCode'])
    args = dict(Index=1, Buffer=buffer, Cursor=cursor, Sample=sample)
    state = translate(st['NG_SourceStateCore'], Enabled=True, StaleAfterMs=1000, CheckStale=True, Capture=core, **args)
    read = translate(st['NG_SourceResultCore'], Capture=translate(st['NG_Capture'],Core=core), ABS=abs,
                     NG_QualityCode=lambda q:code(Quality=q).NG_QualityCode, NominalDueMs=0, ConfigSlot=1,
                     ConfigGeneration=1, SamplingGeneration=1, **args)
    state(NowMs=0, UnixMs=10000)
    assert (sample.Value, sample.Timestamp, sample.LastGoodMs) == (0, 0, 0)
    read(NowMs=100, UnixMs=10100, Quality='GOOD', Value=7)
    read(NowMs=200, UnixMs=10200, Quality='BAD_TIMEOUT', Value=0)
    for t in (1199, 1200, 1201):
        state(NowMs=t, UnixMs=10000+t)
        assert sample.Quality == ('BAD_TIMEOUT' if t < 1200 else 'STALE')
    assert (sample.Value, sample.Timestamp, sample.LastGoodMs) == (7, 10100, 100)
    assert (cursor.LastPhysicalMonoMs, cursor.LastPhysicalUtcMs) == (200, 10200)
    for label in ('UNKNOWN','STALE'):
        assert not read(NowMs=1250, UnixMs=11250, Quality=label).Accepted
    assert cursor.LastPhysicalMonoMs == 200 and buffer.IngressCount == 4
    read(NowMs=1260, UnixMs=11260, Quality='BAD_TIMEOUT', Value=0)
    assert sample.Quality == 'BAD_TIMEOUT' and cursor.LastPhysicalMonoMs == 1260
    assert (sample.Value, sample.Timestamp, sample.LastGoodMs) == (7, 10100, 100)
    read(NowMs=1270, UnixMs=11270, Quality='GOOD', Value=8)
    assert (sample.Value, sample.Timestamp, sample.LastGoodMs) == (8, 11270, 1270)
    assert [(e.Kind,e.Quality,e.CapturedUtcMs) for e in buffer.Ingress.values()] == [
        (2,1,10000),(1,2,10100),(1,5,10200),(2,3,11200),(1,5,11260),(1,2,11270)]
    with (common.ROOT/'docs/C1-2152-quality.csv').open(encoding='utf8') as fixture:
        for event,row in zip(buffer.Ingress.values(),csv.DictReader(fixture),strict=True):
            assert (event.CompletedMonoMs,event.Kind,event.Quality,event.CapturedUtcMs) == (
                int(row['mono_ms']),int(row['kind']),code(Quality=row['quality']).NG_QualityCode,
                int(row['point_timestamp_ms']))
            assert (event.Value if event.Quality==2 else None)==json.loads(row['data_value'])
    buffer.TimeValid = False
    read(NowMs=1400, UnixMs=11400, Quality='GOOD', Value=9)
    assert (sample.Value, sample.Timestamp, sample.LastGoodMs) == (9, 0, 1400)
    assert not cursor.HasPhysicalUtc and buffer.Ingress[7].CapturedUtcMs == 0
    buffer.TimeValid = True
    read(NowMs=1500, UnixMs=11500, Quality='GOOD', Value=10, SamplingGeneration=2)
    assert not read.Accepted and buffer.CancelledReadsTotal == 1 and sample.Timestamp == 0
    read(NowMs=1600, UnixMs=11600, SamplingGeneration=1)
    assert (sample.Value, sample.Timestamp, sample.LastGoodMs) == (10, 11600, 1600)
    buffer.SamplingGeneration = 2
    state(NowMs=1700, UnixMs=11700)
    assert sample.Quality == 'UNKNOWN' and not cursor.HasPhysical
    assert (sample.Value, sample.Timestamp, sample.LastGoodMs, cursor.LastPhysicalUtcMs) == (0,0,0,0)


class SharedTests(TestCase):
    def test_frozen_dev(self):
        versions = {
            'P3': ('AXCF1252/native-0.8.12-dev.03dc0a666c1ba320', 'ff19b67dbb0b9c69702de2e5130dd109edd91700ce8a001a8114e884df833463'),
            'P5': ('AXCF2152/native-0.8.12-dev.e6a35c4e265fdddd', 'c54106db08cdcdb6ba969d4345c47ad6f1c2c53f745640c1baf329ca44fca814'),
        }
        for route, (folder, digest) in versions.items():
            base = common.pinned(*common.ENGINEERING[route])
            root = common.ROOT/'projects/releases'/folder
            record = json.loads((root/'release.json').read_bytes())
            self.assertEqual((record['target'],record['version'],record['project_sha256']),
                             (root.parent.name,root.name,digest))
            frozen = common.pinned(root/'project.pcwex', digest)
            self.assertEqual(base.keys(), frozen.keys())
            key = common.LOGIC+'Main.pou/Code.st'
            expected = re.sub(rb'"agentVersion":"[^"]+"', f'"agentVersion":"{root.name}"'.encode(), base[key])
            self.assertEqual(frozen[key],expected)
            self.assertEqual({n for n in base if base[n]!=frozen[n]},
                             {key} | {common.LOGIC+p+'.pou/Code.st' for p in common.A4})
            st = common.worksheets(frozen)
            self.assertEqual({p:st[p] for p in common.A4}, common.development_inputs(route, common.sources()))
            exercise(st)

    def test_routes(self):
        source = common.sources()
        for route in common.PINS:
            with self.subTest(route=route):
                archive, _ = common.baseline(route)
                original = common.worksheets(archive)
                st = original | common.development_inputs(route, source)
                self.assertEqual({k for k in st if st[k] != original[k]}, set(common.A4))
                exercise(st)
                clock_session(st)
                disable_sampling(st)
                admission(st)
                reclaim(st)
                replay(route, st)

    def test_wrong_model_and_interface(self):
        with self.assertRaises(ValueError):
            common.pinned(common.PINS['P4'][0], common.PINS['P6'][1])
        core, _ = common.baseline('P4')
        core[common.LOGIC+'NG_SourceStateCore.pou/Variables.var'] += b'\nVAR x : BOOL; END_VAR'
        with self.assertRaises(ValueError):
            common.common_updates(core, common.sources())


if __name__ == '__main__':
    main()
