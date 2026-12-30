"""Stage only unsigned queue-caption candidates, preserving the original 2.2.19 Core."""
import asyncio
from hashlib import sha256
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent_brand import brand_label
from build_ng_core import ROOT, write_archive
from ng_common import pinned, require

OLD = b'Awaiting storage / batches'
NEW = brand_label(OLD)
PINS = {
    '2152': ('89043e8c383b3809657a5d96acf779dddf2538fd433cd1d1f3d9ec00c1b28a20',
             'f32083166292ced3', '6b5d12f4fd07e125bd39fdd2cc70f0b9ba684081a958681dc33044316ad62cbd'),
    '1252': ('3b00001429f69b0d3b5a9fb9941014187af517f234b794d4acc9ea7ecab88fba',
             'd152ad409e728e89', '7530b55f61b73f0840143925eff7e56b9fb505938369d64497f7bef05724b33e'),
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def patch(files, expected_id):
    require(NEW == b'Pending batches' and '@ReleasedLibraryData@.xml' not in files, 'Unsigned inputs only')
    page, = [k for k in files if k.endswith(('/NG_GatewayPanel.hmisymbol/Definition',
                                             '/Gateway.hmi/Definition.hmipagedef')) and 'RecycleBin' not in k]
    raw = files[page]
    label, = [n for n in ET.fromstring(raw).iter('HmiObject') if n.get('Text') == OLD.decode()]
    require(label.get('ID') == expected_id and raw.count(OLD) == 1, 'Unexpected overview label')
    updated = dict(files)
    updated[page] = raw.replace(b'Text="'+OLD+b'"', b'Text="'+NEW+b'"')
    require(updated[page] != raw, 'Missing literal caption')
    loc = page+'.locres'
    resources = ET.fromstring(files[loc])
    if [n.tag for n in resources] != ['Languages']:
        entry, = [n for n in resources if n.get('Name') == expected_id+'.Text']
        require([n.get('LocalValue') for n in entry] == [OLD.decode()] and files[loc].count(OLD) == 1,
                'Unexpected translation table')
        updated[loc] = files[loc].replace(b'LocalValue="'+OLD+b'"', b'LocalValue="'+NEW+b'"')
        require(updated[loc] != files[loc], 'Missing localized caption')
    return updated


def parents(model):
    pin, suffix, standalone = PINS[model]
    base = ROOT/'projects/candidates'/('AXCF'+model+'-2.2.19')
    inspected = base/'library-inspection.json'
    require(digest(inspected) == pin, 'Prior inspection changed')
    files = json.loads(inspected.read_bytes())['files']
    for name in ('NG_Core.pcwlx','IIoT_Library.pcwlx','ReviewedPanel.pcwex'):
        path = base/name
        require(digest(path) == files[path.as_posix()], 'Changed parent '+name)
    source = ROOT/'projects/releases'/('AXCF'+model)/('native-0.8.17-dev.'+suffix)/'project.pcwex'
    return {'ReviewedPanel.pcwex':(base/'ReviewedPanel.pcwex',files[(base/'ReviewedPanel.pcwex').as_posix()],'NG4_44'),
            'StandaloneInput.pcwex':(source,standalone,'NG4_43' if model=='1252' else 'NG4_44')}


def stage(model: str) -> dict:
    """Prepare a new HMI supplier and a separate standalone release input. Never edit a signed library."""
    inputs = parents(model)
    base = inputs['ReviewedPanel.pcwex'][0].parent
    dest = base.with_name('AXCF'+model+'-2.2.20')
    edits = {name:patch(pinned(path,pin),key) for name,(path,pin,key) in inputs.items()}
    dest.mkdir()
    for name,files in edits.items():
        write_archive(dest/name,files)
    for name in ('NG_Core.pcwlx','IIoT_Library.pcwlx'):
        with (dest/name).open('xb') as out:
            out.write((base/name).read_bytes())
        require(digest(dest/name)==digest(base/name), 'Dependency copy mismatch')
    return {str(p):digest(p) for p in dest.iterdir()}


async def main():
    from customer_compile_mcp import mcp, call
    mcp.tool(name='project_stage_queue_caption')(stage)
    for model in PINS:
        print(await call('project_stage_queue_caption',model=model))


if __name__=='__main__':
    asyncio.run(main())
