#!/usr/bin/env python3
"""Give a game the brain. Run this one file in the game's folder, the first time and every time after:

    python brain.py                  get the newest brain, then offer the game's new lessons back
    python brain.py lessons          only show the lessons that are ready to go back, with a code for that exact text
    python brain.py send             show them and ask; for an agent, after the owner's yes: send --yes CODE
    python brain.py --from PATH      use a local copy of the brain (a folder or a .zip) instead of the download

It copies skills, rules, checks and tools into .brain/ and keeps one marked block in AGENTS.md.
GAME.md, HANDOFF.md and LESSONS.md belong to the game and are never overwritten.
Nothing stays linked: no submodule, no remote, no shared folder, and the brain keeps no list of games.
Commit the result, so that an agent that only has this game can read it. Standard library only.
"""
import argparse
import datetime
import fnmatch
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import zipfile

REPO = 'Auhunwardsen/Game_Development_Knowledge'
URL = f'https://codeload.github.com/{REPO}/zip/refs/heads/main'
COPY = '.brain'
VERSION = COPY+'/VERSION.json'
LIST = 'harness/game_copy.json'
MAX_DOWNLOAD = 200_000_000
MAX_SEND = 5000
START, END = '<!-- brain:start (python brain.py rewrites this part) -->', '<!-- brain:end -->'

AGENTS = '''## The brain: how work is done in this game
Your knowledge about making games is in `.brain/`, copied here from a separate project. Use it for every task, without being asked.

1. Read `GAME.md` (this game's own choices) and `HANDOFF.md` (where the last agent stopped). What the owner says now wins, then `GAME.md`, then the brain.
2. Before each task run `python .brain/harness/context.py "the task" --project-dir .` (`python3` on Mac and Linux). Read the rules, cards and checks it names, and no more. Never open all of `.brain/`.
3. Follow `.brain/AGENTS.md` as **game work**. Paths in the brain's files start at `.brain/`. Where they say `git gdk`, run `python .brain/gdk.py`. Where they say `GDK_INBOX.md`, use `LESSONS.md`. The parts about hub work, its handoff and its pull requests are not for you, and links to tests, examples or training reports lead to files that were left out on purpose.
4. Always: research first, show a quick mock-up and wait for a yes before full production, look at the result from all sides and in motion, and let someone other than the maker check it. Never say "finished" before the skill check in `.brain/AGENTS.md` passes. If a check cannot run, say so.
5. Never edit `.brain/`; the next update replaces it. Game choices go in `GAME.md`. A lesson that would help any game goes in `LESSONS.md` under `## New`, as `- [universal] what went wrong -> what to do`, without names, story or paths.
6. Before the final review, and before you stop, rewrite `HANDOFF.md`: now, next, blocked, watch out.
7. `python brain.py` brings in what the brain has learned since. Run it when the owner asks. Show the owner the exact text of `python brain.py lessons` and send it only after a yes: it becomes public.'''

IN_A_GAME = '''> **You are in a game, in its copy of the brain.** Do game work only. The game's own `AGENTS.md`, one folder up, comes first. Everything below about hub work, pull requests to this repository, its `HANDOFF.md`, retraining or training does not apply here.

'''

GAME = '''# {name}
This game's own choices. The brain never changes this file and never receives it.

Engine: {engine}
Version: {version}
Style: {style}
Genre: {genre}
Perspective: {perspective}
Implementation: {implementation}
Private names: {name}

<!-- Engine: ue5, godot, unity or custom. Style: 2d, hd2d, 3d, voxel or unspecified.
Private names: title, characters and places, with commas between them. A lesson that holds one is not sent. -->

## What the game is
- Not decided yet.

## Look and sound
- Not decided yet.

## Limits (frame rate, memory, platforms)
- Not decided yet.

## Decisions (date, what the owner decided)
- None yet.
'''

LESSONS = '''# Lessons for the brain
<!-- One line each, under New: - [universal] what went wrong -> what to do
Use [engine:ue5] or [style:hd2d] when it only holds there. No names, story, paths or links. -->

## Sent

## New
'''

# Git must not glue two versions of a file in the copy together; the next update settles which one is right.
ATTRIBUTES = b'* -text -merge linguist-vendored\nVERSION.json merge\n'
IGNORE = b'# The game\'s own rules, such as Saved/ or *.json, must not hide parts of the brain.\n!*\n__pycache__/\n*.pyc\nlocal-private/\n'

HANDOFF = '# Handoff\nUpdated: {now} UTC\n\n## Now\n- The brain was just added. Nothing is built yet.\n\n## Next\n- Fill in GAME.md with the owner.\n\n## Blocked\n- None.\n\n## Watch out\n- None.\n'


class Stop(Exception):
    """Something the person has to know; nothing was half done."""


def digest(data):
    """Same value for Windows and Unix line ends, because Git may change them on checkout."""
    return hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest()


def git(root, *args):
    try:
        run = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    except OSError:
        return None
    return run.stdout.strip() if run.returncode == 0 else None


def game_root(start):
    here = Path(start).resolve()
    top = git(here, 'rev-parse', '--show-toplevel')
    root = Path(top).resolve() if top else here
    if (root/LIST).is_file():
        raise Stop('This is the brain itself. Open the folder of a game and run the command there.')
    if COPY in root.parts:
        raise Stop('This is the copy inside a game. Run the command in the game\'s main folder.')
    if root == Path.home().resolve() or root == Path(root.anchor):
        raise Stop(f'{root} is not a game folder. Open the game\'s folder first.')
    return root


# ---- getting the brain

def safe(name):
    path = PurePosixPath(name)
    return bool(name) and '\\' not in name and ':' not in name and not path.is_absolute() and '..' not in path.parts


def from_zip(path):
    files = {}
    try:
        with zipfile.ZipFile(path) as archive:
            commit = archive.comment.decode('ascii', 'replace')
            for info in archive.infolist():
                if info.is_dir():
                    continue
                name = info.filename.partition('/')[2]
                if not safe(name):
                    raise Stop(f'The download holds an unsafe path ({info.filename!r}). Nothing was changed.')
                if (info.external_attr >> 16) & 0o170000 == 0o120000:
                    continue  # a symbolic link
                files[name] = lambda info=info: zipfile.ZipFile(path).read(info)
    except (zipfile.BadZipFile, OSError) as exc:
        raise Stop(f'The download is damaged ({exc}). Nothing was changed. Run the command again.') from exc
    return files, commit if re.fullmatch('[0-9a-f]{40}', commit) else 'unknown'


def from_folder(folder):
    folder = Path(folder).resolve()
    listed = git(folder, 'ls-files', '-co', '--exclude-standard', '-z')
    names = listed.split('\0') if listed else [p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()]
    files = {n: (folder/n).read_bytes for n in names if n and safe(n) and (folder/n).is_file() and not (folder/n).is_symlink()}
    commit = git(folder, 'rev-parse', 'HEAD') or 'unknown'
    return files, commit+('+local changes' if git(folder, 'status', '--porcelain') else '')


def curl(target):
    tool = Path(os.environ.get('SystemRoot', r'C:\Windows'))/'System32/curl.exe' if os.name == 'nt' else shutil.which('curl')
    try:
        run = subprocess.run([str(tool), '-q', '-fsSL', '--proto', '=https', '--max-time', '300', '--max-filesize', str(MAX_DOWNLOAD), '-o', str(target), URL],
                             capture_output=True, timeout=330)
    except (OSError, subprocess.SubprocessError):
        return False
    return run.returncode == 0 and target.is_file() and target.stat().st_size <= MAX_DOWNLOAD


def download(folder):
    target = Path(folder)/'brain.zip'
    try:
        with urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'brain.py'}), timeout=60) as reply, target.open('wb') as out:
            size = 0
            while block := reply.read(1 << 20):
                size += len(block)
                if size > MAX_DOWNLOAD:
                    raise Stop('The download is far bigger than the brain should be. Nothing was changed.')
                out.write(block)
    except OSError as exc:
        # Windows can keep an expired certificate that Python trips over. The system's own curl checks certificates too, and copes.
        if isinstance(getattr(exc, 'reason', exc), ssl.SSLCertVerificationError) and curl(target):
            return target
        raise Stop(f'Could not download the brain ({exc}). Nothing was changed. Try again later, or use --from with a local copy.') from exc
    return target


def chosen(files):
    """Only the files a game needs, by the list that the brain itself keeps."""
    if LIST not in files:
        raise Stop('That is not the brain, or it is too old to copy into a game. Nothing was changed.')
    rules = json.loads(files[LIST]())
    hit = lambda name, patterns: any(name == p or p.endswith('/') and name.startswith(p) or '*' in p and fnmatch.fnmatchcase(name, p) for p in patterns)
    names = sorted(n for n in files if hit(n, rules['copy']) and not hit(n, rules['leave_out']))
    missing = [n for n in rules['must_have'] if n not in names]
    if missing:
        raise Stop('The brain is incomplete: '+', '.join(missing)+'. Nothing was changed.')
    new = {n: files[n]() for n in names}
    new = {n: d if b'\0' in d else d.replace(b'\r\n', b'\n') for n, d in new.items()}
    new['AGENTS.md'] = IN_A_GAME.encode()+new['AGENTS.md']
    new.update({'.gitattributes': ATTRIBUTES, '.gitignore': IGNORE})
    return new


# ---- writing into the game

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=path.parent, prefix='.brain-')
    try:
        with os.fdopen(handle, 'wb') as out:
            out.write(data)
        os.chmod(name, 0o644)
        os.replace(name, path)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise


def version(root):
    path = root/VERSION
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if all(isinstance(k, str) and safe(k) for k in data['files']):
            return dict(commit=data['commit'], files={k: {v} if isinstance(v, str) else set(v) for k, v in data['files'].items()})
    except (ValueError, KeyError, TypeError):
        # Two branches were updated and then merged: take the files of both lists; the update settles the rest.
        both = {}
        for name, value in re.findall(r'^\s*"([^"]+)": "([0-9a-f]{64})"', path.read_text(encoding='utf-8', errors='replace'), re.M):
            both.setdefault(name, set()).add(value)
        if both and all(map(safe, both)):
            return dict(commit=None, files=both)
    raise Stop(f'{VERSION} is damaged. Restore it with Git, or delete the {COPY} folder and run the command again.')


def no_links(root, name):
    path = root
    for part in PurePosixPath(name).parts:
        path = path/part
        if path.is_symlink():
            raise Stop(f'{name} goes through a link to another place. Replace the link with a normal file or folder first.')


def kept_aside(root):
    return root/'brain_edits'/datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S')


def save_version(root, commit, files):
    write(root/VERSION, (json.dumps(dict(commit=commit, files=files), indent=1, sort_keys=True)+'\n').encode())


def update_copy(root, new, commit, keep):
    old = version(root)
    had = old.get('files', {})
    want = {n: digest(d) for n, d in new.items()}
    for name in {*want, *had}:
        no_links(root, f'{COPY}/{name}')
    added = [n for n in want if n not in had]
    changed = [n for n in want if n in had and had[n] != {want[n]}]
    dropped = [n for n in had if n not in want]
    saved = []
    done = {n: {d} for n, d in want.items()}
    if had != done:  # both lists first: after a break, the next run still knows every file that came from the brain
        save_version(root, None, {n: sorted(had.get(n, set())|done.get(n, set())) for n in {*had, *want}})
    for name in sorted({*want, *had}, key=lambda n: (n in want, n)):  # old files first, one may be in the way of a new folder
        path = root/COPY/name
        now = digest(path.read_bytes()) if path.is_file() else None
        if now and now not in {*had.get(name, ()), want.get(name)}:  # someone worked in the copy; keep their version
            write(keep/name, path.read_bytes())
            saved.append(name)
        if name in want and now != want[name]:
            for block in [*reversed([p for p in path.parents if p.is_relative_to(root/COPY)]), path]:
                if block.is_dir() if block == path else block.is_file():  # a file where a folder belongs, or the other way round
                    (keep/block.relative_to(root/COPY)).parent.mkdir(parents=True, exist_ok=True)
                    os.replace(block, keep/block.relative_to(root/COPY))
                    saved.append(block.relative_to(root/COPY).as_posix())
            write(path, new[name])
        elif name not in want and now:
            path.unlink()
            for folder in path.parents:
                if folder == root/COPY or any(folder.iterdir()):
                    break
                folder.rmdir()
    if had != done or old.get('commit') != commit:
        save_version(root, commit, want)
    return added, changed, dropped, saved


def update_command(root, data, keep):
    """Put the newest brain.py into the game. Someone else's file of that name stops the update; edits to ours are kept aside."""
    no_links(root, 'brain.py')
    mine = root/'brain.py'
    now = mine.read_bytes() if mine.exists() else None
    if now is not None and digest(now) != digest(data):
        if b'Give a game the brain' not in now:
            raise Stop('This game already has its own file named brain.py. Nothing was changed. Rename that file first.')
        known = version(root).get('files', {}).get('brain.py')
        if known and digest(now) not in known:
            write(keep/'command'/'brain.py', now)
            print(f'brain.py had been edited. That version is kept in {keep.relative_to(root).as_posix()}/command/.')
    if now is None or digest(now) != digest(data):
        compile(data, 'brain.py', 'exec')
        write(mine, data)
    # Without this, Git can write conflict marks into the command itself, and then it cannot start.
    path, line = root/'.gitattributes', b'/brain.py -merge'
    no_links(root, '.gitattributes')
    raw = path.read_bytes() if path.exists() else b''
    if line not in raw.splitlines():
        write(path, raw+(b'' if not raw or raw.endswith(b'\n') else b'\n')+line+b'\n')


def update_block(path, body):
    """Replace only what is between the marks, and leave every other byte alone."""
    raw = path.read_bytes() if path.exists() else b''
    eol = b'\r\n' if b'\r\n' in raw else b'\n'
    block = eol.join(line.encode() for line in [START, *body.splitlines(), END])
    first, last = raw.count(START.encode()), raw.count(END.encode())
    if first == last == 1 and raw.index(START.encode()) < raw.index(END.encode()):
        new = raw[:raw.index(START.encode())]+block+raw[raw.index(END.encode())+len(END):]
    elif first or last:
        raise Stop(f'The brain\'s marks in {path.name} are damaged. Delete everything from brain:start to brain:end and run the command again.')
    else:
        new = raw+(b'' if not raw else eol if raw.endswith(b'\n') else eol*2)+block+eol
    if new != raw:
        write(path, new)
    return new != raw


def library(root):
    """The checks for settings and lessons are the brain's own; load them from the copy."""
    sys.dont_write_bytecode = True
    ours = lambda: [n for n in sys.modules if n == 'harness' or n.startswith('harness.')]
    other = {n: sys.modules.pop(n) for n in ours()}
    sys.path.insert(0, str(root/COPY))
    try:
        from harness import studio, project_setup
    finally:
        sys.path.pop(0)
        for name in ours():
            del sys.modules[name]
        sys.modules.update(other)
    return studio, project_setup


def game_files(root):
    made = []
    studio, setup = library(root)
    for name in ('GAME.md', 'LESSONS.md', 'HANDOFF.md', 'AGENTS.md', 'CLAUDE.md', 'GEMINI.md'):
        no_links(root, name)
    if not (root/'GAME.md').exists():
        known = dict.fromkeys(('style', 'genre', 'perspective', 'implementation'), 'unspecified')
        known.update(engine='unspecified', version='unspecified')
        try:
            known['engine'], known['version'] = setup.detect(root)
        except ValueError:
            pass
        try:
            link = json.loads((root/studio.LINK).read_text(encoding='utf-8-sig'))  # a game that used the old setup
            known.update({k: link[k] for k in known if isinstance(link.get(k), str)})
        except (OSError, ValueError, AttributeError):
            pass
        write(root/'GAME.md', GAME.format(name=root.name, **known).encode())
        made.append('GAME.md')
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M')
    for name, text in (('LESSONS.md', LESSONS), ('HANDOFF.md', HANDOFF.format(now=now))):
        if not (root/name).exists():
            write(root/name, text.encode())
            made.append(name)
    update_block(root/'AGENTS.md', AGENTS)
    for name, line in (('CLAUDE.md', '@AGENTS.md'), ('GEMINI.md', '@./AGENTS.md')):  # these tools do not read AGENTS.md by themselves
        path = root/name
        if not path.exists() or not re.search(r'@(\./)?AGENTS\.md', path.read_text(encoding='utf-8', errors='replace')):
            update_block(path, line)
    return made


# ---- lessons back to the brain

def sections(text):
    """(before, the lines under the one "## New", after it up to the end)"""
    marks = list(re.finditer(r'^## New[ \t]*\r?$\n?', text, re.M))
    if len(marks) != 1:
        raise Stop(f'LESSONS.md needs exactly one line "## New" and has {len(marks)}. Nothing was sent.')
    end = re.compile(r'^#{1,2} ', re.M).search(text, marks[0].end())
    end = end.start() if end else len(text)
    return text[:marks[0].end()], text[marks[0].end():end], text[end:]


def ready(root):
    """(lines that may be sent, problems). The brain runs the same check when they arrive."""
    studio, _ = library(root)
    path = root/studio.LESSONS
    if not path.is_file():
        return [], []
    text = path.read_text(encoding='utf-8-sig')
    link = studio.linked(root)
    before, new, after = sections(text)
    rows, wrong = studio.lessons(new, studio.scopes(link), studio.private_names(root))
    sent = {row['key'] for line in (before+after).splitlines() if (row := studio.lesson(line.strip()))}
    wrong += [(r['summary']+' -> '+r['rule'], 'this rule is already in another part of LESSONS.md') for r in rows if r['key'] in sent]
    keys = {r['key'] for r in rows}
    wrong += [(line, 'another line under New has the same rule') for line in map(str.strip, new.splitlines())
              if (row := studio.lesson(line)) and row['key'] in keys and row not in rows]
    return [r for r in rows if r['key'] not in sent], wrong


def message(rows):
    return '# Lessons from a game\n'+''.join(f"- [{r['scope']}] {r['summary']} -> {r['rule']}\n" for r in rows)


def batch(rows):
    out = []
    for row in rows:
        if out and len(urllib.parse.quote(message([*out, row]))) > MAX_SEND:
            break
        out.append(row)
    return out


def mark_sent(root, rows):
    path = root/'LESSONS.md'
    raw = path.read_bytes().decode('utf-8')
    head, new, after = sections(raw)
    head, mark, rest = head.rpartition('## New')
    studio, _ = library(root)
    gone, left = [], []
    for line in new.splitlines(keepends=True):
        row = studio.lesson(line.strip())
        (gone if row in rows else left).append(line)
    gone = ''.join(x if x.endswith('\n') else x+'\n' for x in gone)
    if '## Sent' in head:
        before, title, sent = head.rpartition('## Sent')
        head = before+title+sent.rstrip()+('\n' if sent.strip() else '\n\n')+gone+'\n'
    else:
        head += '## Sent\n\n'+gone+'\n'
    write(path, (head+mark+rest+''.join(left)+after).encode())


def pull_request(text, key):
    """Through the GitHub command line tool if it is here and allowed; else None."""
    if not shutil.which('gh'):
        return None
    def api(*args):
        run = subprocess.run(['gh', 'api', *args], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
        if run.returncode:
            raise RuntimeError
        return json.loads(run.stdout)
    import base64
    branch, file = 'lessons/'+key, f'repos/{REPO}/contents/lessons/inbox/{key}.md'
    def there(path):
        try:
            return api(path)
        except RuntimeError:
            return None
    try:
        # The same text may have been sent before, from another game or by a run that broke off.
        before = api(f'repos/{REPO}/pulls?state=all&head={REPO.split("/")[0]}:{branch}')
        if before:
            return before[0]['html_url']
        if there(f'repos/{REPO}/git/ref/heads/{branch}') is None:
            base = api(f'repos/{REPO}/git/ref/heads/main')['object']['sha']
            api(f'repos/{REPO}/git/refs', '-f', 'ref=refs/heads/'+branch, '-f', 'sha='+base)
        if there(f'{file}?ref={branch}') is None:
            api('-X', 'PUT', file, '-f', 'message=Add lessons from a game',
                '-f', 'branch='+branch, '-f', 'content='+base64.b64encode(text.encode()).decode())
        return api(f'repos/{REPO}/pulls', '-f', 'title=Lessons from a game', '-f', 'head='+branch, '-f', 'base=main',
                   '-f', 'body=Untested lessons from work on a game. Text only. Each needs a paired test before it becomes a rule.')['html_url']
    except (RuntimeError, ValueError, KeyError, OSError, subprocess.SubprocessError):
        return None


def yes(question):
    if not (sys.stdin and sys.stdin.isatty() and sys.stdout.isatty()):
        return False
    return input(question+' [y/N] ').strip().lower() in ('y', 'yes')


def offer(root, ask=True, approved=None):
    """Show the exact text. It leaves only after a yes at the question, or with the code of the text that the owner read."""
    rows, wrong = ready(root)
    for line, why in wrong[:5]:
        print(f'  Not ready: {line[:90]} ({why})')
    if not rows:
        print('Lessons for the brain: none ready.')
        return
    rows = batch(rows)
    text = message(rows)
    print(f'Lessons for the brain: {len(rows)} ready. This exact text would become public:\n')
    print(text)
    print('To keep a line in the game, move it above "## New".')
    key = digest(text.encode())[:16]
    if approved not in (None, key[:8]):
        raise Stop(f'The lessons are not the text that was approved, so nothing was sent. Show the owner the text above and ask again. Its code is {key[:8]}.')
    if not (approved or ask and yes('Send it to the brain?')):
        print(f'Not sent. After the owner has read this text and said yes: python brain.py send --yes {key[:8]}')
        return
    link = pull_request(text, key)
    if link:
        mark_sent(root, rows)
        print('Sent. The owner can look at it here:', link)
        return
    print('Open this page, signed in to GitHub, and press the green button to propose the file:')
    print(f'https://github.com/{REPO}/new/main?'+urllib.parse.urlencode(dict(filename=f'lessons/inbox/{key}.md', value=text)))
    if yes('Did you propose it?'):
        mark_sent(root, rows)
    else:
        print('The lessons stay under "## New". Once the file is proposed, move them to "## Sent".')


# ---- the command

def update(root, source):
    with tempfile.TemporaryDirectory() as temp:
        if source is None:
            print('Getting the newest brain ...')
            source = download(temp)
        source = Path(source)
        if not source.exists():
            raise Stop(f'{source} does not exist.')
        files, commit = from_folder(source) if source.is_dir() else from_zip(source)
        new = chosen(files)
        mine, keep = root/'brain.py', kept_aside(root)
        running = digest(Path(__file__).read_bytes())  # before it may be replaced
        update_command(root, new['brain.py'], keep)
        if running != digest(new['brain.py']) and not os.environ.get('BRAIN_RESTARTED'):
            # The command itself was updated: let the new one do the rest.
            return subprocess.run([sys.executable, '-B', str(mine), '--from', str(source)], cwd=root,
                                  env=dict(os.environ, BRAIN_RESTARTED='1')).returncode
        first = not (root/VERSION).exists()
        added, changed, dropped, saved = update_copy(root, new, commit, keep)
    made = game_files(root)
    if first:
        print(f'This game now has the brain: {len(new)} files in {COPY}/ (version {commit[:12]}).')
    elif added or changed or dropped:
        print(f'Brain updated to {commit[:12]}: {len(added)} new, {len(changed)} changed, {len(dropped)} removed files.')
    else:
        print(f'The brain is up to date ({commit[:12]}).')
    if made:
        print('Made for this game, yours to change:', ', '.join(made))
    if saved:
        print(f'{len(saved)} file(s) in {COPY}/ had been edited. The edits are kept in {keep.relative_to(root).as_posix()}/. A lesson belongs in LESSONS.md.')
    if git(root, 'rev-parse', '--git-dir') is None:
        print('This folder has no Git yet. Run "git init", so that the work is kept and the finish check can run.')
    else:
        sample = '\n'.join([VERSION, *(f'{COPY}/{n}' for n in new), 'GAME.md', 'LESSONS.md', 'HANDOFF.md', 'AGENTS.md', 'CLAUDE.md', 'GEMINI.md', 'brain.py'])
        run = subprocess.run(['git', '-C', str(root), 'check-ignore', '--no-index', '--stdin'], input=sample, capture_output=True, text=True, encoding='utf-8')
        hidden = run.stdout.splitlines()
        if hidden:
            print(f'Warning: this game\'s .gitignore hides {len(hidden)} of these files, such as {hidden[0]}.')
            print('Agents elsewhere will miss them. Add to the end of .gitignore:', *sorted({'!/'+n.split('/')[0]+('/' if '/' in n else '') for n in hidden}))
        if first or added or changed or dropped or made:
            print('Next: commit these files, then any agent that opens this game has the brain.')
    old = git(root, 'config', '--local', '--get', 'gameknowledge.hub')
    if old:
        print('This game still has the old link to a folder on this PC. The steps to remove it: .brain/docs/OLD_GAME_LINK.md, "Leave the old link".')
    absent = [pip for pip, name in (('numpy', 'numpy'), ('scipy', 'scipy'), ('pillow', 'PIL')) if importlib.util.find_spec(name) is None]
    if absent:
        print(f'Some checks need free Python packages that are missing here: python -m pip install {" ".join(absent)}')
    print()
    try:
        offer(root)
    except Stop as exc:  # the update itself is done
        print('Lessons for the brain:', exc)
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('do', nargs='?', choices=('update', 'lessons', 'send'), default='update')
    parser.add_argument('--from', dest='source', metavar='PATH')
    parser.add_argument('--yes', metavar='CODE', help='with send: the code of the text that the owner has read and approved')
    args = parser.parse_args(argv)
    try:
        root = game_root('.')
        if args.do == 'update':
            return update(root, args.source)
        if not (root/VERSION).is_file():
            raise Stop('This game does not have the brain yet. Run: python brain.py')
        offer(root, ask=args.do == 'send', approved=args.yes if args.do == 'send' else None)
        return 0
    except (Stop, ValueError) as exc:
        print('STOPPED:', exc, file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
