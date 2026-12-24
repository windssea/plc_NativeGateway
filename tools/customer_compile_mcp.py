"""Run only offline MCP tools with the two additional measured native identities."""
import asyncio
import json
import sys
from pathlib import Path
from plcnext_mcp import ng_libraries
from plcnext_mcp.server import mcp

PINS = {
    '091f8121-a38d-4bc1-a083-7dece8ad4edb': ('NG_Core','7cd501d776181f5058b50c35212766f5a00060bb4d3311f45f22dd830968bc34','nX/rPONZ1LQAdd2oAv1uIwKRuCg='),
    'fa33b24d-bc8d-484f-bfe9-6251fc73743b': ('NG_HMI','c47d6028bcbe288267e878a6d8665287bc33b05f76796ff7b677b4d098dd000c','EYwmPd3sgtnfjl4eu7Anc6wcmSQ='),
}

async def main(path):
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
