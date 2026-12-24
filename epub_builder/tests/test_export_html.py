import unittest
from xml.etree import ElementTree as ET

from epub_builder.export_html import blocks, document


def html(xml: str) -> str:
    """The body of the HTML made from a ConTeXt export with this content."""
    root = ET.fromstring(f'<document language="en">{xml}</document>')
    return ''.join(ET.tostring(el, encoding='unicode', method='html') for el in blocks(root))


class TestExportHtml(unittest.TestCase):
    def test_paragraphs_end_at_breaks_and_blocks(self):
        self.assertEqual(
            html('one <highlight detail="Ital">two</highlight><break/> <break/>three'
                 '<construct detail="gloss">four</construct>'),
            '<p>one <span class="Ital">two</span></p><p>three</p>'
            '<div class="gloss"><p>four</p></div>')

    def test_section(self):
        self.assertEqual(
            html('<section explicit="ch:one" level="2"><sectioncaption>'
                 '<sectionnumber><highlight detail="headlabel">Label</highlight>1</sectionnumber> '
                 '<sectiontitle>Title</sectiontitle></sectioncaption>'
                 '<sectioncontent>text<section implicit="7" level="3"><sectioncaption>'
                 '<sectiontitle>Sub</sectiontitle></sectioncaption><sectioncontent/></section>'
                 '</sectioncontent></section>'),
            '<h1 id="ch-one"><span class="sectionnumber"><span class="headlabel">Label</span>1</span>'
            ' Title</h1><p>text</p><h2 id="section-7">Sub</h2>')

    def test_delimited_keeps_symbols(self):
        self.assertEqual(
            html('<delimited detail="quote"><delimitedsymbol symbol="left">‘</delimitedsymbol>'
                 '<delimitedcontent>x</delimitedcontent>'
                 '<delimitedsymbol symbol="right">’</delimitedsymbol></delimited>'),
            '<p><span class="delimited quote">‘x’</span></p>')

    def test_links(self):
        self.assertEqual(
            html('<link location="sec:a">in</link> <link url="https://example.org/?a&amp;b">out</link>'),
            '<p><a href="#sec-a">in</a> <a href="https://example.org/?a&amp;b">out</a></p>')

    def test_figure(self):
        self.assertEqual(
            html('<float detail="figure"><floatcontent><image name="f.png"/></floatcontent>'
                 '<floatcaption><floatlabel>Fig </floatlabel><floatnumber>1</floatnumber> • '
                 '<floattext>text</floattext></floatcaption></float>'
                 '<float><floatcontent><image name="g.png" descriptiontext="alt"/></floatcontent></float>'),
            '<figure><img src="f.png"><figcaption>Fig 1 • text</figcaption></figure>'
            '<figure><img src="g.png" alt="alt"></figure>')

    def test_lists(self):
        self.assertEqual(
            html('<itemgroup symbol="n"><item><itemtag>1.</itemtag><itemcontent>a</itemcontent></item>'
                 '<item><itemtag>2.</itemtag><itemcontent>b<itemgroup symbol="1"><item>'
                 '<itemcontent>c</itemcontent></item></itemgroup></itemcontent></item></itemgroup>'),
            '<ol type="1"><li>a</li><li><p>b</p><ul><li>c</li></ul></li></ol>')
        self.assertEqual(
            html('<itemgroup symbol="r"><item><itemcontent>a</itemcontent></item></itemgroup>'),
            '<ol type="i"><li>a</li></ol>')

    def test_part_is_a_top_heading(self):
        self.assertEqual(
            html('<section implicit="1" level="1"><sectioncaption><sectiontitle>Part</sectiontitle>'
                 '</sectioncaption><sectioncontent/></section>'),
            '<h1 id="section-1">Part</h1>')

    def test_descriptions_make_one_list(self):
        self.assertEqual(
            html('<description><descriptiontag><highlight detail="termname">term:a</highlight>'
                 'A</descriptiontag><descriptioncontent>def</descriptioncontent></description> '
                 '<description><descriptiontag>B</descriptiontag>'
                 '<descriptioncontent>def</descriptioncontent></description>'),
            '<dl><dt><span id="term-a"></span>A</dt><dd>def</dd><dt>B</dt><dd>def</dd></dl>')

    def test_table(self):
        self.assertEqual(
            html('<table><tablerow><tablecell align="flushleft">a</tablecell>'
                 '<tablecell align="middle"><mpgraphic/></tablecell></tablerow></table>'),
            '<table><tr><td align="left">a</td><td align="center"></td></tr></table>')

    def test_math_loses_namespace(self):
        self.assertEqual(
            html('<math xmlns="http://www.w3.org/1998/Math/MathML" display="inline" '
                 'data-lmtx-blob="1"><mi>x</mi></math>'),
            '<p><math display="inline"><mi>x</mi></math></p>')

    def test_document_leaves_language_to_metadata(self):
        head = document(ET.fromstring('<document language="xx"/>')).find('head')
        self.assertEqual([meta.attrib for meta in head],
                         [{'charset': 'utf-8'}, {'name': 'context-language', 'content': 'xx'}])
        self.assertIsNone(head.find('title'))
