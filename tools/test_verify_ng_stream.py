"""Offline negative checks using the unsigned output and unchanged released inputs."""
from pathlib import Path
import sys
from unittest.mock import patch

import verify_ng_stream as stream
from build_ng_core import CUSTOMER_CORE, LOGIC, read_archive


def must_fail(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f'Unexpected acceptance by {fn.__name__}')


def main(folder):
    source = read_archive(folder/'NG_Core_Supplier.pcwex')
    harness = read_archive(folder/'compile-carrier.pcwex')
    stream.verify(folder)
    for key in (LOGIC+'NG_SourceResultCore.pou/Worksheet_1.st', LOGIC+'NG_SourceStateCore.pou/Worksheet_1.st',
                stream.CORE+'Worksheet_1.st', stream.CORE+'Variables.var',
                stream.METER+'Variables.var', stream.METER+'Worksheet_1.st', LOGIC+'NoName.dt'):
        must_fail(stream.check_candidate, {**source, key: source[key]+b' bad'}, harness)
    bad = dict(harness)
    bad[LOGIC+'Main.pou/Code.st'] = bad[LOGIC+'Main.pou/Code.st'].replace(b'Enable:=FALSE', b'Enable:=TRUE')
    must_fail(stream.check_candidate, source, bad)
    must_fail(stream.check_candidate, source, {**harness, 'unexpected': b'NG-HUB-test'})
    # Resolve old sidecars in memory only. Never create a library or change a signature.
    legacy = CUSTOMER_CORE.parent
    wrong = legacy.parent/'AXCF1252-2.2.12'
    from ng_common import PINS
    for root in (legacy, wrong, PINS['P6-ext'][0].parent):
        def read(path):
            return read_archive(root/path.name if path.suffix == '.pcwlx' else path)
        with patch.object(stream, 'read_archive', read):
            must_fail(stream.check_reissued, folder, False)
    panel = read_archive(legacy/'NG_HMI.pcwlx')
    must_fail(stream.dependency, panel, 'NG_Core', read_archive(wrong/'NG_Core.pcwlx'))
    print('13 negative supplier, carrier and library checks passed')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
