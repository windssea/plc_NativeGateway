"""Prepare independent native dev revisions through offline PLCnext MCP only."""
import asyncio
import os
import sys
from pathlib import Path

from customer_compile_mcp import call, mcp
import build_ng_core as g
from ng_common import LOGIC, PINS, SUPPLIERS, baseline, common_updates, sources, stream_2152, variables
from ng_stage2 import ROOT, parent, pinned, require, standalone_changes, worksheets, diagnostics, panel_changes


@mcp.tool()
def project_stage2_supplier(model: str, stream_1252: bool=False) -> dict:
    """Stage only a new unsigned supplier, disabled carrier and detached panel worksheets."""
    route = {'1252':'P4','2152':'P6-ext'}[model]
    profile = 'AXCF'+model
    dest = ROOT/'projects/candidates'/(profile+'-B4-D4-20261229')
    if stream_1252:
        require(model=='1252','1252 stream supplier only')
        dest = dest.with_name(profile+'-2.2.17')
    files = pinned(ROOT/'projects/releases'/profile/'native-0.8.8/project.pcwex', g.BASELINE[profile])
    ref, panel = baseline(route)
    source = sources()
    for name, code in common_updates(files,source).items():
        files[LOGIC+name+'.pou/Code.st'] = (code+'\n').encode()
    if model=='2152' or stream_1252:
        declarations, body = stream_2152(files)['NG_Modbus']
        files[LOGIC+'NG_Modbus.pou/Variables.var'] = declarations.encode()
        files[LOGIC+'NG_Modbus.pou/Code.st'] = body.encode()
    if model=='1252':
        files[LOGIC+'NG_Add4.pou/Code.st'] = (worksheets(ref)['NG_Add4']+'\n').encode()
    main = LOGIC+'Main.pou/Code.st'
    files[main] = (diagnostics(worksheets(files)['Main'],source,model)+'\n').encode()
    parts, tag = g.library_sources(files,True,profile)
    skeleton = 'P4' if model=='1252' else 'P6'
    files, parts, version = g.customer_stream_sources(files,parts,tag,SUPPLIERS[skeleton][0])
    vendor = Path(os.environ['PLCNEXT_LIBRARIES_DIRECTORY'])/'IIoT_Library.pcwlx'
    template = PINS[skeleton][0].with_name('NG_Core_Supplier.pcwex')
    candidate = g.supplier(parts,template,vendor)
    expected = worksheets(ref)
    body = diagnostics(expected['NG_Core'],source,model)
    if model=='1252':
        body = g.replace_once(body,'LogActive:=Enable','LogActive:=FALSE AND Enable')
    expected['NG_Core'] = worksheets(candidate)['NG_Core'].splitlines()[0]+'\n'+body.split('\n',1)[1]
    expected.update(common_updates(ref,source))
    if stream_1252:
        stream = baseline('P6-ext')[0]
        expected['NG_Modbus'] = worksheets(stream)['NG_Modbus']
        require(variables(ref,'NG_Modbus').split('\nVAR\n')[0]==variables(stream,'NG_Modbus').split('\nVAR\n')[0],
                '1252 Modbus interface changed')
    require(worksheets(candidate)==expected and version in expected['NG_Core'], 'Supplier drift')
    require(all(variables(candidate,k)==variables(stream if stream_1252 and k=='NG_Modbus' else ref,k)
                for k in expected),'Declaration drift')
    carrier = g.carrier(files,parts,profile)
    carrier[main] = carrier[main].replace(b'native-0.8.8',version.encode())
    require(b'Gateway(Enable:=FALSE' in carrier[main] and b"Broker.GatewayId:=''" in carrier[main],
            'Carrier must stay unbound and disabled')
    panel_edits = panel_changes(panel,source,model)
    dest.mkdir()
    g.write_archive(dest/'NG_Core_Supplier.pcwex',candidate)
    if stream_1252:
        g.write_archive(dest/'ReviewedCore.pcwex',candidate)
        return dict(folder=str(dest),version=version)
    g.write_archive(dest/'compile-carrier.pcwex',carrier)
    for name, text in panel_edits.items():
        with (dest/(name+'.st')).open('x',encoding='utf8',newline='\n') as out:
            out.write(text+'\n')
    return dict(folder=str(dest),version=version)


CAPTION_PARENTS = {
    '2152': ('native-0.8.15-dev.f8aced53875c4e89','7252373095b56bac7cebb89c4925aa9a7bf35fc6bc74b666c71dc8c5bad080b6'),
    '1252': ('native-0.8.15-dev.5e937ecf3b05883b','ad3a49a1a70d7c5b9bfd80a7f6e50dd543bddac4e69cd0c94f23956f8697580c'),
}


@mcp.tool()
def project_stage_overview_caption(model: str) -> dict:
    """Revise only the title for the field configuration version on an unsigned copy."""
    from ng_2216 import fix_caption, folder, sha256
    version,digest = CAPTION_PARENTS[model]
    files = pinned(ROOT/'projects/releases'/('AXCF'+model)/version/'project.pcwex',digest)
    fix_caption(files)
    target = folder(model+'-2.2.18')/'StandaloneInput.pcwex'
    g.write_archive(target,files)
    return dict(path=str(target),sha256=sha256(target.read_bytes()).hexdigest())


async def overview(model):
    require(Path(os.environ['PLCNEXT_MCP_RELEASE_ROOT']).resolve()==ROOT/'projects/releases','Unexpected release root')
    staged = await call('project_stage_overview_caption',model=model)
    imported = await call('project_import_copy',source_path=staged['path'])
    require(imported['project_sha256']==staged['sha256'],'Caption input drift')
    result = await call('project_release_prepare_dev',project_id=imported['project_id'],
                        expected_project_sha256=staged['sha256'],base_version='0.8.16',
                        change_note='Label the field ActiveVersion separately from the saved Hub baseline')
    managed = result['managed_project']
    folder = Path(result['release']['release_directory'])
    args = dict(project_id=managed['project_id'],expected_project_sha256=managed['project_sha256'])
    print(folder,args,flush=True)
    frozen = pinned(folder/'project.pcwex',managed['project_sha256'])
    original = pinned(Path(staged['path']),staged['sha256'])
    main = LOGIC+'Main.pou/Code.st'
    original[main] = original[main].replace(CAPTION_PARENTS[model][0].encode(),folder.name.encode())
    require(original==frozen,'Unexpected standalone stamp changes')
    await compile_and_bind(folder,args,True)


async def build(model, review=False):
    require(Path(os.environ['PLCNEXT_MCP_RELEASE_ROOT']).resolve()==ROOT/'projects/releases', 'Unexpected release root')
    declarations = {}
    if review:
        import ng_review_fixes
        path, digest, original = ng_review_fixes.parent(model)
        changes, declarations = ng_review_fixes.changes(model, original)
    else:
        path, digest, original = parent(model)
        changes = standalone_changes(model, original)
    imported = await call('project_import_copy', source_path=str(path))
    require(imported['project_sha256']==digest, 'Unreviewed parent')
    uid = imported['project_id']
    updates = []
    for name, body in changes.items():
        old = await call('project_read_pou', project_id=uid, pou_name=name)
        updates.append(dict(pou_name=name, expected_code_sha256=old['code_sha256'],
                            expected_variables_sha256=old['variables_sha256'], code=body+'\n'))
        if name in declarations:
            updates[-1]['variables'] = declarations[name]+'\n'
    revision = await call('project_update_pous', project_id=uid, expected_project_sha256=digest, updates=updates)
    result = await call('project_release_prepare_dev', project_id=uid, expected_project_sha256=revision['project_sha256'],
                        base_version='0.8.15' if review else '0.8.14',
                        change_note='Panel conflict guard, unsent batch accounting and 1252 stream parser' if review
                        else 'B4 field settings and D4 device diagnostics, offline only')
    managed = result['managed_project']
    args = dict(project_id=managed['project_id'], expected_project_sha256=managed['project_sha256'])
    folder = Path(result['release']['release_directory'])
    print(folder, args, flush=True)
    candidate = pinned(folder/'project.pcwex', managed['project_sha256'])
    allowed = {LOGIC+name+'.pou/Code.st' for name in changes}
    allowed.update(LOGIC+name+'.pou/Variables.var' for name in declarations)
    require(all(variables(candidate,k)==v for k,v in declarations.items()),'Declarations differ')
    require(original.keys()==candidate.keys() and {n for n in original if candidate[n]!=original[n]}==allowed,
            'Unexpected worksheet change')
    changes['Main'] = changes['Main'].replace(path.parent.name,folder.name)
    require(worksheets(candidate)==worksheets(original)|changes, 'Frozen worksheets differ')
    await compile_and_bind(folder,args,model=='2152' or review)


async def compile_and_bind(folder,args,bind):
    if (folder/'package.json').exists():
        await call('deployment_inspect_pcwe',source_path=str(folder/'PCWE'))
        return
    compiled = await call('project_compile', **args)
    print(compiled['job_id'],compiled.get('image_sha256'),compiled['compiled'],flush=True)
    require(compiled['compiled'], 'Cold compilation failed')
    if bind:
        package = await call('project_generate_pcwe',build_job_id=compiled['job_id'],**args)
        pkg = dict(package_job_id=package['package_job_id'],**args)
        print(pkg,flush=True)
        binding = await call('project_release_bind_package',**pkg)
        check = await call('deployment_inspect_pcwe',source_path=str(folder/'PCWE'))
        require(check['inventory_sha256']==binding['package']['inventory_sha256'], 'Frozen package differs')
        plan = await call('project_download_plan',**pkg)
        print(check['inventory_sha256'],check['file_count'],plan['status'],plan['deployable'])


if __name__=='__main__':
    if sys.argv[2:]==['--overview']:
        asyncio.run(overview(sys.argv[1]))
    elif sys.argv[1:]==['supplier','1252','--review']:
        print(asyncio.run(call('project_stage2_supplier',model='1252',stream_1252=True)))
    elif sys.argv[1:] in (['supplier','1252'],['supplier','2152']):
        print(asyncio.run(call('project_stage2_supplier',model=sys.argv[2])))
    else:
        asyncio.run(build(sys.argv[1], sys.argv[2:]==['--review']))
