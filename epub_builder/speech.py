"""Filter: screen readers say the spoken form of a text instead of its printed form.

The spoken forms of env_Epub.tex get the class sr-only, which the stylesheet hides
from view. In \\ReadAs and \\OmittedWord, the printed form is hidden from screen
readers; the hints of \\ReadAlso and of heading numbers are said in addition.
"""
from itertools import groupby

import panflute as pf

SR_ONLY = 'sr-only'
SPOKEN = {'spoken', 'spokenja'}
ADDED = {'headlabel'}  # said before the number of a heading
# Spans in which the spoken form replaces everything else
REPLACING = {'readas', 'omittedword'}


def amended(span: pf.Span, classes: list[str], content: list[pf.Inline] | None = None,
            **attributes: str) -> pf.Span:
    return pf.Span(*(span.content if content is None else content), identifier=span.identifier,
                   classes=[*span.classes, *classes], attributes={**span.attributes, **attributes})


def is_spoken(elem: pf.Inline) -> bool:
    return isinstance(elem, pf.Span) and bool(SPOKEN & set(elem.classes))


def printed_hidden(span: pf.Span) -> pf.Span:
    """Each run of printed content in one span that screen readers skip."""
    content = [new
               for spoken, items in groupby(span.content, is_spoken)
               for new in (list(items) if spoken else [pf.Span(*items, attributes={'aria-hidden': 'true'})])]
    return amended(span, [], content)


def action(elem: pf.Element, doc: pf.Doc) -> pf.Element | None:
    if not isinstance(elem, pf.Span):
        return None
    classes = set(elem.classes)
    if classes & SPOKEN:
        return amended(elem, [SR_ONLY])
    if classes & ADDED:
        # A space, so that the label isn't said as one word with the number
        return amended(elem, [SR_ONLY], [*elem.content, pf.Space()])
    if classes & REPLACING:
        return printed_hidden(elem)
    return None


def main(doc: pf.Doc | None = None) -> pf.Doc:
    return pf.run_filter(action, doc=doc)


if __name__ == '__main__':
    main()
