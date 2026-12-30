"""Offline evidence reconciliation only. Never authorizes controller operations."""
from hashlib import sha256
import json


def unique_fields(items):
    result=dict(items)
    if len(result)!=len(items):raise ValueError('Duplicate JSON field')
    return result


def scope(row):
    gateway=getattr(row.get('Bootstrap'),'GatewayId',None)
    return [gateway]+[row.get('Snapshot'+k) for k in ('BootId','ActiveVersion','StoredMessageId',
                                                       'Generation','SamplingGeneration','NextSampleSeq','Sequence')]


def quiet(a,b,seconds):
    # Only a synthetic offline gate. No snapshot can authorize a replacement.
    counters=('IngressCount','OwnedCount','KnownUnsentEventsTotal','TimeInvalidEventsTotal',
              'CaptureOverflowEventsTotal','UncertainDeliveryEventsTotal','UndecidedLostEventsTotal')
    if not isinstance(a,dict) or not isinstance(b,dict):return False
    if not isinstance(seconds,(int,float)) or not 30<=seconds<float('inf'):return False
    for row in (a,b):
        if not all(row.get('Snapshot'+k) is True for k in ('Valid','DrainValid','StoredValid','BootAccountingComplete')):return False
        if not all(row.get('Snapshot'+k) is False for k in ('SourceSweepEnabled','StoredEnabled','AckBusy','RestartLossUnknown')):return False
        counts=[row.get('PendingBatches')]+[row.get('Snapshot'+k) for k in counters]
        if any(type(v) is not int or v!=0 for v in counts):return False
        if row.get('verified') is not True or not row.get('SnapshotBootId') or not row.get('SnapshotStoredMessageId'):return False
        if row.get('SnapshotActiveVersion')!=row.get('SnapshotStoredVersion'):return False
        gateway,boot,version,message,generation,*_=scope(row)
        if not all(isinstance(v,str) and v.strip() for v in (gateway,boot,message)):return False
        if row.get('BootId')!=boot or row.get('SnapshotHubVersion')!=version:return False
        if row.get('HasHubBaseline') is not True or row.get('SnapshotLocalChanges') is not False:return False
        if getattr(row.get('SnapshotBroker'),'GatewayId',None)!=gateway:return False
        configs=[row.get('SnapshotConfig'),row.get('Active')]
        for durable in (row.get('Durable'),getattr(row.get('Store'),'Active',None)):
            if getattr(durable,'LocalChanges',None) is not False:return False
            if getattr(durable,'HasHubBaseline',None) is not True:return False
            if getattr(durable,'Generation',None)!=generation:return False
            if getattr(getattr(durable,'Bootstrap',None),'GatewayId',None)!=gateway:return False
            configs.extend([getattr(durable,'Config',None),getattr(durable,'HubConfig',None)])
        for cfg in configs:
            if getattr(cfg,'Version',None)!=version or getattr(cfg,'MessageId',None)!=message:return False
            if getattr(cfg,'enabled',None) is not False:return False
        if not all(type(row.get('Snapshot'+k)) is int and row['Snapshot'+k]>0
                   for k in ('Generation','SamplingGeneration','ActiveVersion','StoredVersion','NextSampleSeq','Sequence')):return False
    return scope(a)==scope(b)

def reconciled(a,b,seconds,sent,receipts,cohort,source,source_sha256):
    if not quiet(a,b,seconds) or not isinstance(cohort,dict) or cohort.get('cohortComplete') is not True:return False
    if not isinstance(sent,dict) or not sent or not isinstance(receipts,dict):return False
    if receipts is sent or len(sent)!=b['SnapshotSequence'] or sent!=receipts:return False
    if type(cohort.get('batches')) is not int:return False
    if cohort.get('bootId')!=a['SnapshotBootId'] or cohort.get('batches')!=len(sent):return False
    if any(type(cohort.get(k)) is not int or cohort[k]<0 for k in ('stored','eligible','filtered','captured')):return False
    if not len(sent)<=cohort['stored']==cohort['eligible']:return False
    if not cohort['eligible']+cohort['filtered']==cohort['captured']==b['SnapshotNextSampleSeq']:return False
    gateway=scope(a)[0]
    wire=cohort.get('wire')
    associations=cohort.get('associations')
    if not isinstance(wire,dict) or not isinstance(associations,dict):return False
    if wire.keys()!=sent.keys() or associations.keys()!=sent.keys():return False
    if not isinstance(source,tuple) or len(source)!=cohort['captured']:return False
    try:
        ledger=json.dumps(source,separators=(',',':'),allow_nan=False).encode()
    except (TypeError,ValueError,RecursionError):
        return False
    wire_hash,receipt_hash=sha256(),sha256()
    # Source records and their admission decisions are fixed before inspecting either table.
    expected={}
    for index,record in enumerate(source,1):
        if not isinstance(record,tuple) or len(record)!=4:return False
        seq,batch,ordinal,value=record
        if type(seq) is not int or seq!=index:return False
        if not isinstance(value,dict) or set(value)!={'deviceId','pointId','value','quality','timestamp'}:return False
        if batch is None:
            if ordinal is not None:return False
            continue
        if type(batch) is not int or not 1<=batch<=len(sent) or type(ordinal) is not int:return False
        if ordinal<0 or (batch,ordinal) in expected:return False
        expected[batch,ordinal]=(seq,value)
    if len(expected)!=cohort['eligible']:return False
    boot=a['SnapshotBootId']
    version=a['SnapshotActiveVersion']
    for batch in range(1,len(sent)+1):
        mid=f'd-{boot}-{batch}'
        key=(gateway,mid)
        raw=wire.get(key)
        seqs=associations.get(key)
        if not isinstance(raw,bytes) or not 0<len(raw)<=16380 or sha256(raw).hexdigest()!=sent.get(key):return False
        wire_hash.update(len(raw).to_bytes(4,'big')+raw)
        receipt_hash.update(receipts[key].encode('ascii'))
        if not isinstance(seqs,tuple) or not 1<=len(seqs)<=64:return False
        try:
            body=json.loads(raw.decode('utf8'),object_pairs_hook=unique_fields)
        except (ValueError,RecursionError):
            return False
        if not isinstance(body,dict) or type(body.get('timestamp')) is not int or body['timestamp']<=0:return False
        values=[]
        for ordinal,seq in enumerate(seqs):
            item=expected.pop((batch,ordinal),None)
            if not item or type(seq) is not int or seq!=item[0]:return False
            values.append(item[1])
        envelope=dict(schemaVersion=1,gatewayId=gateway,timestamp=body['timestamp'],messageId=mid,
                      bootId=boot,sequence=batch,configVersion=version,values=values)
        # Compare typed JSON fields as well as the exact wire hash (true must not equal 1).
        if json.dumps(body,sort_keys=True)!=json.dumps(envelope,sort_keys=True):return False
    # One independent pre-replay pin covers both stopped watermarks, source rows, raw bytes and receipts.
    anchors=[scope(a),sha256(ledger).hexdigest(),wire_hash.hexdigest(),receipt_hash.hexdigest()]
    return not expected and sha256(json.dumps(anchors,separators=(',',':')).encode()).hexdigest()==source_sha256
