"""Offline PLCnext MCP extension for the single universal NG supplier."""
import sys, os, asyncio, json, contextlib, io
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from build_ng_core import build, ROOT, CUSTOMER_CORE

def project_prepare_ng_supplier(output_path: str, vendor_path: str, registered_logs: bool=False, minute_handle: bool=False, profile: str="AXCF2152", stream_revision: bool=False) -> dict:
    """Generate a new supplier and disabled compilation carrier. No device access."""
    dest=Path(output_path).resolve()
    if profile not in ('AXCF1252', 'AXCF2152'):
        raise ValueError('Unknown controller')
    template=ROOT/'projects/libraries/NG_Core'/profile/'NG_Core_Supplier.pcwex'
    if stream_revision:
        template = CUSTOMER_CORE
        if not Path(vendor_path).is_file() or Path(vendor_path).name != 'IIoT_Library.pcwlx':
            raise ValueError('Supply the installed IIoT_Library.pcwlx')
    with contextlib.redirect_stdout(io.StringIO()) as log:
        build(dest,profile,template,Path(vendor_path),'minute01' if minute_handle else registered_logs,
              stream_revision=stream_revision)
    result = dict(version=log.getvalue().strip(), directory=str(dest))
    if stream_revision:
        from verify_ng_stream import verify
        result['pre_issuance'] = verify(dest)
        if result['pre_issuance']['version'] != result['version']:
            raise ValueError('Inconsistent customer heartbeat')
    return result

async def prepare(repo,output,vendor,mode='legacy',profile='AXCF2152'):
    env=os.environ|{'PYTHONPATH':str(Path(repo)/'src')}
    params=StdioServerParameters(command=sys.executable,args=[str(Path(__file__).resolve()),'server'],env=env)
    async with stdio_client(params) as (r,w),ClientSession(r,w) as session:
        await session.initialize()
        if mode not in ('legacy','sim02','minute01','sim02-stream'):
            raise ValueError('Unknown supplier mode')
        res=await session.call_tool('project_prepare_ng_supplier',arguments=dict(
            profile=profile, output_path=output, vendor_path=vendor, registered_logs=mode in ('sim02','sim02-stream'),
            minute_handle=mode=='minute01', stream_revision=mode=='sim02-stream'))
        if res.isError: raise RuntimeError(res.content[0].text)
        print(res.content[0].text)

if __name__=='__main__':
    if sys.argv[1]=='server':
        from plcnext_mcp.server import mcp
        mcp.tool()(project_prepare_ng_supplier)
        mcp.run(transport='stdio')
    else:
        asyncio.run(prepare(*sys.argv[1:]))
