"""Fail if letters of the book are missing after a stage of the build.

Letters are counted in any script, regardless of their order or of the markup,
so only text that is lost counts, not text that moved or was added.
"""
import sys
import zipfile
from collections import Counter
from collections.abc import Iterator
from xml.etree import ElementTree as ET

import click

from .export_html import TERMNAME


def letters(text: str) -> Counter[str]:
    return Counter(filter(str.isalpha, text))


def text(el: ET.Element, skip: frozenset[str] = frozenset()) -> Iterator[str]:
    """The text of el, without the highlights whose detail is in skip."""
    if el.get('detail') in skip:
        return
    yield el.text or ''
    for child in el:
        yield from text(child, skip)
        yield child.tail or ''


def export_letters(path: str, skip: frozenset[str] = frozenset()) -> Counter[str]:
    return letters(''.join(text(ET.parse(path).getroot(), skip)))


def epub_letters(path: str) -> Counter[str]:
    with zipfile.ZipFile(path) as epub:
        return sum((letters(''.join(ET.fromstring(epub.read(name)).itertext()))
                    for name in epub.namelist() if name.endswith('.xhtml')), Counter())


def missing(expected: Counter[str], found: Counter[str]) -> str | None:
    """A summary of the letters of expected that found doesn't have."""
    lost = expected - found
    if not lost:
        return None
    most = ' '.join(f'{letter}×{count}' for letter, count in lost.most_common(10))
    return f'{lost.total()} letters are missing, most of all: {most}'


def check(expected: Counter[str], found: Counter[str], where: str) -> None:
    if summary := missing(expected, found):
        sys.exit(f'error: {where} is incomplete: {summary}')


@click.group(help=__doc__)
def main() -> None:
    pass


@main.command()
@click.argument('export', type=click.Path(exists=True, dir_okay=False))
def pdf(export: str) -> None:
    """Compare the PDF's text on stdin (from pdftotext) with ConTeXt's EXPORT of the same run."""
    # Without pipefail in sh, a failed pdftotext only shows as empty input
    if not (expected := letters(sys.stdin.read())):
        sys.exit('error: no text from the PDF on stdin (did pdftotext fail?)')
    check(expected, export_letters(export), f'the export {export}')


@main.command()
@click.argument('export', type=click.Path(exists=True, dir_okay=False))
@click.argument('book', metavar='EPUB', type=click.Path(exists=True, dir_okay=False))
def epub(export: str, book: str) -> None:
    """Compare ConTeXt's EXPORT with the text of the EPUB made from it."""
    # A termname becomes the id of its glossary term
    check(export_letters(export, frozenset({TERMNAME})), epub_letters(book), book)


if __name__ == '__main__':
    main()
