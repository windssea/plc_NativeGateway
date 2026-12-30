"""Offline checks for the generated Agent panel and self-contained manuals."""

import base64
from hashlib import sha256
from pathlib import Path
import re
import tempfile
import unittest
from xml.etree import ElementTree
from zipfile import ZipFile

from tools import agent_brand
from tools import build_solution_app


ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / 'projects' / 'customer'


class AgentBrandTests(unittest.TestCase):
    def test_signed_hmi_is_rejected(self):
        with ZipFile(LIB / 'AXCF1252-2.2.12' / 'NG_HMI.pcwlx') as archive:
            with self.assertRaisesRegex(ValueError, 'unsigned supplier'):
                agent_brand.brand_agent_hmi({name: archive.read(name) for name in archive.namelist()})

    def test_both_platforms_and_suppliers(self):
        for model in ('AXCF1252', 'AXCF2152'):
            standalone = ROOT / 'projects' / 'releases' / model / 'native-0.8.8' / 'project.pcwex'
            panel = LIB / (model + '-2.2.12') / 'SessionSupplier.pcwex'
            for source in (standalone, panel):
                with self.subTest(source=source):
                    old_hash = sha256(source.read_bytes()).hexdigest()
                    with ZipFile(source) as archive:
                        original = {name: archive.read(name) for name in archive.namelist()}
                    branded = agent_brand.brand_agent_hmi(original)
                    page, = (name for name in branded if name.endswith(('/Definition', '/Definition.hmipagedef')))
                    old_page, new_page = map(ElementTree.fromstring, (original[page], branded[page]))
                    for tag in ('Action', 'Dynamic'):
                        self.assertEqual(
                            [ElementTree.tostring(el) for el in old_page.iter(tag)],
                            [ElementTree.tostring(el) for el in new_page.iter(tag)],
                        )
                    title = new_page.find('.//HmiObject[@ID="NG4_3"]')
                    self.assertEqual(title.get('Text'), 'PLCnext IoT Hub')
                    self.assertEqual(new_page.find('.//HmiObject[@ID="NG4_32"]').get('Text'),
                                     'Config version')
                    self.assertEqual(new_page.find('.//HmiObject[@ID="NG4_44"]').get('Text'),
                                     'Pending batches')
                    for object_id in range(2, 9):
                        header = new_page.find(f'.//HmiObject[@ID="NG4_{object_id}"]')
                        x, y = (int(header.findtext(f'Location/{axis}')) for axis in ('X', 'Y'))
                        width, height = (int(header.findtext(f'Size/{axis}')) for axis in ('Width', 'Height'))
                        self.assertTrue(x + width <= 370 or x >= 478 or y + height <= 13 or y >= 49,
                                        f'{header.get("ID")} obscures the host return slot')
                    self.assertEqual(branded[agent_brand.IMAGE_MEMBER + '/Source'],
                                     (agent_brand.ASSETS / 'icon-hmi.png').read_bytes())
                    self.assertEqual(sha256(source.read_bytes()).hexdigest(), old_hash)
                    self.assertNotIn('_properties/Core.xml', branded)
                    self.assertFalse(any('Login.hmi' in name or name.endswith('DataList.dl') for name in branded))

    def test_display_translations_keep_existing_input_keys(self):
        path = ROOT / 'src' / 'NG_UiText.st'
        source = path.read_bytes()
        expected = source
        for key, message in (
            ("Waiting for initial Hub configuration. Existing local acquisition is retained.",
             "Reporting paused. No Hub baseline. Verify gateway and first configuration."),
            ("Local changes active. Acquisition continues; Hub data reporting is paused.",
             "Local edits paused reporting. Hub version 0. Check gateway, version and message ID."),
            ("Local maintenance active. Hub configuration is locked until you return ownership.",
             "Local control. Names and timeouts are field settings. Manage aliases in Hub."),
        ):
            prefix = f"Value='{key}' THEN NG_UiText:="
            original = f'{prefix}"{message}";'.encode()
            self.assertEqual(source.count(original), 1)
            display = message.replace('Hub', 'IoT Hub')
            expected = expected.replace(original, f'{prefix}"{display}";'.encode())
        branded = agent_brand.brand_ui_text(source)
        self.assertEqual(branded, expected)
        self.assertEqual(agent_brand.brand_ui_text(branded), branded)
        self.assertIn(b'Value=\'HUB_MANAGED\' THEN NG_UiText:="IoT Hub managed";', source)

    def test_guides_embed_exact_master_assets_for_offline_reading(self):
        for page in (ROOT / 'docs' / 'guide-229').glob('*.html'):
            with self.subTest(page=page):
                encoded = re.findall(rb'data:image/svg\+xml;base64,([A-Za-z0-9+/=]+)', page.read_bytes())
                self.assertEqual([base64.b64decode(asset) for asset in encoded],
                                 [(agent_brand.ASSETS / name).read_bytes() for name in ('icon.svg', 'logo-full.svg')])

    def test_app_packaging_refuses_existing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            existing = Path(folder) / 'app_info.json'
            existing.write_bytes(b'original')
            with self.assertRaises(FileExistsError):
                build_solution_app.package_solution_app(target='AXCF1252', version='native-0.8.8',
                                                       output_dir=existing.parent)
            self.assertEqual(existing.read_bytes(), b'original')


if __name__ == '__main__':
    unittest.main()
