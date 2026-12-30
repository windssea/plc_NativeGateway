"""Build and check the standalone dev candidate through offline MCP calls only."""
import asyncio
import os
from pathlib import Path

from build_ng_core import BASELINE, ROOT, LOGIC
from customer_compile_mcp import call
from ng_common import pinned, require, stream_2152, worksheets


async def main():
    releases = ROOT/'projects/releases'
    require(Path(os.environ['PLCNEXT_MCP_RELEASE_ROOT']).resolve() == releases, 'Unexpected release directory')
    parent = releases/'AXCF2152/native-0.8.8/project.pcwex'
    digest = BASELINE['AXCF2152']
    files = pinned(parent, digest)
    edits = stream_2152(files)
    project = await call('project_import_copy', source_path=str(parent))
    require(project['project_sha256'] == digest, 'Parent changed')
    uid = project['project_id']
    updates = []
    for name, (variables, code) in edits.items():
        current = await call('project_read_pou', project_id=uid, pou_name=name)
        item = dict(pou_name=name, code=code, expected_code_sha256=current['code_sha256'],
                    expected_variables_sha256=current['variables_sha256'])
        if name == 'NG_Modbus':
            item['variables'] = variables
        updates.append(item)
    changed = await call('project_update_pous', project_id=uid, expected_project_sha256=digest, updates=updates)
    frozen = await call('project_release_prepare_dev', project_id=uid, expected_project_sha256=changed['project_sha256'],
                        base_version='0.8.13', change_note='AXCF2152 C1 standalone, A4 and reviewed stream parser. Offline only.')
    release, managed = frozen['release'], frozen['managed_project']
    folder = Path(release['release_directory'])
    print(folder, flush=True)
    args = dict(project_id=managed['project_id'], expected_project_sha256=managed['project_sha256'])
    actual = pinned(folder/'project.pcwex', args['expected_project_sha256'])
    allowed = {LOGIC+n+'.pou/Code.st' for n in (*edits, 'Main')} | {LOGIC+'NG_Modbus.pou/Variables.var'}
    require(files.keys() == actual.keys() and {n for n in files if files[n]!=actual[n]} == allowed, 'Unexpected change')
    before, after = worksheets(files), worksheets(actual)
    require(before['Main'].replace('native-0.8.8',folder.name) == after['Main'] and
            all(after[n] == edits[n][1].strip() for n in edits), 'Frozen source drift')
    if (folder/'package.json').exists():
        print('Already bound, verifying existing immutable PCWE')
        await call('deployment_inspect_pcwe',source_path=str(folder/'PCWE'))
        return
    build = await call('project_compile', **args)
    print(args, build['job_id'], build.get('image_sha256'), flush=True)
    require(build['compiled'], 'Cold compilation failed')
    plan = await call('project_deployment_plan', build_job_id=build['job_id'], **args)
    print('Offline plan', plan.get('status'), flush=True)
    package = await call('project_generate_pcwe', build_job_id=build['job_id'], **args)
    print('Offline package', package.get('status'), package['package_job_id'], flush=True)
    bound = await call('project_release_bind_package', package_job_id=package['package_job_id'], **args)
    checked = await call('deployment_inspect_pcwe', source_path=str(folder/'PCWE'))
    require(checked['inventory_sha256'] == bound['package']['inventory_sha256'], 'Inventory mismatch')
    review = await call('project_download_plan', package_job_id=package['package_job_id'], **args)
    print(checked['inventory_sha256'], review.get('status'), 'offline only')


if __name__ == '__main__':
    asyncio.run(main())
