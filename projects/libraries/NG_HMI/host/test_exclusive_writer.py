"""Ephemeral mutually authenticated TLS over socketpair, in-memory controller receipts."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as Obj
from hashlib import sha256
import json, socket, ssl
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes, serialization
from exclusive_writer import ExclusiveWriter, RIGHTS

def issue(folder, label, parent=None):
    k=ec.generate_private_key(ec.SECP256R1())
    name=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,label)])
    now=datetime.now(timezone.utc)
    c=(x509.CertificateBuilder().subject_name(name).issuer_name(parent[1].subject if parent else name)
       .public_key(k.public_key()).serial_number(x509.random_serial_number())
       .not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(minutes=10))
       .add_extension(x509.BasicConstraints(ca=parent is None,path_length=None),critical=True)
       .add_extension(x509.SubjectAlternativeName([x509.DNSName(label)]),critical=False)
       .sign(parent[0] if parent else k,hashes.SHA256()))
    cert=folder/(label+'.crt');key=folder/(label+'.key')
    cert.write_bytes(c.public_bytes(serialization.Encoding.PEM))
    key.write_bytes(k.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    return k,c,cert,key

def connect(folder,ca,server,client):
    a,b=socket.socketpair()
    a.settimeout(5);b.settimeout(5)
    srv=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    srv.verify_mode=ssl.CERT_REQUIRED
    cli=ssl.create_default_context(cafile=str(ca[2]))
    srv.load_verify_locations(cafile=str(ca[2]))
    srv.load_cert_chain(*server[2:]);cli.load_cert_chain(*client[2:])
    with ThreadPoolExecutor(1) as pool:
        f=pool.submit(srv.wrap_socket,a,server_side=True)
        peer=cli.wrap_socket(b,server_hostname='isolated.test')
        return f.result(),peer

class Fixture:
    fail=False
    def revoke_and_confirm(self):
        self.flags={}
        if self.fail:raise TimeoutError
    def grant_and_confirm(self,flags):self.flags=flags
    def required_rights(self,cmd):
        return {'maintenance'}|{'edit':set(),'change-id':{'broker','identity'},'reset':{'reset'},'clear':{'clear'},'broker':{'broker'}}[cmd.kind]
    def submit_and_read(self,owner,cmd):
        return Obj(owner=owner,command_id=cmd.id+(1 if cmd.stale else 0),result=cmd.outcome)

def fail(call):
    try:call()
    except PermissionError:return
    raise AssertionError('Expected denial')

with TemporaryDirectory() as folder:
    p=Path(folder);ca=issue(p,'test-ca');server=issue(p,'isolated.test',ca)
    users=[issue(p,label,ca) for label in ('editor','admin','visitor')]
    sockets=[connect(p,ca,server,c) for c in users]
    editor,admin,visitor=[s[0] for s in sockets]
    acl={c[1].fingerprint(hashes.SHA256()).hex():rights for c,rights in zip(users,[{'maintenance'},RIGHTS])}
    sink=Fixture();clock=[0]
    broker=ExclusiveWriter(acl,sink,now_ns=lambda:clock[0])
    fail(lambda:broker.acquire(visitor,0))
    fail(lambda:broker.acquire(editor,0,300001))
    def contender(ch):
        try:return broker.acquire(ch,1)
        except PermissionError:return 0
    with ThreadPoolExecutor(2) as pool:won=list(pool.map(contender,[editor,admin]))
    assert sum(bool(s) for s in won)==1
    broker.revoke()
    broker.acquire(editor,10,1000)
    cmd=Obj(kind='edit',id=1,stale=False,outcome='STORAGE_ERROR')
    fail(lambda:broker.forward(admin,20,cmd))
    assert broker.forward(editor,21,cmd).result=='STORAGE_ERROR'
    cmd.kind='reset'
    fail(lambda:broker.forward(editor,22,cmd))
    broker.tick(1010)
    assert not sink.flags
    broker.acquire(admin,1011,1000)
    cmd.outcome='APPLIED'
    assert broker.forward(admin,1012,cmd).result=='APPLIED'
    cmd.stale=True
    fail(lambda:broker.forward(admin,1013,cmd))
    assert not sink.flags
    broker.acquire(admin,1014,50);clock[0]+=50000000
    broker.tick(1015)
    assert not sink.flags
    broker.acquire(admin,1016);broker.close(admin)
    assert not sink.flags
    site=ExclusiveWriter(acl,sink,site=True)
    site.acquire(admin,100)
    for op in ('reset','change-id','clear'):
        cmd.kind=op
        fail(lambda:site.forward(admin,101,cmd))
    sink.fail=True
    try:site.revoke()
    except TimeoutError:pass
    fail(lambda:site.acquire(editor,102))
    sink.fail=False;site.revoke()
    for pair in sockets:
        for s in pair:s.close()
    print(json.dumps(dict(tls='real local mutually authenticated TLS',concurrent_winners=1,
        visitor_denied=True,expiry=True,close=True,failed_revoke_blocks_grants=True,foreign_receipt_rejected=True,
        site_denials=['reset','change-id','clear'],receipts='in-memory fixture',real_plc=False),indent=2))
