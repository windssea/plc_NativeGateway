"""Shared normalization of unsigned customer inputs for the offline MCP tools."""
import re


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
