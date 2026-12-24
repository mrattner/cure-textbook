import unittest
from xml.etree import ElementTree as ET

from epub_builder.lost_text import letters, missing, text


class TestLostText(unittest.TestCase):
    def test_letters_of_any_script(self):
        self.assertEqual(letters('a1 b— あ、'), letters('ばa'.replace('ば', 'あ') + 'b'))

    def test_missing(self):
        self.assertIsNone(missing(letters('ab'), letters('b a c')))
        self.assertEqual(missing(letters('aab'), letters('a')),
                         '2 letters are missing, most of all: a×1 b×1')

    def test_text_skips_details(self):
        root = ET.fromstring('<p>a<highlight detail="termname">x</highlight>b'
                             '<highlight detail="jpn">c</highlight></p>')
        self.assertEqual(''.join(text(root, frozenset({'termname'}))), 'abc')
        self.assertEqual(''.join(text(root)), 'axbc')
