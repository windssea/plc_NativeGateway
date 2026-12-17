"""Negative checks without modifying or copying any release files."""
import unittest
from unittest.mock import patch

if __package__:
    from . import verify_ng_guide as guide
else:
    import verify_ng_guide as guide


class GuideTests(unittest.TestCase):
    def test_manifest_drift(self):
        with patch.object(guide, 'MANIFEST_SHA', '0' * 64):
            with self.assertRaisesRegex(ValueError, 'manifest'):
                guide.verify()

    def test_missing_added_and_changed_source(self):
        original = guide.hashes()
        key = next(k for k in original if '/NG_Core/source/' in k)
        missing = original.copy()
        del missing[key]
        for actual in (missing, {**original, key: '0' * 64}, {**original, 'unexpected.st': '0' * 64}):
            with self.subTest(count=len(actual)), patch.object(guide, 'hashes', return_value=actual):
                with self.assertRaisesRegex(ValueError, 'Review guide'):
                    guide.verify()

    def test_wrong_example(self):
        page = sorted(guide.GUIDE.glob('*.html'))[0]
        with self.assertRaisesRegex(ValueError, 'snippet mismatch'):
            guide.check_case('logger', page, '', set())

    def test_host_and_panel_drift(self):
        main, tags = guide.check_package()
        page = sorted(guide.GUIDE.glob('*.html'))[1]
        with self.assertRaisesRegex(ValueError, 'CustomerHost'):
            guide.check_case('logger', page, main + 'changed', tags)
        with self.assertRaisesRegex(ValueError, 'Gateway tag'):
            guide.check_case('logger', page, main, tags - {'HMI'})


if __name__ == '__main__':
    unittest.main()
