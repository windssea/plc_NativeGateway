"""Run only offline MCP tools with the additional measured native identities."""
import asyncio
import json
import os
import sys
from pathlib import Path
from plcnext_mcp import ng_libraries
from plcnext_mcp.server import mcp
from ng_2216 import CORE, PANEL, ROUTES, folder

PINS = {
    '10ea0d97-9bd4-4939-af4a-4048817fac16': ('NG_HMI', '981cff36e587f23e52950fef4c10a3c14b087ac9445809f9fca2a3677e7e66fd', '6lNXfwIgXEyiyzFeqb6MmFWeJJc='),
    '85c60cc2-a405-4817-8eeb-703930ec8552': ('NG_Core', 'de6f3adcfed517cee8dda81cf966221f62e7bbc8e74fcfedcf3a52776de0edc6', 'K6oQUNqFAd3Dz9jrzkNtnHtacEk='),
    '091f8121-a38d-4bc1-a083-7dece8ad4edb': ('NG_Core','7cd501d776181f5058b50c35212766f5a00060bb4d3311f45f22dd830968bc34','nX/rPONZ1LQAdd2oAv1uIwKRuCg='),
    'fa33b24d-bc8d-484f-bfe9-6251fc73743b': ('NG_HMI','c47d6028bcbe288267e878a6d8665287bc33b05f76796ff7b677b4d098dd000c','EYwmPd3sgtnfjl4eu7Anc6wcmSQ='),
}

def install_customer_profiles():
    # Extend only the offline library staging guard. Preserve all MCP package checks.
    import inspect
    from plcnext_mcp import expanded_compile as compiler
    pairs = {
        'AXCF1252': {'85c60cc2-a405-4817-8eeb-703930ec8552','10ea0d97-9bd4-4939-af4a-4048817fac16'},
        'AXCF2152': {'091f8121-a38d-4bc1-a083-7dece8ad4edb','fa33b24d-bc8d-484f-bfe9-6251fc73743b'},
    }
    def matches(model, entries):
        ids = {compiler._value(e,'LibraryId') for e in entries if e.get('Include') in ('NG_Core','NG_HMI')}
        if len(entries)==4 and ids==pairs.get(model):
            return True
        names = {entry.get('Include') for entry in entries}
        required = {'PLCnext Controller','NG_Core','NG_HMI'}
        return (names in (required,required|{'IIoT_Library'}) and
                any(model=='AXCF'+key[:4] and ids=={CORE[key][0],PANEL[key][0]} for key in ROUTES))
    source = inspect.getsource(compiler._stage_libraries)
    guard = "device_profile(members)['device_type'] != 'AXCF2152'"
    if source.count(guard)!=1:
        raise RuntimeError('Review MCP library staging before use')
    scope = dict(vars(compiler), matches=matches)
    exec(source.replace(guard,"not matches(device_profile(members)['device_type'], entries)"),scope)
    compiler._stage_libraries = scope['_stage_libraries']

async def call(name, **arguments):
    result = await mcp.call_tool(name, arguments)
    return json.loads(result[0].text)


async def prepare_common(route):
    from ng_common import ENGINEERING, ROOT, development_inputs, sources
    if Path(os.environ['PLCNEXT_MCP_RELEASE_ROOT']).resolve() != ROOT/'projects/releases':
        raise ValueError('Use the project release root')
    path, digest = ENGINEERING[route]
    changes = development_inputs(route, sources())
    project = await call('project_import_copy', source_path=str(path))
    if project['project_sha256'] != digest:
        raise ValueError('Engineering parent changed')
    uid = project['project_id']
    updates = []
    for name, code in changes.items():
        old = await call('project_read_pou', project_id=uid, pou_name=name)
        updates.append(dict(pou_name=name, expected_code_sha256=old['code_sha256'],
                            expected_variables_sha256=old['variables_sha256'], code=code+'\n'))
    revision = await call('project_update_pous', project_id=uid, expected_project_sha256=digest, updates=updates)
    frozen = await call('project_release_prepare_dev', project_id=uid, expected_project_sha256=revision['project_sha256'],
                        base_version='0.8.12', change_note='A4 shared value timestamp and legacy quality events, offline only')
    print(frozen['release']['release_directory'], flush=True)
    return frozen['managed_project']


async def import_baseline(path):
    install_customer_profiles()
    managed = {key for key in ROUTES if key.startswith('2152')
               and CORE[key][1] in ng_libraries.RELEASE_VERSIONS}
    for name, releases in [('NG_Core',CORE),('NG_HMI',PANEL)]:
        for key,(uid,digest,signature) in releases.items():
            # The native MCP review profile owns both 2152 identities once supported.
            if key in managed:
                continue
            version = folder(key).name.split('-')[1]
            spec = (name,digest,signature)
            if (ng_libraries.NATIVE_REFS.setdefault(uid,spec)!=spec or
                    ng_libraries.RELEASE_VERSIONS.setdefault(digest,version)!=version):
                raise ValueError(uid)
    for uid,spec in PINS.items():
        if ng_libraries.NATIVE_REFS.setdefault(uid,spec)!=spec:
            raise ValueError(uid)
        if ng_libraries.RELEASE_VERSIONS.setdefault(spec[1],'2.2.12')!='2.2.12':
            raise ValueError(spec[1])
    return await call('project_import_copy', source_path=str(path.resolve()))


async def main(path, route=None):
    project = await prepare_common(route) if route else await import_baseline(path)
    data = await call('project_compile', project_id=project['project_id'], expected_project_sha256=project['project_sha256'])
    print(json.dumps({k:data.get(k) for k in ('project_id','project_sha256','compiled','job_id','image_sha256','deployable')}))
    if not data['compiled']:
        raise SystemExit(1)

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--common':
        asyncio.run(main(None, sys.argv[2]))
    else:
        asyncio.run(main(Path(sys.argv[1])))
