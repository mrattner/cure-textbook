"""Filter: give the classes of ConTeXt's highlights their meaning in Pandoc's model."""
from html import escape

import panflute as pf

# The language of the Japanese highlights of env_Epub.tex (\definehighlight[jpn][language=ja])
LANGUAGES = {'jpn': 'ja', 'spokenja': 'ja'}
# Shown around an annotation by readers that can't place it above its base
RUBY_PARENTHESES = ('【', '】')


def ruby(span: pf.Span) -> pf.RawInline:
    """HTML ruby from \\ruby's base and annotation: one pair per character if the
    annotation has a | between the annotations of the characters, else one pair."""
    base, text = (pf.stringify(part) for part in span.content if isinstance(part, pf.Span))
    parts = text.split('|')
    if len(parts) > 1 and len(parts) != len(base):
        raise ValueError(f'\\ruby{{{base}}}{{{text}}} needs one annotation per character')
    pairs = zip(base, parts) if len(parts) > 1 else [(base, text)]
    open_, close = RUBY_PARENTHESES
    return pf.RawInline('<ruby>' + ''.join(
        f'{escape(b)}<rp>{open_}</rp><rt>{escape(t)}</rt><rp>{close}</rp>' for b, t in pairs
    ) + '</ruby>', format='html')


REPLACEMENTS = {
    'Strong': lambda span: pf.Strong(*span.content),
    'Ital': lambda span: pf.Emph(*span.content),
    'linebreak': lambda span: pf.LineBreak(),
    'inlinenote': lambda span: pf.Note(pf.Para(*span.content)),
    'rubygroup': ruby,
}


def with_language(span: pf.Span, language: str) -> pf.Span:
    return pf.Span(*span.content, identifier=span.identifier, classes=span.classes,
                   attributes={**span.attributes, 'lang': language})


def action(elem: pf.Element, doc: pf.Doc) -> pf.Element | None:
    if not isinstance(elem, pf.Span):
        return None
    if replace := next((REPLACEMENTS[c] for c in elem.classes if c in REPLACEMENTS), None):
        return replace(elem)
    if language := next((LANGUAGES[c] for c in elem.classes if c in LANGUAGES), None):
        return with_language(elem, language)
    return None


def main(doc: pf.Doc | None = None) -> pf.Doc:
    return pf.run_filter(action, doc=doc)


if __name__ == '__main__':
    main()
