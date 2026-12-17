"""Offline PLCnext Project MCP extension for a sealed Engineer-native HMI supplier."""
from hashlib import sha256
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED
from plcnext_mcp.server import mcp

SUPPLIER = "42ab7d7bef118a3b822f2e09dbc880bfb37c80610db3682d57f81fd614128c2b"
GATEWAY = "1f8bf97af809fa4b03fa65a08796512df475eba2f17e16e962d120ac5ab516fb"
SYMBOL = "PROJECT/Logical%20Elements/NG_GatewayPanel.hmisymbol/"
CORE = "ec5a3b454c20dc432948bc2ebca2f3dab1f9dece9ea5f8d5d16aef4d76ac71d2"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


@mcp.tool()
def project_stage_gateway_symbol(native_supplier: str, gateway_source: str):
    """Fill only a fresh symbol in a reviewed supplier. Never write the customer project."""
    source, gateway = Path(native_supplier).resolve(strict=True), Path(gateway_source).resolve(strict=True)
    if (digest(source), digest(gateway), digest(source.with_name("NG_Core.pcwlx"))) != (SUPPLIER, GATEWAY, CORE):
        raise ValueError("Unreviewed supplier, Gateway or core")
    dest = source.with_name("PanelSupplier.pcwex")
    with ZipFile(gateway) as archive:
        name, = [n for n in archive.namelist() if n.endswith("/Gateway.hmi/Definition.hmipagedef")]
        panel = ET.fromstring(archive.read(name))
    objects, = panel.findall("./Layers/Layer/Objects")
    if len(objects.findall("HmiObject")) != 507 or len(objects.findall(".//Action")) != 188:
        raise ValueError("Unexpected controls")
    with ZipFile(source) as z:
        files = {n:z.read(n) for n in z.namelist()}
    if any(obj.get("ImageId","").encode() not in files["PROJECT/PROJECT.proj"]
           for obj in objects if obj.get("ImageId")):
        raise ValueError("Unresolved image")
    xml = ET.fromstring(files[SYMBOL+"Definition"])
    if len(xml) or xml.get("Name")!="NG_GatewayPanel":
        raise ValueError("Expected a new native symbol")
    xml.append(objects)
    ET.register_namespace("xsi","http://www.w3.org/2001/XMLSchema-instance")
    params = ET.fromstring(files[SYMBOL+"Parameters"])
    inputs = set()
    for node in objects.iter():
        if node.tag not in ("VariableInstance","DestinationVariableInstance"):
            continue
        name = node.find("Name")
        head, _, tail = name.text.partition(".")
        if head not in ("HMI","GW_Nav","GW_SaveDevice","GW_SavePoint","GW_RemoveDevice","GW_RemovePoint"):
            raise ValueError(head)
        inputs.add(head)
        if tail:
            name.text = head
            ET.SubElement(node,"Suffix").text = "."+tail
    for key in sorted(inputs):
        kind = {"HMI":"AnyUDT","GW_Nav":"Number"}.get(key,"Bool")
        item = ET.SubElement(params,"Parameters",Name=key,Type=kind,Comment="",
                             Id=str(uuid5(NAMESPACE_URL,"NG_GatewayPanel/"+key)))
        if key=="HMI":
            ET.SubElement(item,"Udt").text="NG_Hmi"
    for key, root in (("Definition",xml),("Parameters",params)):
        files[SYMBOL+key] = ET.tostring(root,encoding="utf-8",xml_declaration=True)
    with ZipFile(dest,"x",ZIP_DEFLATED) as out:
        for n,data in files.items():
            out.writestr(n,data)
    return dict(supplier=str(dest),sha256=digest(dest),parameters=sorted(inputs),objects=507,actions=188)


@mcp.tool()
def project_stage_gateway_session(native_supplier: str):
    """Prepare an isolated 2.1 supplier, preserving the six native symbol parameters."""
    from ng_hmi_21 import update
    source = Path(native_supplier).resolve(strict=True)
    if digest(source) != "6f7eec0b6de61ddba03df16d914d06fcf8f83e54c51f28285b34a981044f901f" or digest(source.with_name("NG_Core.pcwlx")) != CORE:
        raise ValueError("Unreviewed panel or core")
    with ZipFile(source) as z:
        files = {n:z.read(n) for n in z.namelist()}
    update(files)
    dest = source.with_name("SessionSupplier.pcwex")
    with ZipFile(dest,"x",ZIP_DEFLATED) as out:
        for name,data in files.items():
            out.writestr(name,data)
    return dict(project_path=str(dest),project_sha256=digest(dest))


if __name__=="__main__":
    mcp.run(transport="stdio")
