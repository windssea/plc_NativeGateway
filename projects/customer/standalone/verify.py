from hashlib import sha256
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, is_zipfile
import re

root = Path(__file__).resolve().parent
expected = {
    'AXCF1252': 'd8fe0a80386d8b8dd231739c7131a5e5ce0fe576a069f60067cb39a2e292e560',
    'AXCF2152': '68aceec1b2dbe79216440644ea12668eebd0a9cb2b5bd946fb77e4afda73c14c',
}
libraries = {
    'PLCnext Controller': (r'$(SystemLibrariesPath)\PLCnext Controller.pcwlx','6bdddd6e-fe52-4478-94e4-617f2ff7e643'),
    'IIoT_Library': (r'$(LibrariesPath)\IIoT_Library.pcwlx','dc0b79c5-97ee-45dd-b946-a649ab7e1f7a'),
}
deny = re.compile(rb"(?i)(?:[a-z]:[\\/][a-z]+|(?:192\.168|10\.\d+|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+|NG-HUB-|PLC-ENG-|11502|(?:tcp|ssl)://[a-z0-9]|(?:Password|UserName|GatewayId|ClientId)\s*:=\s*'[^']+')")

def scan(data, path):
    if "/NG_TimeResponseChecks.pou/" in path:
        data=data.replace(b"GatewayId:='CHECK-ID'", b"")
    if is_zipfile(BytesIO(data)):
        with ZipFile(BytesIO(data)) as z:
            for entry in z.infolist():
                scan(z.read(entry),path+'/'+entry.filename)
    elif path.endswith('/@ReleaseMixedData@.xml'):
        for output in (rb'D:\NG\1252\2.2.12\NG_Core.pcwlx',rb'D:\work\code\PLCnext-Engineer\tmp\Kit1252\NG_HMI.pcwlx'):
            data=data.replace(b'<LibraryName>'+output+b'</LibraryName>',b'')
        scan(re.sub(rb'<LibraryName>[A-Z]:[\\\\/]NG[\\\\/]2[.]2[.]12[\\\\/]NG_(Core|HMI)[.]pcwlx</LibraryName>',b'',data),path+'.metadata')
    elif deny.search(path.encode()+b'\n'+data.replace(b'\0',b'')):
        raise ValueError(path)

for model,digest in expected.items():
    data=(root/model/'Customer.pcwex').read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(model)
    scan(data,model)
    with ZipFile(BytesIO(data)) as z:
        xml=ET.fromstring(z.read('PROJECT/PROJECT.proj'))
        refs={x.get('Include'):(x.findtext('{*}HintPath'),x.findtext('{*}LibraryId')) for x in xml.findall('.//{*}SolutionReference')}
        if refs!=libraries:
            raise ValueError(refs)
        main=z.read('PROJECT/Logical%20Elements/Main.pou/Code.st')
        gate=b"(Bootstrap.GatewayId<>'') AND (Bootstrap.ClientId<>'') AND (Bootstrap.BrokerUri<>'')"
        calls=re.findall(rb'(?:Meter\d+|Mqtt)\(Enable\s*:=\s*([^,]+)',main)
        if not calls or any(x!=b'FALSE' and not x.startswith(gate) for x in calls):
            raise ValueError(model+' enable')
        print(model,len(z.namelist()),len(calls),digest)
