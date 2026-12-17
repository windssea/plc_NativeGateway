"""Offline checks for the reviewed 2.2.9 libraries and both public guides."""
from contextlib import redirect_stdout
import csv
from io import StringIO
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import runpy
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
LIBS = ROOT / 'projects/libraries'
KIT = LIBS / 'AXCF2152-2.2.9'
GUIDE = ROOT / 'docs/guide-229'
REVIEW = Path(__file__).with_name('ng_guide_229_review.json')
MANIFEST_SHA = 'aa33888165b20bc56de6d1b447df242d7ecbedd2da48b1fc43fbf71a63142576'
CASES = ('empty', 'logger')
SNIPPETS = ('Globals.st', 'Main.vars.st', 'Main.st', 'tags.csv')


def hashes():
    files = set(GUIDE.glob('*.html'))
    for folder in (LIBS / 'NG_Core/source', LIBS / 'NG_HMI/AXCF2152', LIBS / 'NG_HMI/host',
                   GUIDE / 'empty', GUIDE / 'logger'):
        files.update(p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def check_package():
    manifest = (KIT / 'checksums.json').read_bytes()
    if sha256(manifest).hexdigest() != MANIFEST_SHA:
        raise ValueError('Unreviewed 2.2.9 manifest')
    # Authenticate the bundled offline verifier before loading its check() function.
    verifier = KIT / 'verify.py'
    if sha256(verifier.read_bytes()).hexdigest() != json.loads(manifest)['verify.py']:
        raise ValueError('Unreviewed verifier')
    with redirect_stdout(StringIO()):
        runpy.run_path(str(verifier))['check']()
    with ZipFile(KIT / 'CustomerHost.pcwex') as host:
        main = host.read('PROJECT/Logical%20Elements/Main.pou/Code.st').decode('utf-8-sig').replace('\r\n', '\n')
        page, = (n for n in host.namelist() if n.endswith('Gateway.hmi/Definition.hmipagedef'))
        bindings = [(p.get('ParameterID'), p.findtext('SourceInstance/Name'))
                    for p in ET.fromstring(host.read(page)).findall('.//Parameter')]
    for name in ('NG_Core', 'NG_HMI'):
        with ZipFile(KIT / (name + '.pcwlx')) as lib:
            if ET.fromstring(lib.read('@ReleasedLibraryData@.xml')).findtext('.//CompileCheck') != 'True':
                raise ValueError('Supplier compile check disabled: ' + name)
            if name == 'NG_HMI':
                panel = 'PROJECT/Logical%20Elements/NG_GatewayPanel.hmisymbol/'
                params = [(p.get('Id'), p.get('Name')) for p in ET.fromstring(lib.read(panel + 'Parameters'))]
                definition = ET.fromstring(lib.read(panel + 'Definition'))
                if (len(params) != 6 or len(dict(params)) != 6 or sorted(params) != sorted(bindings)
                        or len(definition.findall('.//Action')) != 190 or len(definition.findall('.//HmiObject')) != 509):
                    raise ValueError('Gateway panel contract changed')
    return main, {name for _, name in bindings}


def check_case(case, page, main, tags):
    text = page.read_text(encoding='utf-8-sig')
    blocks = [unescape(s).strip() for s in re.findall(r'<pre>(.*?)</pre>', text, re.S)]
    if '2.2.9' not in text or len(blocks) != 8:
        raise ValueError('Unexpected guide version or layout: ' + case)
    for name, block in zip(SNIPPETS, blocks[-4:]):
        if (GUIDE / case / name).read_text(encoding='utf-8-sig').strip() != block:
            raise ValueError('Guide snippet mismatch: ' + case + '/' + name)
    if case == 'logger' and blocks[-2] != main.strip():
        raise ValueError('Logger guide differs from CustomerHost')
    rows = [r[3] for r in csv.reader(blocks[-1].splitlines()) if r[0] == 'Gateway']
    if sorted(rows) != sorted(tags):
        raise ValueError('Gateway tag mismatch: ' + case)


def verify():
    main, tags = check_package()
    pages = sorted(GUIDE.glob('*.html'))
    if len(pages) != 2:
        raise ValueError('Expected both public guides')
    for case, page in zip(CASES, pages):
        check_case(case, page, main, tags)
    frozen = json.loads(REVIEW.read_bytes())
    actual = hashes()
    changed = [key for key in sorted(actual.keys() | frozen.keys()) if actual.get(key) != frozen.get(key)]
    if changed:
        raise ValueError('Review guide and source changes: ' + ', '.join(changed[:10]))
    return dict(reviewedInputs=len(actual), kits=1, version='2.2.9', externalLibraries=2,
                bindings=len(tags), guides=len(pages), controllerVerified=False)


if __name__ == '__main__':
    print(verify())
