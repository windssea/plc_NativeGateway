"""Export the generated NG_Core worksheets as IEC 61131-10 XML for Engineer."""
import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET

IEC = 'www.iec.ch/public/TC65SC65BWG7TF10'
XSI = 'http://www.w3.org/2001/XMLSchema-instance'
KIND = '{' + XSI + '}type'
PARAMETERS = {'VAR_INPUT': 'InputVars', 'VAR_OUTPUT': 'OutputVars', 'VAR_IN_OUT': 'InoutVars'}


def node(parent, tag, **attributes):
    return ET.SubElement(parent, '{' + IEC + '}' + tag, attributes)


def spec(parent, type_name, *, alias):
    array = re.fullmatch(r'ARRAY\s*\[(-?\d+)\.\.(-?\d+)\]\s+OF\s+(.+)', type_name)
    if array:
        if alias:
            structure = parent
        else:
            structure = node(parent, 'InstantlyDefinedType')
        structure.set(KIND, 'ArrayTypeSpec')
        spec(node(structure, 'BaseType'), array[3], alias=False)
        dimension = node(structure, 'DimensionSpec', dimensionNumber='1')
        node(dimension, 'IndexRange', lower=array[1], upper=array[2])
    elif alias:
        parent.set(KIND, 'DirectlyDerivedTypeSpec')
        spec(node(parent, 'BaseType'), type_name, alias=False)
    else:
        node(parent, 'TypeName').text = type_name


def declare(parent, tag, line, order=None):
    match = re.fullmatch(r'(\w+)\s*:\s*([^;:=]+?)\s*(?::=\s*(.+))?;', line.strip())
    if not match:
        raise ValueError(f'Unsupported declaration {line!r}')
    variable = node(parent, tag, name=match[1])
    if order is not None:
        variable.set('orderWithinParamSet', str(order))
    spec(node(variable, 'Type'), match[2].strip(), alias=False)
    literal = match[3]
    if literal:
        initial = node(variable, 'InitialValue')
        if literal.startswith('[') and literal.endswith(']'):
            array = node(initial, 'ArrayValue')
            for scalar in literal[1:-1].split(','):
                node(node(array, 'Value'), 'SimpleValue', value=scalar.strip())
        else:
            node(initial, 'SimpleValue', value=literal)


def worksheet_text(path):
    return path.read_text(encoding='utf-8-sig')


def declarations(text):
    return [line.strip() for line in re.sub(r'\(\*.*?\*\)', '', text, flags=re.S).splitlines()
            if line.strip() and not line.lstrip().startswith('//')]


def datatypes(namespace, worksheet):
    lines = iter(declarations(worksheet_text(worksheet)))
    for line in lines:
        if line in {'TYPE', 'END_TYPE'}:
            continue
        name, value = (part.strip() for part in line.split(':', 1))
        item = node(node(namespace, 'DataTypeDecl', name=name), 'UserDefinedTypeSpec')
        if value == 'STRUCT':
            item.set(KIND, 'StructTypeSpec')
            for member in lines:
                if member == 'END_STRUCT;':
                    break
                declare(item, 'Member', member)
        else:
            spec(item, value.removesuffix(';'), alias=True)


def pou(namespace, directory):
    meta = ET.parse(directory / 'Metadata.meta').getroot()
    kind = meta.findtext('Kind')
    unit = node(namespace, kind, name=directory.stem)
    blocks = {}
    for line in declarations(worksheet_text(directory / 'Variables.var')):
        if line.startswith('VAR'):
            group = line
            blocks[group] = []
        elif line != 'END_VAR':
            blocks[group].append(line)
    if meta.findtext('ReturnType'):
        spec(node(unit, 'ResultType'), meta.findtext('ReturnType'), alias=False)
    if set(PARAMETERS).intersection(blocks):
        params = node(unit, 'Parameters')
        order = 0
        for name, tag in PARAMETERS.items():
            if name in blocks:
                group = node(params, tag)
                for line in blocks.pop(name):
                    declare(group, 'Variable', line, order)
                    order += 1
    if 'VAR' in blocks:
        group = node(unit, 'TempVars') if kind == 'Function' else node(unit, 'Vars', accessSpecifier='private')
        for line in blocks.pop('VAR'):
            declare(group, 'Variable', line)
    if blocks:
        raise ValueError(f'Unsupported groups in {directory.name}: {list(blocks)}')
    body = node(node(unit, 'MainBody'), 'BodyContent')
    body.set(KIND, 'ST')
    node(body, 'ST').text = worksheet_text(directory / 'Code.st')


def export(worksheets, output, name, pous_only=False):
    ET.register_namespace('', IEC)
    ET.register_namespace('xsi', XSI)
    root = ET.Element('{' + IEC + '}Project', schemaVersion='1.0')
    node(root, 'FileHeader', companyName='NativeGateway', productName=name, productVersion='1.0')
    node(root, 'ContentHeader', name=name, creationDateTime='2026-12-16T00:00:00')
    namespace = node(node(root, 'Types'), 'GlobalNamespace')
    if not pous_only:
        for worksheet in sorted(worksheets.glob('*.dt'), reverse=True):
            datatypes(namespace, worksheet)
    for directory in sorted(worksheets.glob('*.pou')):
        pou(namespace, directory)
    node(root, 'Instances')
    ET.indent(root)
    with output.open('xb') as destination:
        ET.ElementTree(root).write(destination, encoding='utf-8', xml_declaration=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('worksheets', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--name', default='NG_Core')
    parser.add_argument('--pous-only', action='store_true')
    args = parser.parse_args()
    export(args.worksheets, args.output, args.name, args.pous_only)
