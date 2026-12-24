"""Translate ConTeXt's XML export (the -raw.xml file) to HTML for Pandoc's reader.

Only the syntax changes: each ConTeXt element becomes its HTML counterpart, and the
`detail` of a highlight or construct becomes its class. The panflute filters give the
classes their meaning. The HTML goes to stdout.
"""
from collections.abc import Callable, Iterable, Iterator
from functools import reduce
from itertools import groupby
from xml.etree import ElementTree as ET

import click

Node = str | ET.Element

# Elements that end a paragraph; all others are inline
BLOCKS = {'break', 'section', 'float', 'subfloat', 'itemgroup', 'construct', 'description',
          'table', 'combination', 'narrower', 'division'}
# The highlight that is markup, not text: the id of its glossary term
TERMNAME = 'termname'
ALIGN = {'flushleft': 'left', 'flushright': 'right', 'middle': 'center'}
# The <ol> type of ConTeXt's numbered item symbols; the other symbols are bullets
ORDERED = {'n': '1', 'a': 'a', 'A': 'A', 'r': 'i', 'R': 'I'}


def local(tag: str) -> str:
    return tag.rpartition('}')[2]


def safe_id(name: str) -> str:
    """The id for a ConTeXt reference: EPUB XHTML ids can't contain colons."""
    return name.replace(':', '-')


def element(tag: str, children: Iterable[Node] = (), **attributes: str | None) -> ET.Element:
    """A new element with these children; empty attributes are left out."""
    new = ET.Element(tag, {key.rstrip('_'): value for key, value in attributes.items() if value})
    for child in children:
        if isinstance(child, ET.Element):
            new.append(child)
        elif len(new):
            new[-1].tail = (new[-1].tail or '') + child
        else:
            new.text = (new.text or '') + child
    return new


def content(el: ET.Element) -> Iterator[Node]:
    """The text and child elements of el, in document order."""
    yield from filter(None, [el.text])
    for child in el:
        yield child
        yield from filter(None, [child.tail])


def is_block(item: Node) -> bool:
    return isinstance(item, ET.Element) and local(item.tag) in BLOCKS


# ---- Inline content

def inline(el: ET.Element) -> list[Node]:
    return inlines(content(el))


def inlines(items: Iterable[Node]) -> list[Node]:
    return [new for item in items for new in inline_node(item)]


def inline_node(item: Node) -> list[Node]:
    if isinstance(item, str):
        return [item]
    # Unknown elements, such as the parts of captions and delimiters, are unwrapped
    return INLINE.get(local(item.tag), inline)(item)


def math(el: ET.Element) -> ET.Element:
    """A copy without the namespace, which the HTML parser adds to <math> itself."""
    children = (item if isinstance(item, str) else math(item) for item in content(el))
    return element(local(el.tag), children,
                   **{k: v for k, v in el.attrib.items() if not k.startswith('data-lmtx')})


INLINE = {
    'highlight': lambda el: [] if el.get('detail') == TERMNAME else
        [element('span', inline(el), class_=el.get('detail'))],
    'delimited': lambda el: [element('span', inline(el), class_=f'delimited {el.get("detail")}')],
    'sectionnumber': lambda el: [element('span', inline(el), class_='sectionnumber')],
    'link': lambda el: [element('a', inline(el),
                                href=el.get('url') or f'#{safe_id(el.get("location", ""))}')],
    'image': lambda el: [element('img', src=el.get('name'), alt=el.get('descriptiontext'))],
    'math': lambda el: [math(el)],
}


# ---- Block content

def blocks(el: ET.Element) -> list[ET.Element]:
    """el's content as blocks: each run of inline content becomes a paragraph."""
    converted = (new
                 for block, items in groupby(content(el), is_block)
                 for new in (block_nodes(items) if block else paragraph(items)))
    return reduce(merge_lists, converted, [])


def block_nodes(items: Iterable[ET.Element]) -> list[ET.Element]:
    return [new for item in items for new in BLOCK[local(item.tag)](item)]


def paragraph(items: Iterable[Node]) -> list[ET.Element]:
    nodes = inlines(items)
    has_text = any(isinstance(n, ET.Element) or n.strip() for n in nodes)
    return [element('p', nodes)] if has_text else []


def merge_lists(done: list[ET.Element], new: ET.Element) -> list[ET.Element]:
    """Consecutive descriptions make one definition list."""
    if done and new.tag == 'dl' == done[-1].tag:
        return [*done[:-1], element('dl', [*done[-1], *new])]
    return [*done, new]


def flow(el: ET.Element) -> list[Node]:
    """Blocks if el has any, otherwise inline content: a list item stays tight."""
    return blocks(el) if any(map(is_block, el)) else inline(el)


def section(el: ET.Element) -> list[ET.Element]:
    # Flat headings, so that Pandoc splits chapters; ConTeXt counts parts as level 1
    level = max(1, min(int(el.get('level')) - 1, 6))
    ident = safe_id(el.get('explicit') or f'section-{el.get("implicit")}')
    heading = element(f'h{level}', inline(el.find('sectioncaption')), id=ident)
    return [heading, *blocks(el.find('sectioncontent'))]


def figure(el: ET.Element) -> list[ET.Element]:
    caption = el.find('floatcaption')
    captions = [] if caption is None else [element('figcaption', inline(caption))]
    return [element('figure', [*flow(el.find('floatcontent')), *captions])]


def item_list(el: ET.Element) -> list[ET.Element]:
    items = (element('li', flow(item.find('itemcontent'))) for item in el.findall('item'))
    kind = ORDERED.get(el.get('symbol'))
    return [element('ul', items) if kind is None else element('ol', items, type=kind)]


def description(el: ET.Element) -> list[ET.Element]:
    term = el.find('descriptiontag')
    name = term.find(f"highlight[@detail='{TERMNAME}']")
    # In a span, because Pandoc's definition list terms have no attributes
    target = [] if name is None else [element('span', id=safe_id(name.text))]
    return [element('dl', [
        element('dt', [*target, *inline(term)]),
        element('dd', flow(el.find('descriptioncontent'))),
    ])]


def table(el: ET.Element) -> list[ET.Element]:
    rows = (element('tr', (element('td', flow(cell), align=ALIGN.get(cell.get('align')))
                           for cell in row.findall('tablecell')))
            for row in el.findall('tablerow'))
    return [element('table', rows)]


def div(class_of: Callable[[ET.Element], str]) -> Callable[[ET.Element], list[ET.Element]]:
    return lambda el: [element('div', blocks(el), class_=class_of(el))]


BLOCK = {
    'break': lambda el: [],
    'division': blocks,
    'section': section,
    'float': figure,
    'subfloat': figure,
    'itemgroup': item_list,
    'description': description,
    'table': table,
    'construct': div(lambda el: el.get('detail')),
    'combination': div(lambda el: 'combination'),
    'narrower': div(lambda el: 'narrower'),
}


# ---- Document

def document(root: ET.Element) -> ET.Element:
    """No <title> or lang: they would take precedence over the product's epub.yaml."""
    head = element('head', [
        element('meta', charset='utf-8'),
        element('meta', name='context-language', content=root.get('language')),
    ])
    return element('html', [head, element('body', blocks(root))])


@click.command(help=__doc__)
@click.argument('export', type=click.Path(exists=True, dir_okay=False))
def main(export: str) -> None:
    root = ET.parse(export).getroot()
    if graphics := sum(1 for _ in root.iter('mpgraphic')):
        click.echo(f'warning: {graphics} MetaPost graphics are empty in the export', err=True)
    click.echo('<!DOCTYPE html>\n' + ET.tostring(document(root), encoding='unicode', method='html'))


if __name__ == '__main__':
    main()
