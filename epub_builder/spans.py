"""What the filters share."""
import panflute as pf


def amended(span: pf.Span, classes: tuple[str, ...] = (), content: list[pf.Inline] | None = None,
            **attributes: str) -> pf.Span:
    """A copy of span with more classes and attributes, and optionally other content."""
    return pf.Span(*(span.content if content is None else content), identifier=span.identifier,
                   classes=[*span.classes, *classes], attributes={**span.attributes, **attributes})
