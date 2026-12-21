"""Remove ANSI color codes from a ConTeXt log file, in place.

Usage, from the project root: python3 -m build_log.decolor LOGFILE

With --ansilog, ConTeXt writes a log without colors, except when its own --errors
check fails. Run this on every log, so that a log is always plain text.
"""
import re
import sys

COLOR = re.compile(r'\x1b\[[0-9;]*m')


def strip_colors(logfile):
    # Keep every other byte as it is: invalid UTF-8 and line endings included
    with open(logfile, encoding='utf-8', errors='surrogateescape', newline='') as f:
        text = f.read()
    plain = COLOR.sub('', text)
    if plain != text:
        with open(logfile, 'w', encoding='utf-8', errors='surrogateescape', newline='') as f:
            f.write(plain)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    strip_colors(sys.argv[1])
