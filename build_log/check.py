"""Report build problems that ConTeXt's own --errors option doesn't cover.

Usage, from the project root: python3 -m build_log.check LOGFILE ERRORS

Prints all problems found, but only exits with status 1 if some are in the ERRORS
categories. As with --errors, this is a comma-separated list in which each entry
matches any part of a category name, and * is a wildcard.

The log must be from a completed build with these trackers enabled:
system.jobfiles        for missing components
structures.referencing for duplicate labels
"""
import re
import sys
from fnmatch import fnmatchcase
from pathlib import Path

# ConTeXt leaves color codes in the log when its own --errors check fails
COLOR = re.compile(r'\x1b\[[0-9;]*m')
OPENED = re.compile(r"^open source +> .*?name '(.+)'$")
OVERFULL = re.compile(r'^pack quality +> (overfull .*)')
FONT = re.compile(
    r'^(?:selectfont|fonts) +> (?:defining > )?'
    r'(.*(?:has no files for the|unable to define|loading aborted).*)')
# A size that ConTeXt has no predefined settings for, so it derives them by ratio
FONT_SIZE = re.compile(r"^fonts +> bodyfont '(.+)' is defined \(can better be done global")
SETUP = re.compile(r'^setup +> (error in line .*)')
JOBFILE = re.compile(
    r"^system +> jobfiles > \d+ : \w+ : processing (\w+) '(.+)' in (\w+) '(.*)'$")
LABELS = re.compile(
    r"^references +> list entry \d+ provides '.*?' reference '(.+)' on realpage (\d+)$")
REDUNDANT = re.compile(r'^references +> redundant reference (.+)')


# Sections that list inputs and settings, or that --errors already reports
SECTION = re.compile(
    r'^[\w ]+> .*?(start|stop) (?:used (?:files|modules|job files)|commandline \w+'
    r'|embedded fonts|missing \w+(?:: .*)?|possible issues)$')
# Progress messages. Add to these when a harmless one is listed in 'other messages'
ROUTINE = re.compile(r"""^(?:
    (?:open|close)\ source\ +>
  | pages\ +>\ flushing
  | structures?\ +>\ (?:sectioning|(?:begin|end)\ of\ sectionblock)
  | floatblocks\ +>\ \S+\ (?:placed|moved|saved)
  | references\ +>\ (?:list\ entry|name\ .*using\ dedicated\ filter)
  | fonts\ +>\ (?:latin\ modern\ fonts|preloading|'fallback\ .*is\ loaded)
  | fonts\ +>\ otf\ loading\ >\ (?:loading|saving)
  | fonts\ +>\ checking\ >\ char\ .*missing$    # also in a section at the end
  | metapost\ +>\ (?:initializing|loading|trace)
  | graphics\ +>\ compactors
  | colors\ +>\ system\ .*is\ loaded
  | languages\ +>\ language\ .*is\ active
  | backend\ +>\ xmp
  | system\ +>\ (?:$|\ |ConTeXt|'cont-new|beware:\ some\ patches|files\ >|jobfiles\ >
      |lua\ >\ (?:compiling|dumping)|status\ after|status\ >\ quitting)
)""", re.VERBOSE)
MESSAGE = re.compile(r'^[a-z][\w ]*> ')


def matches(pattern, lines):
    found = (pattern.match(line) for line in lines)
    return list(dict.fromkeys(m[1] for m in found if m))


def missing_components(lines):
    """ConTeXt silently skips a structure file that it can't find."""
    opened = set()
    for name in matches(OPENED, lines):
        opened |= {Path(name).name, Path(name).stem}
    missing = {}
    for line in lines:
        if (m := JOBFILE.match(line)) and Path(m[2]).name not in opened:
            kind, name, parent_kind, parent = m.groups()
            missing[f"{kind} '{name}' in {parent_kind} '{parent}'"] = True
    return list(missing)


def duplicate_labels(lines):
    """ConTeXt silently resolves a reference to the first of several equal labels.

    The log omits label prefixes, so this includes labels that are repeated in
    different components. Those are only ambiguous when referenced from elsewhere.
    """
    pages = {}
    for line in lines:
        if m := LABELS.match(line):
            for label in m[1].split(','):
                pages.setdefault(label.strip(), []).append(m[2])
    repeated = [f"'{label}' on PDF pages {', '.join(found)}"
                for label, found in pages.items() if len(found) > 1]
    # ConTeXt itself reports repeats of labels that aren't part of a list
    return repeated + matches(REDUNDANT, lines)


def setup_errors(lines):
    """ConTeXt ignores a malformed setting, and logs its line number but not its file."""
    files = []
    errors = {}
    for line in lines:
        if m := OPENED.match(line):
            files.append(Path(m[1]).name)
        elif line.startswith('close source') and files:
            files.pop()
        elif m := SETUP.match(line):
            errors[f"{m[1]} (in {files[-1] if files else 'unknown file'})"] = True
    return list(errors)


def other_messages(lines):
    """Everything that isn't known to be routine, or isn't in another category."""
    reported = (OVERFULL, FONT, FONT_SIZE, SETUP, REDUNDANT)
    messages = {}
    skipping = False
    for line in lines:
        if m := SECTION.match(line):
            skipping = m[1] == 'start'
        elif not skipping and MESSAGE.match(line) and not ROUTINE.match(line) \
                and not any(p.match(line) for p in reported):
            messages[re.sub(' +> ', ' > ', line)] = True
    return list(messages)


def read_log(logfile):
    text = Path(logfile).read_text(encoding='utf-8', errors='replace')
    return [line.rstrip() for line in COLOR.sub('', text).splitlines()]


def main(logfile, errors):
    lines = read_log(logfile)
    wanted = [e.strip() for e in errors.split(',') if e.strip()]
    problems = {
        'setup errors': setup_errors(lines),
        'overfull boxes': matches(OVERFULL, lines),
        'missing fonts': matches(FONT, lines),
        'unplanned font sizes': matches(FONT_SIZE, lines),
        'missing components': missing_components(lines),
        'duplicate labels': duplicate_labels(lines),
        'other messages': other_messages(lines),
    }
    failed = False
    for category, found in problems.items():
        if not found:
            continue
        fatal = any(fnmatchcase(category, f'*{w}*') for w in wanted)
        failed = failed or fatal
        print(f"\nbuild check     > {category}{'' if fatal else ' (not fatal)'}:")
        for item in found:
            print(f'build check     >   {item}')
    return 1 if failed else 0


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
