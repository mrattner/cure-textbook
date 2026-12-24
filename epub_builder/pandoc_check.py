"""Fail unless the Pandoc whose `pandoc --version` is on stdin works with the pinned panflute."""
import re
import sys

import click

# From panflute's "Supported pandoc versions" table; update with its pin in requirements.txt
SUPPORTED = ((2, 11, 4), (3, 14))


def parse(version_text: str) -> tuple[int, ...]:
    """The version numbers in the first line of `pandoc --version`."""
    found = re.match(r'pandoc(?:\.exe)? (\d+(?:\.\d+)*)', version_text)
    if not found:
        raise ValueError(f'not the output of `pandoc --version`: {version_text[:40]!r}')
    return tuple(map(int, found[1].split('.')))


def supported(version: tuple[int, ...]) -> bool:
    low, high = SUPPORTED
    # A version up to `high` in its given components counts: 3.14.2 is in 3.14
    return low <= version and version[:len(high)] <= high


def dotted(version: tuple[int, ...]) -> str:
    return '.'.join(map(str, version))


@click.command(help=__doc__)
def main() -> None:
    version = parse(sys.stdin.read())
    if not supported(version):
        sys.exit(f'Pandoc {dotted(version)} is not supported by the pinned panflute, which '
                 f'needs Pandoc {dotted(SUPPORTED[0])} to {dotted(SUPPORTED[1])}: install a '
                 'supported Pandoc, or change the pin in requirements.txt and run `just setup`')
    click.echo(f'Pandoc {dotted(version)}')


if __name__ == '__main__':
    main()
