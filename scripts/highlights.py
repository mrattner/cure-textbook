"""Convert font switches in component files to named highlights.

Usage: highlights.py FILE...

Rewrites {\\bf text} as \\Strong{text} and {\\em text} as \\Ital{text}, in place.
Both highlights are defined in env_Macros.tex. Nested groups are converted too,
and italic corrections (\\/) are kept, so the typeset result doesn't change.
"""
import re
import sys
from pathlib import Path

COMMANDS = {'bf': 'Strong', 'em': 'Ital'}
# TeX skips spaces after a control word, so they aren't part of the text
SWITCH = re.compile(r'\{\\(bf|em)(?![a-zA-Z])\s*')


def convert(source: str) -> str:
    """Return the source with all font switch groups converted."""
    return SWITCH.sub(lambda match: f'\\{COMMANDS[match[1]]}{{', source)


def strip_markup(source: str) -> str:
    """Return the source without either form of the markup, for comparison."""
    source = SWITCH.sub('{', source)
    return re.sub(r'\\(?:Strong|Ital)\{', '{', source)


def main(paths: list[str]) -> None:
    for path in map(Path, paths):
        source = path.read_text(encoding='utf-8')
        result = convert(source)
        if strip_markup(source) != strip_markup(result):
            sys.exit(f'{path}: text would change, not converted')
        if result != source:
            path.write_text(result, encoding='utf-8')
            print(f'{path}: {len(SWITCH.findall(source))} converted')


if __name__ == '__main__':
    main(sys.argv[1:])
