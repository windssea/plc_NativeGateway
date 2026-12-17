"""Audit the AXCF2152 supplier source against the frozen Gateway UI, without editing a project."""
import hashlib
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "projects/releases/AXCF2152/native-0.8.8/project.pcwex"
DEST = ROOT / "projects/libraries/NG_HMI/AXCF2152"
EXPECTED = "1f8bf97af809fa4b03fa65a08796512df475eba2f17e16e962d120ac5ab516fb"


def inventory():
    if hashlib.sha256(BASE.read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("Unreviewed AXCF2152 source")
    with ZipFile(BASE) as z:
        def read(suffix):
            name, = [n for n in z.namelist() if n.endswith("/" + suffix)]
            return z.read(name).decode("utf-8-sig").replace("\r\n", "\n")
        page = read("Gateway.hmi/Definition.hmipagedef")
        main = read("Main.pou/Code.st")
        source = {f"{pou}.pou/{file}":read(pou + ".pou/" + file)
                  for pou in ("NG_HmiEdit", "NG_UiJoin", "NG_UiText", "NG_Utf8Label")
                  for file in ("Code.st", "Variables.var")}
        types = read("NG_Types.dt")
        source["HmiTypes.dt"] = "TYPE\n" + re.search(r"    NG_UiLabel : [^\n]+", types)[0] + "\n" + re.search(
            r"    NG_Hmi : STRUCT\n.*?    END_STRUCT;", types, re.S)[0] + "\nEND_TYPE\n"
    nav = main[main.index("HMI.Load :="):main.index("Editor(Managed:=")]
    commands = dict(re.findall(r"(\d+): HMI.Navigation := '(\w+)';", nav))
    objects = ET.fromstring(page).findall(".//HmiObject")
    actions = []
    for obj in objects:
        for action in obj.findall("Action"):
            target = action.findtext("DestinationVariableInstance/Name")
            value = action.get("SourceConstant")
            actions.append([obj.get("ID"), target, value, commands[value] if target=="GW_Nav" else target])
    ids = {a[2] for a in actions if a[1]=="GW_Nav"}
    if ids != set(commands) or ids != set(map(str,range(1,71))) or len(actions)!=188:
        raise ValueError("Unmapped Gateway commands")
    fields = sorted(set(re.findall(r"HMI\.(\w+)", page)))
    for field in fields:
        if not re.search(r"\b"+field+r"\s*:", source["HmiTypes.dt"]):
            raise ValueError(field)
    source["GatewayCommands.st"] = nav
    source["GatewayBindings.json"] = json.dumps(dict(
        baseline=EXPECTED, objects=len(objects), fields=fields, commands=commands,
        columns=["object", "destination", "value", "command"], actions=actions),
        indent=2, ensure_ascii=False)+"\n"
    return source


if __name__ == "__main__":
    import sys
    for name, value in inventory().items():
        path = DEST / name
        if sys.argv[1:] == ["--extract"]:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(value)
        elif path.read_text(encoding="utf-8") != value:
            raise SystemExit(f"Gateway source drift: {name}")
    print("Gateway 0.8.8 mapping verified")
