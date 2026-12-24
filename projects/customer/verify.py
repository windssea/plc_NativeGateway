from pathlib import Path
from standalone.verify import scan, libraries, ET, ZipFile, sha256

base=Path(__file__).resolve().parent
expected={
    'CustomerHost.pcwex':'7d9bce999a5db68fc7e76c4dea06b745ad7086cccdc1e170d5ca720e7a1d8631',
    'NG_Core_Supplier.pcwex':'df73d2171e60d2187e9b809c2efbefb656d7aea983a428c2737cbda19fb64dd3',
    'SessionSupplier.pcwex':'5850366aedf16d419727b696be23376c0fa79f7f072ec1dcd4bddce390acdd69',
    'NG_Core.pcwlx':'7cd501d776181f5058b50c35212766f5a00060bb4d3311f45f22dd830968bc34',
    'NG_HMI.pcwlx':'c47d6028bcbe288267e878a6d8665287bc33b05f76796ff7b677b4d098dd000c',
}
expected1252={
    'CustomerHost.pcwex': 'b0bfc39ea15f74c6e162e7bf350b0bd24cd013b8a6b61f6263323398b527a3a8',
    'NG_Core.pcwlx': 'de6f3adcfed517cee8dda81cf966221f62e7bbc8e74fcfedcf3a52776de0edc6',
    'NG_Core_Supplier.pcwex': 'ff0d8d0e1f3c24ffa787374698f1edb17d1492f4739386b345b23b1491784f80',
    'NG_HMI.pcwlx': '981cff36e587f23e52950fef4c10a3c14b087ac9445809f9fca2a3677e7e66fd',
    'SessionSupplier.pcwex': 'ae667b761265b7a78bbdf080543873adc6b8422760beb1b5cb989f204c67d363',
}

for model,files in [('2152',expected),('1252',expected1252)]:
    root=base/('AXCF'+model+'-2.2.12')
    for name,digest in files.items():
        data=(root/name).read_bytes()
        if sha256(data).hexdigest()!=digest:
            raise ValueError(name)
        scan(data,name)
        with ZipFile(root/name) as z:
            project=ET.fromstring(z.read('PROJECT/PROJECT.proj'))
            refs=[r.get('Include') for r in project.findall('.//{*}SolutionReference')]
            required={'CustomerHost.pcwex':['NG_Core','NG_HMI'],'SessionSupplier.pcwex':['NG_Core'],'NG_HMI.pcwlx':['NG_Core']}
            if sorted(k for k in refs if k not in libraries)!=required.get(name,[]):
                raise ValueError((name,refs))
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
                variables=z.read('PROJECT/Logical%20Elements/Main.pou/Variables.var')
                if b'AgentEnable : BOOL {' not in variables or b'LogEnabled : BOOL := FALSE' not in variables:
                    raise ValueError('unsafe defaults')
                if model=='1252':
                    ds,=[z.read(n) for n in z.namelist() if n.endswith('.ds')]
                    esm,=[ET.fromstring(z.read(n)) for n in z.namelist() if n.endswith('/EsmConfiguration.esmc')]
                    if b'AXC F 1252' not in ds or not any(b'HMI:AccessRights' in l and b'>2</InstVal>' in l for l in ds.splitlines()):
                        raise ValueError('controller or HMI rights')
                    if [e.get('cpuAffinity') for e in esm.iter('Esm')]!=['1'] or [e.get('programType') for e in esm.iter('ProgramInstance')]!=['Main']:
                        raise ValueError('1252 task mapping')
                code=z.read('PROJECT/Logical%20Elements/Main.pou/Code.st')
                if b"LogSimEnable:=FALSE, LogRunFile:='', LogProductionFile:='', LogAlarmFile:=''" not in code:
                    raise ValueError('simulation')
            print(name,len(z.namelist()),digest)
