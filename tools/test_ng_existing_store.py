"""Test the actual universal startup guards with an isolated store state double."""
from pathlib import Path
from types import SimpleNamespace as Record
from zipfile import ZipFile
import ast
import re
import sys

def condition(expression, **values):
    for name, value in values.items():
        expression=expression.replace(name,repr(value))
    expression=expression.replace('<>','!=').replace(' OR ',' or ').replace(' AND ',' and ')
    expression=re.sub(r'(?<![!<>])=', '==',expression)
    tree=ast.parse(' '.join(expression.split()),mode='eval')
    for node in ast.walk(tree):
        if not isinstance(node,(ast.Expression,ast.BoolOp,ast.Compare,ast.Constant,ast.And,ast.Or,ast.Eq,ast.NotEq,ast.Lt)):
            raise ValueError(ast.dump(node))
    return eval(compile(tree,'<isolated store guard>','eval'),{'__builtins__':{}})

with ZipFile(Path(sys.argv[1])) as z:
    code=z.read(next(n for n in z.namelist() if '/NG_Core.pou/' in n and n.endswith('.st'))).decode('utf-8-sig')
start=code.split('IF ExistingOnly AND (',1)[1].split(' THEN',1)[0].rstrip()[:-1]
profile=code.split('OR (RequireExistingStore AND (',1)[1].split('OR (NOT RequireExistingStore',1)[0].rstrip()[:-2]
valid={'Store.Error':False,'Store.Active.Generation':180,'Store.Active.Config.Version':45,'MinimumVersion':45,
       'Store.Active.Bootstrap.GatewayId':'NG-HUB-2152-01','LatchedBootstrap.GatewayId':'NG-HUB-2152-01',
       'Store.Active.Bootstrap.BrokerUri':'tcp://isolated','LatchedBootstrap.BrokerUri':'tcp://isolated'}
assert not condition(start,**valid)
assert not condition(start,**(valid|{'Store.Active.Bootstrap.GatewayId':'alternate','LatchedBootstrap.GatewayId':'alternate'}))
for field,bad in [('Store.Error',True),('Store.Active.Generation',0),('Store.Active.Config.Version',44),
                  ('Store.Active.Bootstrap.GatewayId','different'),('Store.Active.Bootstrap.BrokerUri','other')]:
    assert condition(start,**(valid|{field:bad})),field
    print('REJECT',field)
approved={'StorageStem':'/opt/plcnext/NativeGateway','MinimumStoredVersion':45}
assert not condition(profile,**approved)
for name,value in [('StorageStem','/opt/plcnext/custom'),('MinimumStoredVersion',0)]:
    assert condition(profile,**(approved|{name:value}))
    print('REJECT',name)
assert 'IF ExistingOnly OR NOT AllowReset THEN' in code and 'AND (ExistingOnly OR NOT AllowIdentityChange) THEN' in code
print('PASS valid isolated state; no real disk or PLC access')
