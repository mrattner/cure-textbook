import unittest

from epub_builder.pandoc_check import parse, supported


class TestPandocCheck(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse('pandoc 3.11\nFeatures: +server +lua\n'), (3, 11))
        self.assertEqual(parse('pandoc.exe 3.1.11.1\n'), (3, 1, 11, 1))
        with self.assertRaises(ValueError):
            parse('pandoc-crossref 0.3\n')

    def test_supported(self):
        for version in [(2, 11, 4), (3, 0), (3, 11), (3, 14), (3, 14, 2)]:
            self.assertTrue(supported(version), version)
        for version in [(2, 11, 3), (2, 10), (3, 15), (4, 0)]:
            self.assertFalse(supported(version), version)
