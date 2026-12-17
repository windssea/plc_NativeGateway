"""Build the guarded Gateway reference host with PLCnext MCP, offline only."""
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import mkdtemp
from zipfile import ZipFile
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from audit_ng_hmi import BASE, EXPECTED, DEST, inventory


def changes():
    if sha256(BASE.read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("Baseline mismatch")
    for name, value in inventory().items():
        if (DEST / name).read_text(encoding="utf-8") != value:
            raise ValueError(name)
    with ZipFile(BASE) as archive:
        def member(name):
            return archive.read("PROJECT/Logical%20Elements/Main.pou/" + name)
        st, var = member("Code.st"), member("Variables.var")
    code = st.decode("utf-8-sig").replace("\r\n","\n")
    variables = var.decode("utf-8-sig").replace("    Editor : NG_HmiEdit;", """    Editor : NG_HMI_Bridge;
    MaintenanceAuthorized : BOOL;
    ResetAuthorized : BOOL;
    IdentityAuthorized : BOOL;""")
    before, after = code.index("HMI.Load :="), code.index("Editor(Managed:=")
    code = code[:before] + """Editor(MaintenanceAuthorized:=MaintenanceAuthorized, ResetAuthorized:=ResetAuthorized,
    IdentityAuthorized:=IdentityAuthorized, GW_Load:=GW_Load, GW_LoadPoint:=GW_LoadPoint,
    GW_SaveDevice:=GW_SaveDevice, GW_SavePoint:=GW_SavePoint, GW_RemoveDevice:=GW_RemoveDevice,
    GW_RemovePoint:=GW_RemovePoint, GW_Apply:=GW_Apply, GW_SaveBroker:=GW_SaveBroker,
    GW_Nav:=GW_Nav, """ + code[after+len("Editor("):]
    bridge = DEST / "NG_HMI_Bridge.pou"
    return dict(add_fbs=[dict(pou_name="NG_HMI_Bridge",code=(bridge/"Code.st").read_text(),
                              variables=(bridge/"Variables.var").read_text())],
        updates=[dict(pou_name="Main",code=code,variables=variables,
                      expected_code_sha256=sha256(st).hexdigest(),expected_variables_sha256=sha256(var).hexdigest())])


async def main():
    repo, out = map(Path, sys.argv[1:])
    work = Path(mkdtemp(dir=out,prefix="guarded-hmi-"))
    print(work,flush=True)
    env = os.environ | {"PYTHONPATH":str(repo/"src"), "PLCNEXT_MCP_WORKSPACE":str(work/"workspace"),
                         "PLCNEXT_MCP_RELEASE_ROOT":str(work/"releases")}
    params = StdioServerParameters(command=sys.executable,args=["-m","plcnext_mcp.server"],env=env,cwd=str(repo))
    async with stdio_client(params) as (read,write), ClientSession(read,write) as session:
        await session.initialize()
        async def call(tool, **args):
            response = await session.call_tool(tool, arguments=args)
            if response.isError:
                raise RuntimeError(response.content[0].text)
            data=response.structuredContent or json.loads(response.content[0].text)
            (work/(tool+".json")).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8")
            return data
        def ident(p):
            return dict(project_id=p["project_id"],expected_project_sha256=p["project_sha256"])
        p = await call("project_import_copy",source_path=str(BASE))
        p = await call("project_change_fbs",**ident(p),**changes())
        f = await call("project_release_prepare_dev",**ident(p),base_version="0.8.9",
            change_note="Offline AXCF2152 Gateway configuration bridge, host authorization disabled by default.")
        print(f["release"]["version"],flush=True)
        p = f["managed_project"]
        b = await call("project_compile",**ident(p))
        if not b["compiled"]:
            raise RuntimeError("See project_compile.json")
        pcwe = await call("project_generate_pcwe",**ident(p),build_job_id=b["job_id"])
        if not pcwe["package_complete"]:
            raise RuntimeError("Incomplete PCWE")
        result = await call("project_release_bind_package",**ident(p),package_job_id=pcwe["package_job_id"])
        print(result.get("package_registered"),result.get("release_directory"))


if __name__=="__main__":
    asyncio.run(main())
