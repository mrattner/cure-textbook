"""A filter that changes nothing: checks that panflute runs in the pipeline."""
import panflute as pf


def main(doc: pf.Doc | None = None) -> pf.Doc:
    return pf.run_filters([], doc=doc)


if __name__ == '__main__':
    main()
