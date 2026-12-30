"""Offline MCP input preparation. Do not modify prior releases or issue libraries here."""
import asyncio
from hashlib import sha256
from pathlib import Path
import sys

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_ng_core as g
from ng_2216 import reviewed, verify_pair, folder
from ng_common import (ROOT, LOGIC, PINS, SUPPLIERS, baseline, common_updates, pinned, require,
                       sources, stream_2152, worksheets, variables)
from ng_stage2 import diagnostics, section

PARENTS = {
    '1252': ('native-0.8.16-dev.9e9503f766e43fe0', '1b8dabb01d3e5292d3151e431accdd7609486739584dec1639da89039da322d7'),
    '2152': ('native-0.8.16-dev.13c6b79c8f8b4430', '2a3111367a8bd1ebdb6082b00fa8f337f34ccbd77807477dab90b3dcba858ffc'),
}
BATCH = 'NG_EndBatch'
SECTIONS = {
    BATCH: ('IF (Slot=0)', 'IF Outcome=1 THEN'),
    'NG_Delivery': ('        offset:=(slot-1)*64;', '        IF NOT valid THEN'),
    'NG_BufferMaintenance': ('        IF pressure AND (q>=4)', '\n'),
}


def parent(model):
    version, digest = PARENTS[model]
    return ROOT/'projects/releases'/('AXCF'+model)/version/'project.pcwex', digest


def update_batch(files, source, core):
    # Retain route-specific delivery counters, history handling and boot latch.
    for name, bounds in SECTIONS.items():
        key = LOGIC+name+'.pou/Code.st'
        old = g.read_text(files[key])
        body = section(source[name][1], *bounds)
        if core:
            body = body.replace('Buffer.AccountingComplete:=FALSE;',
                                'Buffer.AccountingComplete:=FALSE; Buffer.BootAccountingComplete:=FALSE;')
        files[key] = g.replace_once(old, section(old,*bounds), body).encode()
    key = LOGIC+BATCH+'.pou/Variables.var'
    old = g.read_text(files[key])
    private = '\nVAR\n'
    require(old.count(private)==1, 'Unexpected private declarations')
    files[key] = (old.split(private)[0]+private+source[BATCH][0].split(private)[1].rstrip()+old[len(old.rstrip()):]).encode()


def inputs(model):
    previous = model+'-2.2.18'
    verify_pair(previous, True)
    original = pinned(*reviewed(previous,'NG_Core_Supplier.pcwex'))
    source = sources()
    standalone = pinned(*parent(model))
    update_batch(standalone, source, False)

    # Preserve the 2.2.18 native skeleton and stream fixes. Recompute the normal
    # customer heartbeat over the revised, per-model IEC inputs before issuing.
    profile = 'AXCF'+model
    route = {'1252':'P4','2152':'P6'}[model]
    files = pinned(ROOT/'projects/releases'/profile/'native-0.8.8/project.pcwex',g.BASELINE[profile])
    for name, body in common_updates(files,source).items():
        files[LOGIC+name+'.pou/Code.st'] = (body+'\n').encode()
    declarations, body = stream_2152(files)['NG_Modbus']
    files[LOGIC+'NG_Modbus.pou/Variables.var'] = declarations.encode()
    files[LOGIC+'NG_Modbus.pou/Code.st'] = body.encode()
    if model=='1252':
        files[LOGIC+'NG_Add4.pou/Code.st'] = (worksheets(baseline(route)[0])['NG_Add4']+'\n').encode()
    files[LOGIC+'Main.pou/Code.st'] = (diagnostics(worksheets(files)['Main'],source,model)+'\n').encode()
    parts, tag = g.library_sources(files,True,profile)
    update_batch(parts,source,True)
    _, parts, version = g.customer_stream_sources(files,parts,tag,SUPPLIERS[route][0])
    core = g.supplier(parts,PINS[route][0].with_name('NG_Core_Supplier.pcwex'),ROOT/'reference/IIoT_Library.pcwlx')
    for previous_files, updated, suffix in [(original,core,'Worksheet_1.st'),
                                            (pinned(*parent(model)),standalone,'Code.st')]:
        changed = {LOGIC+n+'.pou/'+suffix for n in SECTIONS} | {LOGIC+BATCH+'.pou/Variables.var'}
        if updated is core:
            changed.add(LOGIC+'NG_Core.pou/'+suffix)
        diff = {k for k in updated if previous_files.get(k)!=updated[k]}
        require(previous_files.keys()==updated.keys() and diff==changed, f'Unexpected changes: {diff ^ changed}')
        require(variables(previous_files,BATCH).split('\nVAR\n')[0]==variables(updated,BATCH).split('\nVAR\n')[0],
                'Public interface changed')
    return version, {'StandaloneInput.pcwex':standalone,'ReviewedCore.pcwex':core}


def stage(model: str) -> dict:
    """Create the two review originals in a new, model-specific directory only."""
    version, files = inputs(model)
    dest = folder(model+'-2.2.19')
    dest.mkdir()
    for name, entries in files.items():
        g.write_archive(dest/name,entries)
    return dict(heartbeat=version, files={str(dest/n):sha256((dest/n).read_bytes()).hexdigest() for n in files})


async def main(model):
    from customer_compile_mcp import call, mcp
    mcp.tool(name='project_stage_r02')(stage)
    print(await call('project_stage_r02',model=model))


if __name__=='__main__':
    asyncio.run(main(sys.argv[1]))
