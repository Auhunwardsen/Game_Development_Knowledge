#!/usr/bin/env python3
"""Make this repository's skills and routing rules available to every AI coding agent on this computer.

  install_global_agents.py [--agents all|agents,claude,codex,gemini,copilot] [--mode symlink|copy]
                           [--home DIR] [--dry-run] [--uninstall]

Links (or copies) each folder in skills/ into the agents' skill folders, and keeps one marked block in their
instruction files. It changes nothing else: folders it did not install and text outside the block are left alone.
Needs only the Python 3 standard library. Works on Windows, macOS and Linux."""
import argparse, hashlib, json, os, pathlib, re, shutil, stat, sys, tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
START = '<!-- Game_Development_Knowledge:START -->'
END = '<!-- Game_Development_Knowledge:END -->'
MARK = '.game-development-knowledge.json'  # left inside every copied skill, so it can be recognised later
# agent: (skill folders, skill folders used only if they already exist, instruction file)
TARGETS = {
    'agents': (['.agents/skills'], [], None),
    'claude': (['.claude/skills'], [], '.claude/CLAUDE.md'),
    'codex': (['.agents/skills'], ['.codex/skills'], '.codex/AGENTS.md'),
    'gemini': (['.gemini/skills'], [], '.gemini/GEMINI.md'),
    'copilot': (['.copilot/skills'], [], None),
}


def block(newline='\n'):
    root = REPO.as_posix()
    python = 'py' if os.name == 'nt' and not shutil.which('python3') else 'python3'
    script = f'{root}/tools/concepts.py'
    if ' ' in script:
        script = f"'{script}'"
    return newline.join([
        START,
        '## Game Development Knowledge Base',
        f'For any game-development task, read `{root}/AGENTS.md` and `{root}/agents/ROUTING.md`.',
        'For attached games, use the project hub from `git config --local --get gameknowledge.hub` instead. From that trusted hub run `harness/context.py --catalog` and load task context with `--project-dir`.',
        f'Otherwise run `{python} {script} --brief "<keywords>"` before editing and grade outputs with `exams/map.json`.',
        END])


def digest(folder):
    """One hash for a copied skill, without the marker and Python caches."""
    h = hashlib.sha256()
    for f in sorted(folder.rglob('*')):
        name = f.relative_to(folder).as_posix()
        if name != MARK and '__pycache__' not in f.relative_to(folder).parts:
            what = b'link ' + os.readlink(f).encode() if f.is_symlink() else b'folder' if f.is_dir() else f.read_bytes()
            h.update(name.encode() + b'\0' + what + b'\0')
    return h.hexdigest()


def owner(dest, name):
    """Who made dest: None (nothing there), 'link', 'copy', 'edited' (our copy, changed since), 'source' or 'user'."""
    if dest.is_symlink():
        target = pathlib.Path(os.readlink(dest))
        if str(target).startswith('\\\\?\\'):
            target = pathlib.Path(str(target)[4:])
        target = pathlib.Path(os.path.normpath(dest.parent / target))
        if target.name != name or target.parent.name != 'skills':
            return 'user'
        root = target.parent.parent
        ours = root.resolve() == REPO or (root / 'tools/install_global_agents.py').is_file()
        moved = not root.exists() and 'game_development_knowledge' in str(target).lower()
        return 'link' if ours or moved else 'user'
    if not dest.exists():
        return None
    if dest.resolve() == (REPO / 'skills' / name).resolve():
        return 'source'  # the skill folder itself is linked to this repository
    try:
        mark = json.loads((dest / MARK).read_text(encoding='utf-8'))
        if mark.get('from') != 'Game_Development_Knowledge':
            return 'user'
    except (OSError, ValueError, AttributeError):
        return 'user'
    return 'copy' if mark.get('sha256') == digest(dest) else 'edited'


def remove(dest):
    if dest.is_symlink():
        try:
            dest.unlink()
        except OSError:  # Windows removes a folder link this way; the target is never touched
            os.rmdir(dest)
    else:
        shutil.rmtree(dest)


def copy(source, dest):
    """Copy beside the destination first, then rename, so a failure never leaves half a skill."""
    temporary = pathlib.Path(tempfile.mkdtemp(prefix='.gdk-', dir=dest.parent))
    try:
        made = temporary / dest.name
        shutil.copytree(source, made, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        (made / MARK).write_text(json.dumps({'from': 'Game_Development_Knowledge', 'source': source.as_posix(), 'sha256': digest(made)}) + '\n', encoding='utf-8')
        if dest.is_symlink() or dest.exists():
            remove(dest)
        os.replace(made, dest)
    finally:
        shutil.rmtree(temporary, ignore_errors=True)


LINE = r'(?m:^|(?<=\ufeff))%s(?m:(?=[ \t]*\r?$))'  # a marker counts only on a line of its own, not when quoted in a sentence
OPEN, CLOSE = LINE % re.escape(START), LINE % re.escape(END)


def edit(data, uninstall):
    """New bytes for an instruction file. Text outside the block is kept byte for byte."""
    code = next((c for b, c in ((b'\xff\xfe', 'utf-16-le'), (b'\xfe\xff', 'utf-16-be')) if data.startswith(b)), 'utf-8')  # old PowerShell writes UTF-16
    if data[:4] in (b'\xff\xfe\0\0', b'\0\0\xfe\xff') or code == 'utf-8' and b'\0' in data:
        raise ValueError('it is not a text file in a known encoding')
    errors = 'surrogateescape' if code == 'utf-8' else 'surrogatepass'
    text = data.decode(code, errors)
    order = [m.group() for m in re.finditer(f'{OPEN}|{CLOSE}', text)]
    if order != [START, END] * (len(order) // 2):
        raise ValueError('its Game_Development_Knowledge markers do not pair up')
    newline = '\r\n' if '\r\n' in text else '\n'
    found = re.compile(OPEN + r'(?s:.*?)' + CLOSE)
    whole = r'(?:(?<=\n)\r?\n)?' + found.pattern + r'[ \t]*(?:\r?\n)?'
    if uninstall:
        text = re.sub(whole, '', text)
    elif order:
        first = found.search(text)
        rest = re.sub(whole, '', text[first.end():]) if len(order) > 2 else text[first.end():]
        text = text[:first.start()] + block(newline) + rest
    else:
        gap = '' if not text.strip('\ufeff') else newline if text.endswith('\n') else newline * 2
        text += gap + block(newline) + newline
    return text.encode(code, errors)


def write(path, data):
    """Replace a file in one step. A linked instruction file stays a link; its permissions are kept."""
    real = path.resolve()
    real.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix='.gdk-', dir=real.parent)
    try:
        with os.fdopen(handle, 'wb') as f:
            f.write(data)
        os.chmod(temporary, stat.S_IMODE(real.stat().st_mode) if real.exists() else 0o644)
        os.replace(temporary, real)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


class Installer:
    def __init__(self, home, agents, mode='symlink', dry_run=False, uninstall=False, out=print):
        self.home, self.agents, self.mode = pathlib.Path(home).expanduser().absolute(), agents, mode
        self.dry, self.uninstall, self.out, self.problems, self.changes = dry_run, uninstall, out, 0, 0

    def say(self, text):
        self.changes += 1
        self.out(('would ' if self.dry else '') + text)

    def warn(self, text):
        self.problems += 1
        self.out('left alone: ' + text)

    def folder(self, path):
        if not path.is_dir():
            self.say(f'create folder {path}')
            if not self.dry:
                path.mkdir(parents=True, exist_ok=True)

    def skill(self, source, dest):
        who = owner(dest, source.name)
        if who == 'source':
            return
        if who == 'user':
            if not self.uninstall:
                self.warn(f'{dest} is your own skill with the same name')
            return
        if who == 'edited':
            self.warn(f'{dest} was edited after it was copied; move your changes out and delete it to continue')
            return
        if self.uninstall:
            if who:
                self.say(f'remove {who} {dest}')
                if not self.dry:
                    remove(dest)
            return
        if self.mode == 'symlink':
            if who == 'link' and dest.exists() and dest.resolve() == source.resolve():
                return
            self.say(f'link {dest} -> {source}')
            if self.dry:
                return
            temporary = dest.with_name(f'.gdk-link-{source.name}')
            try:
                if temporary.is_symlink():
                    remove(temporary)
                os.symlink(source, temporary, target_is_directory=True)
            except (OSError, NotImplementedError) as error:
                self.mode = 'copy'
                self.out(f'notice: links are not allowed here ({error.__class__.__name__}), so skills are copied instead')
            else:
                if who:
                    remove(dest)
                os.replace(temporary, dest)
                return
        if who == 'copy' and digest(dest) == digest(source):
            return
        self.say(f'copy {source} to {dest}')
        if not self.dry:
            copy(source, dest)

    def pointer(self, path):
        data = path.read_bytes() if path.exists() else b''
        try:
            new = edit(data, self.uninstall)
        except ValueError as error:
            self.warn(f'{path}: {error}; fix or delete the marked block by hand')
            return
        if new == data:
            return
        has_block = START.encode() in data.replace(b'\0', b'')
        action = ('remove the block from' if self.uninstall else 'update the block in'
                  if has_block else 'add the block to' if data else 'create')
        self.say(f'{action} {path}')
        if not self.dry:
            write(path, new)

    def run(self):
        sources = sorted(p.parent for p in (REPO / 'skills').glob('*/SKILL.md'))
        if not sources:
            raise SystemExit(f'no skills found in {REPO / "skills"}')
        if not self.home.is_dir():
            raise SystemExit(f'home folder not found: {self.home}')
        done = set()
        for agent in self.agents:
            always, present, instructions = TARGETS[agent]
            for relative in always + [r for r in present if (self.home / r).is_dir()]:
                folder = self.home / relative
                if relative in done:
                    continue
                done.add(relative)
                if self.uninstall and relative == '.agents/skills' and self.shared():
                    continue
                if not self.uninstall and not self.step(self.folder, folder):
                    continue
                for source in sources:
                    self.step(self.skill, source, folder / source.name)
            if instructions:
                self.step(self.pointer, self.home / instructions)
        self.out(f"{'dry run, nothing changed: ' if self.dry else ''}{self.changes} change(s), {self.problems} left alone" if self.changes or self.problems else 'nothing to do')
        return 1 if self.problems else 0

    def shared(self):
        """~/.agents/skills serves both `agents` and `codex`. Keep it while the other one may still use it."""
        if 'agents' in self.agents:
            f = self.home / TARGETS['codex'][2]
            keep = 'codex' not in self.agents and f.is_file() and START.encode() in f.read_bytes().replace(b'\0', b'')
        else:
            keep = any(owner(p, p.name) in ('link', 'copy') for p in (self.home / '.agents/skills').glob('*'))
        if keep:
            other = 'codex' if 'agents' in self.agents else 'agents'
            self.out(f'kept {self.home / ".agents/skills"}, which `{other}` may also use; add {other} to --agents to remove it')
        return keep

    def step(self, action, *paths):
        try:
            action(*paths)
            return True
        except OSError as error:
            self.warn(f'{paths[-1]}: {error}')
            return False


def agent_list(text):
    names = [n.strip().lower() for n in text.split(',') if n.strip()]
    if not names or 'all' in names:
        return list(TARGETS)
    unknown = [n for n in names if n not in TARGETS]
    if unknown:
        raise argparse.ArgumentTypeError(f"unknown agent {', '.join(unknown)}; choose from all, {', '.join(TARGETS)}")
    return list(dict.fromkeys(names))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--agents', type=agent_list, default=list(TARGETS), help='all (default), or a comma-separated list')
    p.add_argument('--mode', choices=('symlink', 'copy'), default='symlink')
    p.add_argument('--home', type=pathlib.Path, default=None, help='use another home folder, for example for a test')
    p.add_argument('--dry-run', action='store_true', help='show what would change and change nothing')
    p.add_argument('--uninstall', action='store_true', help='remove only what this script installed')
    a = p.parse_args(argv)
    return Installer(a.home or pathlib.Path.home(), a.agents, a.mode, a.dry_run, a.uninstall).run()


if __name__ == '__main__':
    sys.exit(main())
