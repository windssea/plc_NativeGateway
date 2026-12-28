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
REVIEW_SHA = '7f277f22d368bc7bbbebdf0099932f39766fca066d8b454046ebfc748f49bee8'
# Added after the 2.2.9 guide. Pin the original bytes from commit
# 4b039d5fff35f3abb082d8122b4f4444fbbb1147, independently of the guide review.
LOG_SOURCES = {
    'projects/libraries/NG_Core/source/MinuteHost.st': '422020411297961fda272a9495e787254bb6917c980da6163f43e9da7d5d7746',
    'projects/libraries/NG_Core/source/logs/Minute.st': '2ac31bdb060f01d11dcce3a897db5ee7b3fca51dada8817dbce6e38a2b1d9579',
    'projects/libraries/NG_Core/source/logs/Minute.var': 'd24f172578c12c5f8664bc5b4dabfe648b8ff744c3ba845b32f20e40ec9ebf47',
    'projects/libraries/NG_Core/source/logs/Registered.st': '015ed753886ce89957f31a0949676244b6f49727789166e6415488494a270fd8',
    'projects/libraries/NG_Core/source/logs/Registered.var': '36f3ad6c55600bdb25c1374603899691c05645cb569d4df3a43313e1ec0a0d95',
    'projects/libraries/NG_HMI/AXCF2152/MinuteStatus.st': '9f965030f89d1c70c68870d154c69fb0d8389f49ca562a5dec8416079002eb8b',
}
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
    # Pin the Git blob independent of the checkout's text line endings.
    review = REVIEW.read_bytes().replace(b'\r\n', b'\n')
    if sha256(review).hexdigest() != REVIEW_SHA:
        raise ValueError('Guide review manifest changed')
    frozen = json.loads(review)
    if frozen.keys() & LOG_SOURCES.keys():
        raise ValueError('Log sources overlap the guide review')
    expected = {**frozen, **LOG_SOURCES}
    actual = hashes()
    changed = [key for key in sorted(actual.keys() | expected.keys()) if actual.get(key) != expected.get(key)]
    if changed:
        raise ValueError('Review guide and source changes: ' + ', '.join(changed[:10]))
    return dict(reviewedInputs=len(frozen), pinnedLogSources=len(LOG_SOURCES), kits=1, version='2.2.9', externalLibraries=2,
                bindings=len(tags), guides=len(pages), controllerVerified=False)


if __name__ == '__main__':
    print(verify())
