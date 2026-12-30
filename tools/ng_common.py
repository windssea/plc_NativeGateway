"""Verify frozen delivery sets and select only proven common ST for development."""
import re
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from build_dual_scale_candidates import BASE_1252, BASE_1252_SHA, split_pou
from build_ng_core import CUSTOMER_CORE_SHA, LOGIC, ROOT, read_archive, read_text
from verify_ng_stream import dependency, require

CUSTOMER = ROOT / 'projects/customer'
PINS = {
    'P3': (CUSTOMER/'standalone/AXCF1252/Customer.pcwex', 'd8fe0a80386d8b8dd231739c7131a5e5ce0fe576a069f60067cb39a2e292e560'),
    'P4': (CUSTOMER/'AXCF1252-2.2.12/NG_Core.pcwlx', 'de6f3adcfed517cee8dda81cf966221f62e7bbc8e74fcfedcf3a52776de0edc6'),
    'P5': (CUSTOMER/'standalone/AXCF2152/Customer.pcwex', '68aceec1b2dbe79216440644ea12668eebd0a9cb2b5bd946fb77e4afda73c14c'),
    'P6': (CUSTOMER/'AXCF2152-2.2.12/NG_Core.pcwlx', '7cd501d776181f5058b50c35212766f5a00060bb4d3311f45f22dd830968bc34'),
    'P6-ext': (Path('D:/NG/2.2.15/NG_Core.pcwlx'), '0a705d5e612c7661f1fa26528358316a48652fc558f485934c00ec491cbf5672'),
}
PANELS = {
    'P4': '981cff36e587f23e52950fef4c10a3c14b087ac9445809f9fca2a3677e7e66fd',
    'P6': 'c47d6028bcbe288267e878a6d8665287bc33b05f76796ff7b677b4d098dd000c',
    'P6-ext': '67022b882372b4c346ad6e7d59ff13bcae3c285838c7765bbe306998a7245d5a',
}
HOSTS = {
    'P4': ('CustomerHost.pcwex', 'b0bfc39ea15f74c6e162e7bf350b0bd24cd013b8a6b61f6263323398b527a3a8'),
    'P6': ('CustomerHost.pcwex', '7d9bce999a5db68fc7e76c4dea06b745ad7086cccdc1e170d5ca720e7a1d8631'),
    'P6-ext': ('host/NativeGateway.pcwex', '69761ade3687d324a9caed37c24061e67c62ba16d403814abac6d9cb8d80c372'),
}
SUPPLIERS = {
    'P4': ('ff0d8d0e1f3c24ffa787374698f1edb17d1492f4739386b345b23b1491784f80',
           'ae667b761265b7a78bbdf080543873adc6b8422760beb1b5cb989f204c67d363'),
    'P6': (CUSTOMER_CORE_SHA, '5850366aedf16d419727b696be23376c0fa79f7f072ec1dcd4bddce390acdd69'),
    'P6-ext': ('3acf7ea67fd594f7f3368fc3f19dc7b78df04879cd61bcf2a3ce1626b37cfccd',
               '620e283fb76db0cc2e9b1c3430beee92c4c319490cd589f3a76f5ddd6a0343d5'),
}
ENGINEERING = {
    'P3': (BASE_1252, BASE_1252_SHA),
    'P5': (ROOT/'NativeGateway.pcwex', '42d246435b950a8352e8dd2421319e546aff3fb8fb9cfb823070d4139279e4fb'),
}
A4 = ('NG_SourceStateCore', 'NG_SourceResultCore')


def pinned(path, digest):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, f'Unreviewed archive: {path}')
    return read_archive(BytesIO(raw))


def worksheets(files):
    return {path.split('/')[-2].removesuffix('.pou'): read_text(data).strip()
            for path, data in files.items() if path.endswith('.st')}


def variables(files, name):
    text = read_text(files[LOGIC+name+'.pou/Variables.var'])
    return re.sub(r" \{Id\('[0-9a-f-]+'\)\}", '', text).strip()


def sources():
    result = {}
    for path in (ROOT/'src').glob('*.st'):
        text = path.read_text(encoding='utf-8-sig')
        if path.stem in A4:
            require(text.startswith(f'FUNCTION_BLOCK {path.stem}\n') and text.rstrip().endswith('END_FUNCTION_BLOCK'),
                    f'Unexpected shared FB: {path.name}')
        result[path.stem] = split_pou(text)
    return result


def baseline(route):
    path, digest = PINS[route]
    core = pinned(path, digest)
    if route not in HOSTS:
        return core, {}
    panel = pinned(path.with_name('NG_HMI.pcwlx'), PANELS[route])
    name, host_pin = HOSTS[route]
    host = pinned(path.parent/name, host_pin)
    if route == 'P6-ext':
        pinned(path.parent/'host/NG_Core.pcwlx', digest)
        pinned(path.parent/'host/NG_HMI.pcwlx', PANELS[route])
    dependency(host, 'NG_Core', core)
    dependency(host, 'NG_HMI', panel)
    dependency(panel, 'NG_Core', core)
    main = worksheets(host)['Main']
    for lib, pou, version, filename, pin in (
        (core, 'NG_Core', 22, 'NG_Core_Supplier.pcwex', SUPPLIERS[route][0]),
        (panel, 'NG_HMI_Bridge', 21, 'SessionSupplier.pcwex', SUPPLIERS[route][1]),
    ):
        supplier = pinned(path.with_name(filename), pin)
        require(worksheets(lib) == worksheets(supplier), f'{route} {pou} worksheet drift')
        require(all(variables(lib, n) == variables(supplier, n) for n in worksheets(lib)),
                f'{route} {pou} declaration drift')
        require(f'InterfaceVersion : UINT := {version};' in variables(lib, pou)
                and f'InterfaceVersion=UINT#{version}' in main, f'{route} {pou} interface')
    return core, panel


def common_updates(files, source):
    updates = {}
    for name in A4:
        declaration, code = source[name]
        require(variables(files, name) == declaration.strip(), f'Interface drift: {name}')
        updates[name] = code.strip()
    return updates


def development_inputs(route, source):
    """Return detached worksheet replacements, never a modified release library."""
    core, _ = baseline(route)
    if route in ENGINEERING:
        parent = pinned(*ENGINEERING[route])
        original, customer = worksheets(parent), worksheets(core)
        delta = {p for p in original.keys() | customer.keys() if original.get(p) != customer.get(p)}
        require(delta == {'Main','NG_HmiEdit','NG_TimeResponseChecks'}, route+' engineering origin')
    else:
        parent = pinned(PINS[route][0].with_name('NG_Core_Supplier.pcwex'), SUPPLIERS[route][0])
    changes = common_updates(parent, source)
    require(changes == common_updates(core, source), route+' source interface drift')
    return changes


def stream_2152(files):
    """Same three changes for the pinned 0.8.8 standalone and the supplier generator."""
    source = sources()
    changes = development_inputs('P6-ext', source)
    require(changes == common_updates(files, source), 'A4 interface mismatch')
    released = pinned(*PINS['P6-ext'])
    declaration, body = source['NG_Modbus']
    require(declaration.strip() == variables(released, 'NG_Modbus') and
            body.strip() == worksheets(released)['NG_Modbus'], 'Unreviewed slow-link revision')
    require(declaration.split('\nVAR\n')[0] == variables(files, 'NG_Modbus').split('\nVAR\n')[0],
            'Modbus interface changed')
    return {name: source[name] for name in (*A4, 'NG_Modbus')}


def verify():
    source = sources()
    programs, panels = {}, {}
    for route in PINS:
        core, panel = baseline(route)
        programs[route] = worksheets(core)
        if panel:
            panels[route] = worksheets(panel)
        development_inputs(route, source)
        delta = sorted(n for n, text in programs[route].items()
                       if n not in A4 and (n not in source or source[n][1].strip() != text))
        print(route, 'retained variant worksheets:', ', '.join(delta))
    same = {name for name, body in programs['P3'].items()
            if all(st.get(name) == body for st in programs.values())}
    require(len(same) == 44 and set(A4) <= same, 'Unexpected common worksheet set')
    for name in same - set(A4) - {'NG_TimeResponseChecks'}:
        require(source[name][1].strip() == programs['P3'][name], 'Unreviewed common change: '+name)
    require(panels['P4'] == panels['P6'], 'Panel model drift')
    require({n for n in panels['P6'] if panels['P6'][n] != panels['P6-ext'][n]} == {'NG_UiText'},
            'Unexpected external panel drift')
    for name in ('NG_Utf8Label', 'NG_UiJoin'):
        require(source[name][1].strip() == panels['P4'][name], 'Panel source drift: '+name)
    meter = source['NG_Modbus']
    external = pinned(*PINS['P6-ext'])
    require(meter[0].strip() == variables(external, 'NG_Modbus')
            and meter[1].strip() == programs['P6-ext']['NG_Modbus'] != programs['P6']['NG_Modbus'],
            'External stream source mismatch')
    print('43 shared core bodies including A4, 2 panel helpers. No verified rollback package.')


if __name__ == '__main__':
    verify()
