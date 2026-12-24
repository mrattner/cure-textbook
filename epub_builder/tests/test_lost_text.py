import tempfile
import unittest
from xml.etree import ElementTree as ET

from click.testing import CliRunner

from epub_builder.lost_text import letters, main, missing, text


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

    def test_pdf_without_text_fails(self):
        """A failed pdftotext only shows as empty input: it mustn't pass."""
        with tempfile.NamedTemporaryFile('w', suffix='.xml') as export:
            export.write('<document>abc</document>')
            export.flush()
            run = lambda stdin: CliRunner().invoke(main, ['pdf', export.name], input=stdin)
            self.assertEqual(run('').exit_code, 1)
            self.assertEqual(run('a b').exit_code, 0)
            self.assertEqual(run('abcd').exit_code, 1)
