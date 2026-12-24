import io
import unittest
from contextlib import redirect_stderr

import panflute as pf

from epub_builder import checks, inline, speech


def read(html: str) -> pf.Doc:
    return pf.convert_text(html, input_format='html', standalone=True)


def filtered(module, html: str) -> str:
    """The HTML that Pandoc writes after the filter in module."""
    doc = module.main(read(html))
    return pf.convert_text(doc, input_format='panflute', output_format='html',
                           extra_args=['--wrap=none']).strip()


class TestInline(unittest.TestCase):
    def test_replacements(self):
        self.assertEqual(
            filtered(inline, '<p><span class="Strong">a</span> <span class="Ital">b</span>'
                             '<span class="linebreak">/</span>c</p>'),
            '<p><strong>a</strong> <em>b</em><br />\nc</p>')

    def test_note(self):
        doc = inline.main(read('<p>a<span class="inlinenote">note <span class="Ital">b</span></span></p>'))
        note = doc.content[0].content[1]
        self.assertIsInstance(note, pf.Note)
        self.assertEqual(pf.stringify(note).strip(), 'note b')
        self.assertIsInstance(note.content[0].content[-1], pf.Emph)

    def test_language(self):
        self.assertEqual(filtered(inline, '<p><span class="jpn">あ</span></p>'),
                         '<p><span class="jpn" lang="ja">あ</span></p>')

    def test_ruby(self):
        group = ('<p><span class="rubygroup"><span class="rubybase">{}</span>'
                 '<span class="rubytext">{}</span></span></p>')
        self.assertEqual(filtered(inline, group.format('日本', 'に|ほん')),
                         '<p><ruby>日<rp>【</rp><rt>に</rt><rp>】</rp>'
                         '本<rp>【</rp><rt>ほん</rt><rp>】</rp></ruby></p>')
        self.assertEqual(filtered(inline, group.format('今日', 'きょう')),
                         '<p><ruby>今日<rp>【</rp><rt>きょう</rt><rp>】</rp></ruby></p>')
        with self.assertRaises(ValueError):
            filtered(inline, group.format('日本人', 'に|ほん'))


class TestSpeech(unittest.TestCase):
    def test_read_as(self):
        self.assertEqual(
            filtered(speech, '<p><span class="readas"><span class="jpn">は</span>'
                             '<span class="spokenja">わ</span></span></p>'),
            '<p><span class="readas"><span aria-hidden="true"><span class="jpn">は</span></span>'
            '<span class="spokenja sr-only">わ</span></span></p>')

    def test_omitted_word(self):
        self.assertEqual(
            filtered(speech, '<p><span class="omittedword"><span class="shown">(</span>I'
                             '<span class="shown">)</span><span class="spoken">omitted: I</span></span></p>'),
            '<p><span class="omittedword"><span aria-hidden="true"><span class="shown">(</span>I'
            '<span class="shown">)</span></span><span class="spoken sr-only">omitted:'
            ' I</span></span></p>')

    def test_hints_are_said_in_addition(self):
        self.assertEqual(
            filtered(speech, '<h1 id="a"><span class="sectionnumber"><span class="headlabel">Part</span>1</span>'
                             ' Title</h1><p><span class="jpn">字</span><span class="spoken">hint</span></p>'),
            '<h1 id="a"><span class="sectionnumber"><span class="headlabel sr-only">Part </span>1</span>'
            ' Title</h1>\n<p><span class="jpn">字</span><span class="spoken sr-only">hint</span></p>')


class TestChecks(unittest.TestCase):
    def doc(self, language: str, product: str, body: str = '') -> pf.Doc:
        doc = read(f'<html><head><meta name="context-language" content="{language}"></head>'
                   f'<body>{body}</body></html>')
        doc.metadata['lang'] = pf.MetaString(product)
        return doc

    def test_language_mismatch_stops(self):
        with self.assertRaises(SystemExit):
            checks.main(self.doc('en', 'ja'))

    def test_missing_alt_is_counted(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            checks.main(self.doc('xx', 'xx', '<p><img src="a.png"><img src="b.png" alt="b"></p>'))
        self.assertIn('1 images have no alt text', stderr.getvalue())
