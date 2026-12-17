"""Summarize the 229 acceptance windows without copying credentials or endpoint details."""
import sys,json,hashlib,statistics
from pathlib import Path
from datetime import datetime
from collections import Counter
root,dest=map(Path,sys.argv[1:])
def get(n):return json.loads((root/n).read_bytes())
def write(n,j): (dest/n).write_text(json.dumps(j,indent=2,ensure_ascii=False),encoding='utf8')
def core(j):
 return {a['symbol'].removeprefix('MainInstance.AgentCore.').removeprefix('MainInstance.Logger.'):a['value'] for a in j['items'] if a['status']=='read'}
def digest(n):return hashlib.sha256((root/n).read_bytes()).hexdigest()
exec_result=get('22-switch-result.json')
assert exec_result['status']=='original_loaded_runtime_observed' and exec_result['receipt_persisted'] and not exec_result['endpoint_lease_retained']
pre=get('preflight.json');post=get('panel-verify-strict.json')
assert pre['files_compared']==post['files_compared']==post['identical_file_count']==53
assert pre['changed_file_count']==11 and post['changed_file_count']==0
assert all(x['inventory_sha256']==exec_result['inventory_sha256'] for x in (pre,post))
assert get('inspect.json')['policy']['volatile_data_policy']=='record_unknown_loss'
pauses=[core(get(f'pause{i}-candidate-read.json')) for i in (1,2)]
for v in pauses:
 assert v['SnapshotSequence']==v['StoredBatches']==v['PublishedBatches']==599 and not v['SnapshotDrainValid']
 assert not any(v[n] for n in ('SnapshotIngressCount','SnapshotOwnedCount','PendingBatches','SnapshotAckBusy','SnapshotStoredEnabled'))
files=sorted(root.glob('run-sample-*.json'),key=lambda p:int(p.stem.split('-')[-1]))
rows=[];logs={};valid=[];changed=[];counts=Counter()
fields='LastWrittenSequence LastWriteTimestamp LastWriteQuality LastMissedSequence LastMissedReason MissedSamples LastFileError Busy WriterHalted FileBusy FileTurnBusy'.split()
metrics='SnapshotGeneration StorageGeneration SnapshotActiveVersion SnapshotStoredVersion SnapshotStoredValid SnapshotStoredEnabled SnapshotBootAccountingComplete SnapshotRestartLossUnknown SnapshotDrainValid SnapshotSequence StoredBatches PublishedBatches PendingBatches SnapshotIngressCount SnapshotOwnedCount SnapshotAckBusy SnapshotUndecidedLostEventsTotal Dropped Managed LocalRevision HasHubBaseline SnapshotHubVersion SnapshotLocalChanges SnapshotBroker.UtcOffsetMinutes SnapshotConfig.batchIntervalMs SnapshotConfig.Devices[1].name SnapshotConfig.Points[1].name SnapshotConfig.Points[1].pollIntervalMs Connected TimeValid'.split()
for f in files:
 j=get(f);v=core(j)
 assert j['read_only'] and not j['write_requests_sent'] and not j['control_requests_sent'] and len(j['items'])==101
 assert j['plc_state_before']==j['plc_state_after']==3
 assert j['source_project_sha256']=='60e281648ccc013899075984ac781e9996abbbc1f80177a17eaad28de755e8ac'
 row=dict(window=f.stem,sha256=digest(f),utc=j['finished_utc'],status=j['status'],verified=j['external_snapshot_verified'])
 row.update({k:v[k] for k in fields})
 seq=v['LastWrittenSequence'];stamp=v['LastWriteTimestamp']
 assert not v['MissedSamples'] and not v['LastFileError'] and not v['WriterHalted']
 assert v['LastWriteQuality']=='UTC_SYNCED'
 if seq in logs:assert logs[seq]==stamp
 logs[seq]=stamp
 counts[j['status']]+=1
 if row['verified']:
  assert v['SnapshotBootId'].endswith('-108') and v['AgentVersion']=='native-0.8.9-dev.165feb3a5fb2b4f6'
  assert v['SnapshotRestartLossUnknown'] and v['SnapshotBootAccountingComplete'] and v['SnapshotDrainValid']
  assert v['SnapshotGeneration']==v['StorageGeneration']
  assert v['SnapshotStoredMessageId']==v['ActiveMessageId']==v['SnapshotConfig.MessageId']
  assert v['SnapshotStoredVersion']==v['SnapshotActiveVersion']
  assert v['GatewayId']==v['SnapshotBroker.GatewayId']==v['SnapshotBroker.ClientId']=='NG-HUB-2152-01'
  assert v['SnapshotBroker.BrokerUri']=='tcp://192.168.0.2:1883'
  row.update({k:v[k] for k in metrics})
  row['message_sha256']=hashlib.sha256(v['ActiveMessageId'].encode()).hexdigest()
  row['points']=[{k:v[f'SnapshotSamples[{i}].{k}'] for k in ('Quality','Timestamp','Value')} for i in range(1,4)]
  if v['SnapshotGeneration']==199:changed.append(row['points'][0]['Timestamp'])
  valid.append(v)
 rows.append(row)
assert list(logs)==list(range(5,80))
gaps=[(datetime.fromisoformat(logs[i])-datetime.fromisoformat(logs[i-1])).total_seconds() for i in list(logs)[1:]]
delta=[b-a for a,b in zip(changed,changed[1:])]
assert 4000 in delta and set(v['SnapshotGeneration'] for v in valid)==set(range(196,206))
stages={v['SnapshotGeneration']:v for v in valid}
for k in stages[197]:
 if k.startswith(('SnapshotConfig.','SnapshotBroker.')):
  assert stages[197][k]==stages[202][k],k
for i,suf in [(53,'resume'),(54,'batch54'),(55,'batch55')]:
 rel=get('09-hub-'+suf+'-applied.json')
 v=stages[{53:197,54:204,55:205}[i]]
 assert rel['release']['status']=='APPLIED' and rel['gateway']['reportedActiveVersion']==v['SnapshotStoredVersion']==i
 assert rel['gateway']['activeMessageId']==rel['release']['messageId']==v['ActiveMessageId']
 assert v['SnapshotConfig.batchIntervalMs']==(1200 if i==54 else 1000)
assert valid[-1]['Managed'] and valid[-1]['StoredBatches']==204
assert get('verified.json')['complete'] and len(get('verified.json')['stored_receipts'])==204
write('observations.json',rows)
write('log.json',logs)
out=dict(windows=len(rows),status=counts,first=logs[5],last=logs[79],intervals=Counter(gaps),
         misses=max(v['MissedSamples'] for v in rows),file_errors=max(v['LastFileError'] for v in rows),
         file_turn_busy=sum(v['FileTurnBusy'] for v in rows),transaction_busy=sum(v['FileBusy'] for v in rows),
         logger_busy=sum(v['Busy'] for v in rows),local_point_deltas_ms=delta,
         risk='record_unknown_loss',execution=exec_result['execution_id'],release=exec_result['release_version'],
         package=post['inventory_sha256'],readback=post['identical_file_count'],
         receipt_hashes={n:digest(n) for n in ['20-switch-intent.json','21-switch-approval.json','22-switch-result.json','paused.json','inspect.json','preflight.json','panel-verify-strict.json','verified.json']})
write('summary.json',out)
print(json.dumps(out,default=str)[:800])

