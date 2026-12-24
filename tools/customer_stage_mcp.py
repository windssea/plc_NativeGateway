"""Offline plcnext-project extension. Only fixed unsigned project inputs."""
import asyncio, re, tempfile, hashlib
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
from plcnext_mcp.server import mcp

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
        for n in z.namelist():
            out.writestr(ZipInfo(n),clean(n,z.read(n)),compress_type=ZIP_DEFLATED)
    return dict(path=str(target),sha256=hashlib.sha256(target.read_bytes()).hexdigest())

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
def project_customer_pair(component:str,folder:str)->dict:
    """Stage unsigned inputs in release order, never edit released libraries."""
    from xml.etree import ElementTree as ET
    dest=Path(folder).resolve()
    if component not in ('Core','Panel','Host') or not dest.is_dir():
        raise ValueError(component)
    core=project_customer_stage('Core')
    version='native-0.8.10-dev.'+core['sha256'][:16]
    src=Path((core if component=='Core' else project_customer_stage(component))['path'])
    refs={'Core':[],'Panel':['NG_Core'],'Host':['NG_Core','NG_HMI']}[component]
    target=dest/src.name
    with ZipFile(src) as z,ZipFile(target,'x') as out:
        for n in z.namelist():
            b=z.read(n)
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
    return dict(path=str(target),version=version)

async def main():
    for key in inputs:
        print(key,await mcp.call_tool('project_customer_prepare_offline' if key.isdigit() else 'project_customer_stage',{'key':key}))
if __name__=='__main__': asyncio.run(main())
