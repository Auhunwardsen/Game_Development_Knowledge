"""Keep one short HANDOFF.md that the next agent, of any vendor, can continue from.

Usage:
  handoff.py new DIR                 create DIR/HANDOFF.md for a game; never overwrites
  handoff.py check [DIR]             form and size; for this public repository also private paths and addresses
  handoff.py check --base GIT_REF    also fail when this branch changed files but not HANDOFF.md
"""
import argparse
import datetime
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
NAME = 'HANDOFF.md'
LIMIT = 4000
SECTIONS = ('Now', 'Next', 'Blocked', 'Watch out')
PRIVATE = re.compile(r'(?<![A-Za-z])[A-Za-z]:[\\/](?!/)|/(?:Users|home)/|[\w.+-]+@[\w-]+\.\w+')


def problems(text, public):
    found = []
    if len(text.encode('utf-8')) > LIMIT:
        found.append(f'over {LIMIT} bytes; remove what is finished, Git keeps the history')
    stamp = re.search(r'^Updated: (\d{4}-\d\d-\d\d \d\d:\d\d) UTC', text, re.M)
    try:
        datetime.datetime.strptime(stamp[1], '%Y-%m-%d %H:%M')
    except (TypeError, ValueError):
        found.append('needs a line "Updated: YYYY-MM-DD HH:MM UTC"')
    for name in SECTIONS:
        body = re.search(rf'^## {name}[ \t]*\n(.*?)(?=^## |\Z)', text, re.M | re.S)
        if not body or not body[1].strip():
            found.append(f'section "## {name}" is missing or empty; write "- None." if there is nothing')
    if public and PRIVATE.search(text):
        found.append('names a private path or e-mail address, and this repository is public')
    return found


def check(folder, base=None):
    path = Path(folder)/NAME
    if not path.is_file():
        return [f'{NAME} is missing']
    found = problems(path.read_text(encoding='utf-8'), path.parent.resolve() == ROOT)
    if base:
        run = subprocess.run(['git', '-C', str(folder), 'diff', '--name-only', '-z', base+'...HEAD'],
                             capture_output=True, text=True, encoding='utf-8')
        if run.returncode:
            return found+[f'cannot compare with {base}']
        files = [f for f in run.stdout.split('\0') if f]
        if files and NAME not in files:
            found.append(f'{len(files)} file(s) changed on this branch, but {NAME} was not updated')
    return found


def new(folder):
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M')
    text = f'# Handoff\nUpdated: {now} UTC\n\n'+'\n'.join(f'## {s}\n- None.\n' for s in SECTIONS)
    with (Path(folder)/NAME).open('x', encoding='utf-8', newline='\n') as out:
        out.write(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('new', 'check'))
    parser.add_argument('folder', nargs='?')
    parser.add_argument('--base')
    args = parser.parse_args(argv)
    if args.command == 'new':
        if not args.folder:
            parser.error('new needs the game folder')
        try:
            new(args.folder)
        except OSError as exc:
            parser.error(str(exc))
        return 0
    found = check(args.folder or ROOT, args.base)
    print('\n'.join('FAIL '+f for f in found) or 'PASS handoff')
    return bool(found)


if __name__ == '__main__':
    sys.exit(main())
