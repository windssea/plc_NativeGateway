"""Apply review findings to frozen standalone projects without changing storage."""
import re
from build_ng_core import ROOT, replace_once
from ng_common import baseline, pinned, require, variables, worksheets
from ng_stage2 import section
from ng_2216 import fix_editor, fix_text

PARENTS = {
    '2152': ('native-0.8.14-dev.a71398b5eb44c956','11c73be2c22bf3589148a7a4d4d917a0525de0f0e7f905b92c5677df68d818f6'),
    '1252': ('native-0.8.14-dev.5184d255f29cd578','03453b793711b83c2a596cbc3176962b7339cb8f98c7e515afd8b97a3ed4a27f'),
}


def parent(model):
    version,digest = PARENTS[model]
    path = ROOT/'projects/releases'/('AXCF'+model)/version/'project.pcwex'
    return path,digest,pinned(path,digest)


def changes(model, files):
    st = worksheets(files)
    ref = baseline('P6-ext')[0]
    reviewed = worksheets(ref)
    updates = {'NG_HmiEdit':fix_editor(st['NG_HmiEdit']), 'NG_UiText':fix_text(st['NG_UiText'])}
    declarations = {}
    if model=='1252':
        # This schema only has single-point reads. Keep the original FB input list.
        meter = reviewed['NG_Modbus']
        merge = section(meter,'(* Register merging for holding/input registers:', 'BlockWidth := BlockEndAddr')
        updates['NG_Modbus'] = replace_once(meter, merge, '(* Keep single-point requests on the legacy schema. *)\n            ')
        interface = variables(files,'NG_Modbus').split('\nVAR\n')[0]
        private = variables(ref,'NG_Modbus').split('\nVAR\n')[1]
        declarations['NG_Modbus'] = (interface+'\nVAR\n    InterFrameGapMs : UDINT := UDINT#0;\n'
                                     '    MaxTimeoutRetries : USINT := USINT#2;\n'+private)
    # Pass the existing Main counter by reference. No persistent layout change.
    for name,count in [('NG_EndBatch',0),('NG_Delivery',3),('NG_BufferMaintenance',2),('NG_DeliveryParallel',4)]:
        key = '    Packets : ARRAY[1..16] OF NG_Packet;'
        declarations[name] = replace_once(variables(files,name),key,key+'\n    Dropped : UDINT;')
        if count:
            updates[name],n = re.subn(r'((?:EndBatch|AckPath|SendPath)\([^;]+,Packets:=Packets)\);',
                                      r'\1,Dropped:=Dropped);',st[name])
            require(n==count,'Unexpected EndBatch calls')
    end = reviewed['NG_EndBatch']
    guard = section(end,'IF Outcome=2 THEN','IF (Outcome=3)')
    body = replace_once(st['NG_EndBatch'],'IF (Outcome=3)',guard+'IF (Outcome=3)')
    updates['NG_EndBatch'] = body+'\n'+end[end.index('// Charge only after'):].replace('Buffer.DroppedUnsentBatches','Dropped')
    key = 'Buffer:=CaptureBuffer,Packets:=Outbox);'
    require(st['Main'].count(key)==3,'Unexpected delivery calls')
    updates['Main'] = st['Main'].replace(key,'Buffer:=CaptureBuffer,Packets:=Outbox,Dropped:=Dropped);')
    return updates,declarations
