"""Replay standalone worksheet and HMI changes without building a device archive."""
from hashlib import sha256
import re
from unittest.mock import patch

import ng_review_fixes
import ng_stage2
from build_ng_core import BASELINE, LOGIC, ROOT
from ng_2216 import CORE, fix_caption, folder
from ng_common import ENGINEERING, common_updates, pinned, sources
from ng_queue_caption import patch as queue_caption
from prepare_ng_r02 import update_batch


def replay(model):
    base = ENGINEERING['P3'] if model == '1252' else (
        ROOT/'projects/releases/AXCF2152/native-0.8.8/project.pcwex', BASELINE['AXCF2152'])
    files = pinned(*base)
    src = sources()

    def set_code(edits):
        for name, code in edits.items():
            files[LOGIC+name+'.pou/Code.st'] = (code+'\n').encode()

    set_code(common_updates(files, src))
    if model == '2152':
        declaration, body = src['NG_Modbus']
        files[LOGIC+'NG_Modbus.pou/Variables.var'] = declaration.encode()
        files[LOGIC+'NG_Modbus.pou/Code.st'] = body.encode()

    # Supply the original Main blocks and the reviewed stream and delivery code from tracked inputs.
    with patch.object(ng_stage2, 'parent', return_value=(*base, files)):
        set_code(ng_stage2.standalone_changes(model, files))
    route = model+'-2.2.18'
    core = pinned(folder(route)/'NG_Core.pcwlx', CORE[route][1])
    with patch.object(ng_review_fixes, 'baseline', return_value=(core, {})):
        edits, declarations = ng_review_fixes.changes(model, files)
    set_code(edits)
    for name, declaration in declarations.items():
        files[LOGIC+name+'.pou/Variables.var'] = (declaration+'\n').encode()
    fix_caption(files)
    update_batch(files, src, False)
    return queue_caption(files, 'NG4_43' if model == '1252' else 'NG4_44')


def fingerprint(files):
    # Compare member bytes before MCP assigns the new development version.
    digest = sha256()
    for name, data in sorted(files.items()):
        if name == LOGIC+'Main.pou/Code.st':
            data, count = re.subn(rb'"agentVersion":"native-[^"]+"', b'"agentVersion":""', data)
            if count != 1:
                raise ValueError("Expected one heartbeat version")
        digest.update(name.encode()+b'\0'+sha256(data).digest())
    return digest.hexdigest()


if __name__ == '__main__':
    for model, expected in (
        ('1252', '5b1fd6f9899b69aaf59ab10fb23b8970f453fce225a3379aec7e0f2e1e699d5d'),
        ('2152', '80c9664ff0566cb820cca4905954b0ea3817e47dbd48ed9854cc751c377d3c5a'),
    ):
        files = replay(model)
        actual = fingerprint(files)
        if actual != expected:
            raise ValueError(f'AXCF{model} project member mismatch: {actual}')
        print(f'AXCF{model}: {len(files)} members match 0.8.18, excluding heartbeat version')
