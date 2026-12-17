"""Reproduce a reviewed sample offline using an installed PLCnext Project MCP."""
from pathlib import Path
import argparse, json, hashlib, shutil, tempfile, sys
from zipfile import ZipFile
from xml.etree import ElementTree as E

kit=Path(__file__).resolve().parent
facts=json.loads((kit/'evidence/integration.json').read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def check():
    manifest=json.loads((kit/'checksums.json').read_bytes())
    required={'NG_Core.pcwlx','NG_HMI.pcwlx','CustomerHost.pcwex','NativeLogger.pcwex',
              'templates/PageSource.pcwex','templates/ReferenceSeed.pcwex','evidence/integration.json',
              'evidence/native-inputs.json','README.md','verify.py'}
    if not required.issubset(manifest):
        raise ValueError('Incomplete manifest')
    native=json.loads((kit/'evidence/native-inputs.json').read_bytes())
    for name in ('NG_Core.pcwlx','NG_HMI.pcwlx'):
        if not all(native[host][name]['sha256']==sha(kit/name) for host in ('CustomerHost','NativeGateway')):
            raise ValueError('Native input mismatch '+name)
    for file,digest in manifest.items():
        if not (kit/file).resolve().is_relative_to(kit):raise ValueError('Invalid manifest path')
        if sha(kit/file)!=digest:
            raise ValueError('Unexpected file: '+file)
    with ZipFile(kit/'CustomerHost.pcwex') as z:
        if any('/NG_' in n and ('.pou/' in n or '.hmisymbol/' in n) for n in z.namelist()):
            raise ValueError('Local replacement present')
        root=E.fromstring(z.read('PROJECT/PROJECT.proj'))
        for name in ('NG_Core','NG_HMI'):
            ref,=[r for r in root.iter() if r.tag.endswith('SolutionReference') and r.get('Include')==name]
            if ref.findtext('{*}HintPath')!=name+'.pcwlx':raise ValueError('Nonportable '+name)
            with ZipFile(kit/(name+'.pcwlx')) as lib:
                versions=[r.get('Value') for r in E.fromstring(lib.read('_properties/Additional.xml')).iter() if r.get('Key')=='LibraryVersion']
                if versions!=['2.2.9']:raise ValueError('Unexpected release version '+name)
                if any(x in lib.read(n) for n in lib.namelist() if n.endswith('.st') for x in (b'192.168.0.8',b'NG-HUB-2152-01')):
                    raise ValueError('Fixed installation found in library code')
                uid=E.fromstring(lib.read('_properties/Core.xml')).findtext('{*}identifier')
                sig=E.fromstring(lib.read('PROJECT/Inventories/Inventory.xml')).findtext('{*}Signature')
                if not sig or uid!=ref.findtext('{*}LibraryId') or sig!=ref.findtext('{*}Signature'):
                    raise ValueError('Reference mismatch '+name)
    with ZipFile(kit/'NG_HMI.pcwlx') as hmi:
        root=E.fromstring(hmi.read('PROJECT/PROJECT.proj'))
        ref,=[r for r in root.iter() if r.tag.endswith('SolutionReference') and r.get('Include')=='NG_Core']
        if ref.findtext('{*}HintPath')!='NG_Core.pcwlx':
            raise ValueError('HMI dependency must be adjacent')
        with ZipFile(kit/'NG_Core.pcwlx') as core:
            if ref.findtext('{*}LibraryId')!=E.fromstring(core.read('_properties/Core.xml')).findtext('{*}identifier'):
                raise ValueError('Transitive Core ID mismatch')
            if ref.findtext('{*}Signature')!=E.fromstring(core.read('PROJECT/Inventories/Inventory.xml')).findtext('{*}Signature'):
                raise ValueError('Transitive Core signature mismatch')
            st=core.read('PROJECT/Logical%20Elements/NG_Core.pou/Worksheet_1.st')
            if any(x in st for x in (b'NG-HUB-2152-01', b'192.168.0.8')) or b'native-0.8.9-dev.165feb3a5fb2b4f6' not in st:
                raise ValueError('Unexpected core identity or heartbeat')
    with ZipFile(kit/'CustomerHost.pcwex') as host, ZipFile(kit/'NativeLogger.pcwex') as original:
        logger='PROJECT/Logical%20Elements/CustomerLogWriter.pou/Code.st'
        if host.read(logger)!=original.read(logger):
            raise ValueError('Changed logger')
        source=host.read('PROJECT/Logical%20Elements/Main.pou/Code.st')
        if source.count(b'FileTurnGranted := NOT AgentCore.FileTurnBusy')!=1 or source.count(b'FileTurnGranted:=NOT Logger.Busy')!=1:
            raise ValueError('File ownership changed')
    print('2.2.9 file, dependency, heartbeat and file ownership checks passed.',facts['profile'])

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--mcp',type=Path,help='Installed PLCnext Project MCP repository root')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    check()
    if args.mcp:
        if not args.output or args.output.exists():parser.error('Use a new output directory')
        root=args.mcp.resolve(strict=True)
        sys.path[:0]=[str(root/'tools'),str(root/'src')]
        from verify_ng_dual import run
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            for name in ('NG_Core.pcwlx','NG_HMI.pcwlx'):shutil.copyfile(kit/name,d/name)
            shutil.copyfile(kit/'templates/ReferenceSeed.pcwex',d/'CustomerPilot.pcwex')
            run(kit/'NativeLogger.pcwex',d/'CustomerPilot.pcwex',kit/'templates/PageSource.pcwex',
                args.output.resolve(),configurable=True,profile=facts['profile'])
            if sha(args.output/'portable/CustomerHost.pcwex')!=facts['project_sha256']:
                raise ValueError('Review changed template output before use')
