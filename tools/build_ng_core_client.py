"""Add the isolated 20 ms task after Engineer imports NG_Client IEC XML."""
import argparse
import copy
from pathlib import Path
import xml.etree.ElementTree as ET

from build_ng_core import LOGIC, identity, manifest, native_text, read_archive, read_text, write_archive


def build(imported, output):
    client = read_archive(imported)
    root, ns = manifest(client)
    refs = list(root.iter(ns + 'SolutionReference'))
    if [reference.get('Include') for reference in refs] != ['NG_Core']:
        raise ValueError('Expected the single external NG_Core reference saved by Engineer')
    if any(name.startswith(LOGIC + 'NG_Core.pou/') for name in client):
        raise ValueError('A same-name local core is present')
    if LOGIC + 'NG_Client.pou/Worksheet_1.st' not in client:
        raise ValueError('Import and save NG_Client in Engineer before assigning its task')
    esm = next(key for key in client if key.endswith('EsmConfiguration.esmc'))
    configuration = ET.fromstring(client[esm])
    tasks = configuration.find('Tasks')
    existing = list(tasks)
    if len(existing) != 1 or existing[0].get('taskType') != 'CyclicTask':
        raise ValueError('Expected the one-task customer sample baseline')
    task_id = identity('NG_Client/task')
    instance_id = identity('NG_Client/instance')
    new_task = copy.deepcopy(existing[0])
    for attr, value in (('id', task_id), ('name', 'NG_Cyclic20'), ('priority', '10'),
                        ('intervalTime', '20000000'), ('watchdogTime', '100000000')):
        new_task.set(attr, value)
    instances = new_task.find('ProgramInstances')
    if len(instances) != 1:
        raise ValueError('Expected exactly one instance in the customer sample baseline')
    instance = instances[0]
    instance.set('id', instance_id)
    instance.set('name', 'NG_Client1')
    instance.set('programType', 'NG_Client')
    tasks.append(new_task)
    client[esm] = b'\xef\xbb\xbf' + ET.tostring(configuration, encoding='utf-8', xml_declaration=True)

    resource = next(key for key in client if key.endswith('ResourceSettings.set'))
    settings = read_text(client[resource])
    first_program = settings.index('PROGRAM ')
    settings = settings[:first_program] + (
        f"TASK NG_Cyclic20 (INTERVAL := T#20ms, PRIORITY := 10) "
        f"{{ Watchdog(T#100ms), Id('{task_id}') }};\n\n"
    ) + settings[first_program:]
    settings = settings.replace('END_RESOURCE',
                                f"PROGRAM NG_Client1 WITH NG_Cyclic20 : NG_Client {{ Id('{instance_id}') }};\n\nEND_RESOURCE", 1)
    client[resource] = native_text(settings)
    write_archive(output, client)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('imported', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.imported, args.output)
