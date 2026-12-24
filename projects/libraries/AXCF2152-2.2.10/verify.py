"""Offline integrity checks for the 2152 sim02 development kit."""
from pathlib import Path
from hashlib import sha256
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import json
root = Path(__file__).resolve().parent
receipt = {'libraries': {'CustomerHost.pcwex': '993f18d66c00ef5b1e46ae8d8b39cf1fcb66659044a0b7cdca6e0383dd476e2f', 'NG_Core.pcwlx': '164f025ebac9c445d1b4d0addf42852d3738ac4bf1bef6f4e8b6cf207c6aab34', 'NG_HMI.pcwlx': 'ab2dd64ec0306977c7d7cbdab0fcdb726ed490bc5f1ceec03e34ca0dccabbd68', 'suppliers/NG_Core.pcwlx': '164f025ebac9c445d1b4d0addf42852d3738ac4bf1bef6f4e8b6cf207c6aab34', 'suppliers/NG_Core_Supplier.pcwex': 'fbb6beaf95becb820ffa561c31a4fd0ebc26dfeeeedba1de0ce0854e428a8c20', 'suppliers/SessionSupplier.pcwex': 'a88dadc0d10bc8e76c4acf0dd1685913d9eac4d02b0868dcbc3cab08755f9098'}, 'core_heartbeat': 'native-0.8.9-dev.8dbd76f51664631f'}
def check(value, msg):
    if not value:
        raise ValueError(msg)
def digest(path):
    return sha256((root/path).read_bytes()).hexdigest()
def refs(archive, names):
    with ZipFile(root/archive) as z:
        project = ET.fromstring(z.read('PROJECT/PROJECT.proj'))
        for name in names:
            ref, = [e for e in project.iter() if e.tag.endswith('SolutionReference') and e.get('Include') == name]
            check(ref.findtext('{*}HintPath') == name+'.pcwlx', archive+' path '+name)
            with ZipFile(root/(name+'.pcwlx')) as lib:
                uid = ET.fromstring(lib.read('_properties/Core.xml')).findtext('{*}identifier')
                sig = ET.fromstring(lib.read('PROJECT/Inventories/Inventory.xml')).findtext('{*}Signature')
                versions = [e.get('Value') for e in ET.fromstring(lib.read('_properties/Additional.xml')).iter() if e.get('Key')=='LibraryVersion']
                check(versions == ['2.2.10'] and uid and sig and uid == ref.findtext('{*}LibraryId') and sig == ref.findtext('{*}Signature'), archive+' identity '+name)
for file, expected in receipt['libraries'].items():
    check(digest(file)==expected, file)
check(digest('CustomerHost.pcwex')=='993f18d66c00ef5b1e46ae8d8b39cf1fcb66659044a0b7cdca6e0383dd476e2f','customer')
check(digest('suppliers/NG_Core.pcwlx')==digest('NG_Core.pcwlx'),'supplier reference')
refs('NG_HMI.pcwlx',['NG_Core'])
refs('suppliers/SessionSupplier.pcwex',['NG_Core'])
for host, enabled in [('CustomerHost.pcwex', b'FALSE')]:
    refs(host,['NG_Core','NG_HMI'])
    with ZipFile(root/host) as z:
        st=z.read('PROJECT/Logical%20Elements/Main.pou/Code.st')
        check(st.count(b'AgentCore(')==1 and b'LogSimEnable:='+enabled in st and b'ScClient' not in st,host)
        for field in (b'FileTurnGranted:=NOT Logger.Busy',b'AgentCore.FileTurnBusy',b'AgentCore.LogRules',b'AgentCore.LogProgress',receipt['core_heartbeat'].encode()):
            check(field in st,str(field))
with ZipFile(root/'NG_Core.pcwlx') as lib, ZipFile(root/'suppliers/NG_Core_Supplier.pcwex') as source:
    path='PROJECT/Logical%20Elements/NG_Core.pou/Worksheet_1.st'
    st=lib.read(path)
    check(st==source.read(path),'supplier code mismatch')
    for token in (b'ScAck=ScExpected', b'NOT ScInfo.xRetained', b'CpClose.Done', b'GlBits[GlJ]', b'LogActive:=Enable AND LogSimEnable', receipt['core_heartbeat'].encode()):
        check(token in st,str(token))
    check(b'wildcard01' not in st and b'192.168.0.8' not in st,'unexpected mode or embedded address')
print('2.2.10 host, supplier, pair and sim02 checks passed')
