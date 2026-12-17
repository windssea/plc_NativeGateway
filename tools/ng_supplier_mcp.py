"""Offline PLCnext MCP extension for the single universal NG supplier."""
import sys, os, asyncio, json, contextlib, io
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from build_ng_core import build, ROOT

def project_prepare_ng_supplier(output_path: str, vendor_path: str) -> dict:
    """Generate a new supplier and disabled compilation carrier. No device access."""
    dest=Path(output_path).resolve()
    template=ROOT/'projects/libraries/AXCF2152-2.2.9/suppliers/NGCoreSource.pcwex'
    with contextlib.redirect_stdout(io.StringIO()) as log:
        build(dest,'AXCF2152',template,Path(vendor_path))
    return dict(version=log.getvalue().strip(),directory=str(dest))

async def prepare(repo,output,vendor):
    env=os.environ|{'PYTHONPATH':str(Path(repo)/'src')}
    params=StdioServerParameters(command=sys.executable,args=[str(Path(__file__).resolve()),'server'],env=env)
    async with stdio_client(params) as (r,w),ClientSession(r,w) as session:
        await session.initialize()
        res=await session.call_tool('project_prepare_ng_supplier',arguments=dict(output_path=output,vendor_path=vendor))
        if res.isError: raise RuntimeError(res.content[0].text)
        print(res.content[0].text)

if __name__=='__main__':
    if sys.argv[1]=='server':
        from plcnext_mcp.server import mcp
        mcp.tool()(project_prepare_ng_supplier)
        mcp.run(transport='stdio')
    else:
        asyncio.run(prepare(*sys.argv[1:]))
