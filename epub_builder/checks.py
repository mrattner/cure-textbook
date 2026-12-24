"""Filter: stop if the product's language differs from ConTeXt's, and warn about
images without alt text. Changes nothing in the document."""
import sys

import panflute as pf


def check_language(doc: pf.Doc) -> None:
    """ConTeXt's \\mainlanguage (from the export) must be the lang of epub.yaml."""
    context, product = doc.get_metadata('context-language'), doc.get_metadata('lang')
    if context != product:
        sys.exit(f"error: the language of ConTeXt's export is {context!r}, "
                 f"but the lang of epub.yaml is {product!r}")


def count_missing_alt(elem: pf.Element, doc: pf.Doc) -> None:
    if isinstance(elem, pf.Image) and not pf.stringify(elem).strip():
        doc.missing_alt += 1


def prepare(doc: pf.Doc) -> None:
    check_language(doc)
    doc.missing_alt = 0


def finalize(doc: pf.Doc) -> None:
    if doc.missing_alt:
        pf.debug(f'warning: {doc.missing_alt} images have no alt text')


def main(doc: pf.Doc | None = None) -> pf.Doc:
    return pf.run_filter(count_missing_alt, prepare=prepare, finalize=finalize, doc=doc)


if __name__ == '__main__':
    main()
