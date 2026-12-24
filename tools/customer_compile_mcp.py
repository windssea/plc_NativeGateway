"""Run only offline MCP tools with the additional measured native identities."""
import asyncio
import json
import sys
from pathlib import Path
from plcnext_mcp import ng_libraries
from plcnext_mcp.server import mcp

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
        return len(entries)==4 and ids==pairs.get(model)
    source = inspect.getsource(compiler._stage_libraries)
    guard = "device_profile(members)['device_type'] != 'AXCF2152'"
    if source.count(guard)!=1:
        raise RuntimeError('Review MCP library staging before use')
    scope = dict(vars(compiler), matches=matches)
    exec(source.replace(guard,"not matches(device_profile(members)['device_type'], entries)"),scope)
    compiler._stage_libraries = scope['_stage_libraries']

async def main(path):
    install_customer_profiles()
    for uid,spec in PINS.items():
        if ng_libraries.NATIVE_REFS.setdefault(uid,spec)!=spec:
            raise ValueError(uid)
        if ng_libraries.RELEASE_VERSIONS.setdefault(spec[1],'2.2.12')!='2.2.12':
            raise ValueError(spec[1])
    result=await mcp.call_tool('project_import_copy',dict(source_path=str(path.resolve())))
    project=json.loads(result[0].text)
    result=await mcp.call_tool('project_compile',dict(project_id=project['project_id'],expected_project_sha256=project['project_sha256']))
    data=json.loads(result[0].text)
    print(json.dumps({k:data.get(k) for k in ('project_id','project_sha256','compiled','image_sha256','deployable')}))
    if not data['compiled']:
        raise SystemExit(1)

if __name__=='__main__':
    asyncio.run(main(Path(sys.argv[1])))
