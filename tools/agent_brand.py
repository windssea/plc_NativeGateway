"""Brand the known, unsigned Agent HMI templates while keeping their bindings."""

import json
from pathlib import Path
import re
from struct import unpack


ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'brand'
IMAGE_ID = b'1566aeaf-053c-4b8f-8a5d-aa68352e2adb'
IMAGE_MEMBER = 'PROJECT/Logical%20Elements/codex-clipboard-2b444731-1e31-4460-972d-c7c6dbf70708.png'
MANIFEST = 'PROJECT/PROJECT.proj'
DISPLAY_NAME = b'PLCnext IoT Hub'
SUBTITLES = {
    '原生工业采集网关 · 连接设备与数据平台'.encode(): 'Agent · 原生工业采集网关'.encode(),
    'Industrial gateway · devices to your data platform'.encode(): b'Agent \xc2\xb7 Native industrial gateway',
}
OVERVIEW_CAPTIONS = {
    b'Hub config version': b'Config version',
    b'IoT Hub config version': b'Config version',
    b'Awaiting storage / batches': b'Pending batches',
}
HUB = re.compile(rb'(?<!IoT )\bHub\b')


def brand_label(text):
    if text == b'NativeGateway':
        return DISPLAY_NAME
    if text in SUBTITLES:
        return SUBTITLES[text]
    if text in OVERVIEW_CAPTIONS:
        return OVERVIEW_CAPTIONS[text]
    return HUB.sub(b'IoT Hub', text)


def brand_ui_text(code):
    """Update display results and English fallbacks while keeping exact lookup keys."""
    code = re.sub(rb'(NG_UiText:=")([^"]*)(")', lambda m: m[1] + brand_label(m[2]) + m[3], code)
    newline = b'\r\n' if b'\r\n' in code else b'\n'
    divider = newline.join((b'END_IF;', b'RETURN;', b'END_IF;'))
    english, separator, localized = code.partition(divider)
    if not separator:
        raise ValueError('Unrecognized Agent display translation worksheet')
    pairs = re.compile(rb"Value='([^'\r\n]*)' THEN NG_UiText:=")
    known = set(pairs.findall(english))
    fallbacks = [
        b"ELSIF Value='" + label + b"' THEN NG_UiText:=\"" + brand_label(label) + b'\";'
        for label in dict.fromkeys(pairs.findall(localized))
        if HUB.search(label) and label not in known
    ]
    if not fallbacks:
        return code
    return english + newline.join(fallbacks) + newline + separator + localized


def brand_header(match):
    obj = match[0]
    if b'ImageId="' + IMAGE_ID + b'"' in obj:
        return obj.replace(b'<Width>160</Width>', b'<Width>52</Width>', 1)
    text = re.search(rb'\bText="([^"]*)"', obj)
    if text and text[1] in (b'NativeGateway', *SUBTITLES):
        return obj.replace(b'<X>244</X>', b'<X>92</X>')
    return obj


def brand_agent_hmi(members):
    """Return replacements for the project's built-in HMI and image members."""
    if '@ReleasedLibraryData@.xml' in members:
        raise ValueError('Use the unsigned supplier project to prepare a new library')
    definitions = [
        name for name in members
        if name.endswith('/Gateway.hmi/Definition.hmipagedef')
        or name.endswith('/NG_GatewayPanel.hmisymbol/Definition')
    ]
    definitions = [
        name for name in definitions
        if b'Text="NativeGateway"' in members[name] and IMAGE_ID in members[name]
    ]
    if not definitions:
        return {}

    palette = json.loads((ASSETS / 'palette.json').read_bytes())['light']
    colors = {
        b'#FF202629': palette['navy'],
        b'#FF007D80': palette['navy'],
        b'#FF00676A': palette['navy'],
        b'#FF8AC640': palette['lime'],
        b'#FFD3DEDA': '#D4E0E4',
        b'#FFE3F3F0': '#E7F4F4',
    }
    colors = {old: b'#FF' + new[1:].encode() for old, new in colors.items()}
    ink = re.compile(rb'#[A-F0-9]{8}')
    branded = {}
    for name in definitions:
        page = re.sub(rb'<HmiObject\b[^>]*>.*?</HmiObject>', brand_header, members[name], flags=re.S)
        page = re.sub(rb'(\bText=")([^"]*)"', lambda m: m[1] + brand_label(m[2]) + b'"', page)
        branded[name] = ink.sub(lambda m: colors.get(m[0], m[0]), page)
        l10n = name + '.locres'
        if l10n in members:
            branded[l10n] = re.sub(
                rb'(\bLocalValue=")([^"]*)"', lambda m: m[1] + brand_label(m[2]) + b'"', members[l10n],
            )

    png = (ASSETS / 'icon-hmi.png').read_bytes()
    if not png.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR'):
        raise ValueError('Missing valid PNG adaptation of the Agent icon')
    width, height = unpack('>II', png[16:24])
    for name in (IMAGE_MEMBER + '/Source', IMAGE_MEMBER + '/Thumbnail'):
        if name not in members:
            raise ValueError('Agent project is missing ' + name)
        branded[name] = png

    def image_metadata(match):
        image = match[0]
        if IMAGE_ID not in image:
            return image
        image = image.replace(b'<DisplayName>Phoenix Contact Logo</DisplayName>',
                              b'<DisplayName>' + DISPLAY_NAME + b'</DisplayName>')
        image = re.sub(rb'<ImageWidth>\d+</ImageWidth>', f'<ImageWidth>{width}</ImageWidth>'.encode(), image)
        return re.sub(rb'<ImageHeight>\d+</ImageHeight>', f'<ImageHeight>{height}</ImageHeight>'.encode(), image)

    project = members[MANIFEST]
    branded[MANIFEST] = re.sub(rb'<Image\b[^>]*>.*?</Image>', image_metadata, project, flags=re.S)
    if branded[MANIFEST] == project:
        raise ValueError('Agent project is missing the expected HMI image metadata')
    for name, code in members.items():
        if name.endswith('/NG_UiText.pou/Code.st'):
            branded[name] = brand_ui_text(code)
    return {name: data for name, data in branded.items() if data != members[name]}
