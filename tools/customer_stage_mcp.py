"""Offline plcnext-project extension. Only fixed unsigned project inputs."""
import asyncio, re, tempfile, hashlib, os
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
from plcnext_mcp.server import mcp
from agent_brand import brand_agent_hmi
from build_solution_app import package_solution_app

ROOT=Path(__file__).resolve().parents[1]
KIT=ROOT/'projects/libraries/AXCF2152-2.2.10'
inputs={'1252':ROOT/'projects/templates/NativeGateway1252.engineering.pcwex',
        '2152':ROOT/'NativeGateway.pcwex','Core':KIT/'suppliers/NG_Core_Supplier.pcwex',
        'Panel':KIT/'suppliers/SessionSupplier.pcwex','Host':KIT/'CustomerHost.pcwex'}

def clean(name,b):
    try: s=b.decode('utf8')
    except UnicodeError: return b
    s=re.sub(r'<HintPath>[^<]*IIoT_Library.pcwlx</HintPath>',lambda _:r'<HintPath>$(LibrariesPath)\IIoT_Library.pcwlx</HintPath>',s)
    s=re.sub(r'C:\\Users\\[^<]+(?=</(?:ImageLocation|HmiSupportLocation)>)','.',s)
    s=s.replace('PLC-ENG-01-native','').replace('PLC-01','CHECK-ID')
    s=re.sub(r"((?:DeviceEnabled|PointEnabled|Enabled) : STRING\[8\] := )'true'",r"\1'false'",s)
    s=re.sub(r'[A-Z]:/[^<>" ]+/XML/Schemas/', '', s)
    s=re.sub(r"tcp://192\.168\.\d+\.\d+:\d+","",s)
    s=re.sub(r"'192\.168\.\d+\.\d+'","''",s).replace("'11502'","''").replace("Hmi.DeviceEnabled := 'true'","Hmi.DeviceEnabled := 'false'")
    s=re.sub(r'192\.168\.\d+\.(\d+)',r'192.0.2.\1',s)
    s=re.sub("'NG-HUB-\\d+-01(?:-native)?'","''",s) if 'Worksheet_1.st' not in name else s
    if name.endswith('Main.pou/Code.st'):
        gate="(Bootstrap.GatewayId<>'') AND (Bootstrap.ClientId<>'') AND (Bootstrap.BrokerUri<>'') AND "
        s=s.replace('Mqtt(Enable := Initialized','Mqtt(Enable := '+gate+'Initialized')
        s=re.sub(r'(Meter\d+\(Enable := )',lambda m:m[1]+gate,s)
    gateway=re.search(r"NG-HUB-\d+-\d+",s)
    if gateway:
        old=gateway.group()
        s=s.replace("LatchedBootstrap.GatewayId='" + old + "'","LatchedBootstrap.GatewayId<>''")
        s=s.replace("'" + old + "-sim02'","CONCAT(LatchedBootstrap.ClientId,'-log')")
        s=s.replace("'ng/" + old + "/log'","CONCAT('ng/',LatchedBootstrap.GatewayId,'/log')")
        s=re.sub("'([^'\\n]*)" + old + "([^'\\n]*)'",r"CONCAT('\1',LatchedBootstrap.GatewayId,'\2')",s)
    return s.encode()

@mcp.tool()
def project_customer_stage(key:str)->dict:
    source=inputs[key]
    (ROOT/'tmp').mkdir(exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix='relocate-',dir=ROOT/'tmp'))
    target=folder/source.name
    with ZipFile(source) as z,ZipFile(target,'x',ZIP_DEFLATED) as out:
        members={name:clean(name,z.read(name)) for name in z.namelist()}
        members.update(brand_agent_hmi(members))
        for name, data in members.items():
            out.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
    return dict(path=str(target),sha256=hashlib.sha256(target.read_bytes()).hexdigest())

@mcp.tool()
def project_prepare_branded_agent(model: str, output_path: str, component: str = 'Standalone') -> dict:
    """Prepare an unsigned branding revision for the selected Agent or NG_HMI supplier."""
    if model not in ('AXCF1252', 'AXCF2152'):
        raise ValueError('Select an independent Agent controller model')
    sources = {
        'Standalone': ROOT / 'projects' / 'releases' / model / 'native-0.8.8' / 'project.pcwex',
        'Panel': ROOT / 'projects' / 'customer' / (model + '-2.2.12') / 'SessionSupplier.pcwex',
    }
    if component not in sources:
        raise ValueError('Select Standalone or Panel')
    source = sources[component]
    target = Path(output_path).resolve()
    if target.suffix.lower() != '.pcwex':
        raise ValueError('Agent output must be a new PCWEX file')
    protected = ('apps', 'customer', 'libraries', 'releases', 'templates')
    if any(target.is_relative_to(ROOT / 'projects' / folder) for folder in protected):
        raise ValueError('Choose a development output directory outside the distribution and template trees')
    with ZipFile(source) as archive:
        members = {item.filename: archive.read(item) for item in archive.infolist()}
        changes = brand_agent_hmi(members)
        if not changes:
            raise ValueError('No Agent HMI source was found in the selected template')
        with ZipFile(target, 'x', ZIP_DEFLATED) as output:
            output.comment = archive.comment
            for item in archive.infolist():
                output.writestr(item, changes.get(item.filename, members[item.filename]))
    return dict(path=str(target), sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                changed_members=sorted(changes), model=model, component=component)


@mcp.tool()
def project_package_agent_solution_app(model: str, version: str, output_directory: str) -> dict:
    """Build an unsigned Solution App from an already bound PCWE release."""
    release_root = Path(os.environ.get('PLCNEXT_MCP_RELEASE_ROOT', ROOT / 'projects' / 'releases'))
    return package_solution_app(target=model, version=version, output_dir=Path(output_directory),
                                release_root=release_root)


@mcp.tool()
def project_customer_prepare_offline(key:str)->dict:
    """Build-only, no deployment target, release record or package."""
    if key not in ('1252','2152'):
        raise ValueError(key)
    stage=project_customer_stage(key)
    src=Path(stage['path'])
    dest=src.parent/'Customer.pcwex'
    version='native-0.8.10-dev.'+stage['sha256'][:16]
    with ZipFile(src) as z,ZipFile(dest,'x') as out:
        for n in z.namelist():
            data=z.read(n)
            if n.endswith('Main.pou/Code.st'):
                data,count=re.subn(rb'"agentVersion":"native-[^"]+"',b'"agentVersion":"'+version.encode()+b'"',data)
                if count!=1 or b"Mqtt(Enable := (Bootstrap.GatewayId<>'')" not in data:
                    raise ValueError('Unexpected Main')
            out.writestr(ZipInfo(n),data,compress_type=ZIP_DEFLATED)
    return dict(path=str(dest),version=version,sha256=hashlib.sha256(dest.read_bytes()).hexdigest())

@mcp.tool()
def project_customer_pair(component:str,folder:str,model:str="2152")->dict:
    """Stage unsigned inputs in release order, never edit released libraries."""
    from xml.etree import ElementTree as ET
    dest=Path(folder).resolve()
    if component not in ('Core','Panel','Host') or not dest.is_dir():
        raise ValueError(component)
    if model not in ('1252','2152'):
        raise ValueError(model)
    core=project_customer_stage('Core')
    if model=='1252':
        core['sha256']=hashlib.sha256(('AXCF1252:'+core['sha256']).encode()).hexdigest()
    version='native-0.8.10-dev.'+core['sha256'][:16]
    src=Path((core if component=='Core' else project_customer_stage(component))['path'])
    refs={'Core':[],'Panel':['NG_Core'],'Host':['NG_Core','NG_HMI']}[component]
    convert=component=='Host' and model=='1252'
    target=(src.parent/'bound-application.pcwex') if convert else dest/src.name
    with ZipFile(src) as z,ZipFile(target,'x') as out:
        for n in z.namelist():
            b=z.read(n)
            if model=='1252':
                b=b.replace(b'AXC F 2152 ARM target',b'AXC F 1252 ARM target')
                if n=='_properties/Core.xml':
                    import uuid
                    b=re.sub(rb'<dc:identifier>(.*?)</dc:identifier>',lambda m:b'<dc:identifier>'+str(uuid.uuid5(uuid.NAMESPACE_URL,'AXCF1252:'+m[1].decode())).encode()+b'</dc:identifier>',b)
            if n.endswith('.st'):
                b=re.sub(rb'native-0\.8\.9-dev\.[a-f0-9]{16}',version.encode(),b)
            if n.endswith('Main.pou/Variables.var'):
                b=b.replace(b'LogEnabled : BOOL := TRUE',b'LogEnabled : BOOL := FALSE')
            if n=='PROJECT/PROJECT.proj':
                if component in ('Panel','Host'):
                    with ZipFile(dest/'NG_Core.pcwlx') as lib:
                        vendor,=re.findall(rb'<SolutionReference Include="IIoT_Library">.*?</SolutionReference>',lib.read(n),re.S)
                    if component=='Panel':
                        vendor=vendor.replace(b'<ParentIndex>1',b'<ParentIndex>3')
                    b=b.replace(b'<SolutionReference Include="NG_Core">',vendor+b'<SolutionReference Include="NG_Core">')
                for name in refs:
                    with ZipFile(dest/(name+'.pcwlx')) as lib:
                        uid=ET.fromstring(lib.read('_properties/Core.xml')).findtext('{*}identifier')
                        sig=ET.fromstring(lib.read('PROJECT/Inventories/Inventory.xml')).findtext('{*}Signature')
                    ref,=[x for x in ET.fromstring(b).findall('.//{*}SolutionReference') if x.get('Include')==name]
                    for tag,value in [('LibraryId',uid),('Signature',sig)]:
                        old=ref.findtext('{*}'+tag).encode()
                        if not value or b.count(old)!=1:
                            raise ValueError(tag)
                        b=b.replace(old,value.encode())
            out.writestr(ZipInfo(n),b,compress_type=ZIP_DEFLATED)
    if convert:
        target=Path(project_customer_host1252(str(target),folder)['path'])
    return dict(path=str(target),version=version)

async def main():
    for key in inputs:
        print(key,await mcp.call_tool('project_customer_prepare_offline' if key.isdigit() else 'project_customer_stage',{'key':key}))
def project_customer_host1252(source:str,folder:str)->dict:
    """Install the bound application on the independent single-ESM controller."""
    from xml.etree import ElementTree as ET
    cfg=b'CFG_553DD05A05CA4C659C376F311AD18CB5'
    old=b'CFG_D92BF49B7E6A4519BAB45F781AA0A84C'
    target=Path(folder)/'CustomerHost.pcwex'
    manifest='PROJECT/PROJECT.proj'
    def application(path):
        path=path.replace('\\','/').replace('%20',' ')
        return ('Logical Elements/' in path and not path.endswith('GeneratedDataTypes.dt')
                or '/HMI_Server/Application' in path)
    with ZipFile(ROOT/'projects/customer/standalone/AXCF1252/Customer.pcwex') as base, ZipFile(source) as app:
        root=ET.fromstring(base.read(manifest))
        ET.register_namespace('',root.tag[1:].split('}')[0])
        other=ET.fromstring(app.read(manifest).replace(old,cfg))
        for doc,keep in [(root,False),(other,True)]:
            for group in doc.findall('{*}ItemGroup'):
                for item in list(group):
                    if (application(item.get('Include','')) or item.tag.endswith('}SolutionReference'))!=keep:
                        group.remove(item)
                if keep and len(group):
                    root.append(group)
        with ZipFile(target,'x') as out:
            for z,keep in [(base,False),(app,True)]:
                for n in z.namelist():
                    if n==manifest or application(n)!=keep:
                        continue
                    data=z.read(n).replace(old,cfg)
                    if n.endswith('/GlobalVariables.var'):
                        variables=app.read(next(k for k in app.namelist() if k.endswith('/GlobalVariables.var')))
                        declaration,=[line for line in variables.splitlines() if b'CustomerStatus :' in line]
                        data=data.replace(b'VAR_GLOBAL\r\n',b'VAR_GLOBAL\r\n'+declaration+b'\r\n',1)
                    if n.endswith('/DataList.dl'):
                        table=ET.fromstring(data)
                        template=ET.fromstring(app.read(next(k for k in app.namelist() if k.endswith('/DataList.dl'))))
                        for datum in template.iter('Datum'):
                            if b'CustomerLogStatus' in ET.tostring(datum):
                                for role in datum.findall("Role[@TypeName='Variable']"):
                                    source_id=table.find(".//Role[@TypeName='Variable']").attrib['SourceId']
                                    role.set('SourceId',source_id)
                                table.find('DataList').append(datum)
                        data=ET.tostring(table,encoding='utf-8',xml_declaration=True).replace(
                            b'8054bb62-d2c4-4842-a6b9-6a06a8b9be8a',b'deba794a-18c9-46f2-8009-c3b562d03013')
                    out.writestr(ZipInfo(n.replace(old.decode(),cfg.decode())),data,compress_type=ZIP_DEFLATED)
            out.writestr(ZipInfo(manifest),ET.tostring(root,encoding='utf-8',xml_declaration=True),compress_type=ZIP_DEFLATED)
    return dict(path=str(target))


if __name__ == '__main__':
    import sys

    if sys.argv[1:] == ['server']:
        mcp.run(transport='stdio')
    else:
        asyncio.run(main())
