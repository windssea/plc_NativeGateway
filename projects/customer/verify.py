from pathlib import Path
from standalone.verify import scan, libraries, ET, ZipFile, sha256

root=Path(__file__).resolve().parent/'AXCF2152-2.2.12'
expected={
    'CustomerHost.pcwex':'7d9bce999a5db68fc7e76c4dea06b745ad7086cccdc1e170d5ca720e7a1d8631',
    'NG_Core_Supplier.pcwex':'df73d2171e60d2187e9b809c2efbefb656d7aea983a428c2737cbda19fb64dd3',
    'SessionSupplier.pcwex':'5850366aedf16d419727b696be23376c0fa79f7f072ec1dcd4bddce390acdd69',
    'NG_Core.pcwlx':'7cd501d776181f5058b50c35212766f5a00060bb4d3311f45f22dd830968bc34',
    'NG_HMI.pcwlx':'c47d6028bcbe288267e878a6d8665287bc33b05f76796ff7b677b4d098dd000c',
}
for name,digest in expected.items():
    data=(root/name).read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(name)
    scan(data,name)
    with ZipFile(root/name) as z:
        project=ET.fromstring(z.read('PROJECT/PROJECT.proj'))
        for ref in project.findall('.//{*}SolutionReference'):
            key=ref.get('Include')
            path=ref.findtext('{*}HintPath')
            uid=ref.findtext('{*}LibraryId')
            if key in libraries:
                if libraries[key]!=(path,uid):
                    raise ValueError(key)
                continue
            if key not in ('NG_Core','NG_HMI') or path!=key+'.pcwlx':
                raise ValueError(path)
            with ZipFile(root/path) as lib:
                identity=ET.fromstring(lib.read('_properties/Core.xml')).findtext('{*}identifier')
                sig=ET.fromstring(lib.read('PROJECT/Inventories/Inventory.xml')).findtext('{*}Signature')
                if not identity or not sig or uid!=identity or sig!=ref.findtext('{*}Signature'):
                    raise ValueError(key)
                if ET.fromstring(lib.read('@ReleaseMixedData@.xml')).findtext('.//LibraryVersion')!='2.2.12':
                    raise ValueError(key)
        if name=='CustomerHost.pcwex':
            code=z.read('PROJECT/Logical%20Elements/Main.pou/Code.st')
            if b"LogSimEnable:=FALSE, LogRunFile:='', LogProductionFile:='', LogAlarmFile:=''" not in code:
                raise ValueError('simulation')
        print(name,len(z.namelist()),digest)
