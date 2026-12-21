"""Summarize a ConTeXt build in a few lines.

Usage, from the project root: python3 -m build_log.summary LOGFILE PDF STATUS

STATUS is the exit status of the build. It is only reported: this script always exits
with status 0, so that it can't change the result of a build.

Counts distinct messages, because ConTeXt logs some of them twice. The patterns depend
on the wording of ConTeXt's log, so a failed build without a recognized error is
reported as such, rather than as a build with 0 errors.
"""
import re
import subprocess
import sys
from pathlib import Path

from .check import OVERFULL, matches, read_log

ENGINE_ERROR = re.compile(r"""^(
    (?:tex|lua|mp)\ error\ +>\ .*
  | metapost\ +>\ error\b.*
  | \S+\ +>\ log\ >\ error:.*     # starts with the name of the MetaPost instance
)""", re.VERBOSE)
REFERENCES = re.compile(r'^references +> (start|stop) missing references$')
MAX_ERRORS = 5


def missing_references(lines):
    """Return the missing references, or None if ConTeXt didn't list any."""
    found = None
    listing = False
    for line in lines:
        if m := REFERENCES.match(line):
            listing = m[1] == 'start'
            found = found or {}
        elif listing and line.startswith('references'):
            found[line] = True
    return None if found is None else list(found)


def page_count(pdf):
    try:
        info = subprocess.run(['pdfinfo', str(pdf)], capture_output=True, text=True).stdout
    except OSError:
        return 'unknown number of'
    m = re.search(r'^Pages: +(\d+)', info, re.MULTILINE)
    return m[1] if m else 'unknown number of'


def summarize(lines, failed):
    """Return the part of the summary that comes from the log."""
    errors = matches(ENGINE_ERROR, lines)
    references = missing_references(lines)
    if references is None:
        # A build that stops early doesn't get as far as checking them
        references = 'not reported' if failed else 0
    else:
        references = len(references)
    summary = [f'engine errors: {len(errors)}, '
               f'overfull boxes: {len(matches(OVERFULL, lines))}, '
               f'missing references: {references}']
    summary += [f'  {error}' for error in errors[:MAX_ERRORS]]
    if len(errors) > MAX_ERRORS:
        summary.append(f'  ... and {len(errors) - MAX_ERRORS} more')
    if failed and not errors:
        summary.append('failed without a recognized engine error; see the messages above')
    return summary


def main(logfile, pdf, status):
    logfile, pdf = Path(logfile), Path(pdf)
    summary = [f'exit status: {status}',
               f'pdf: {pdf}, {page_count(pdf)} pages' if pdf.is_file() else 'pdf: none']
    if logfile.is_file():
        summary += summarize(read_log(logfile), status != '0')
    else:
        summary.append(f'log not found: {logfile}')
    print()
    for line in summary:
        print(f'build summary   > {line}')


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
