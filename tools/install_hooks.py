"""Install a repository-local post-commit hook without changing global settings."""
import argparse
from pathlib import Path
import shlex
import subprocess
import sys

HOOK = Path(__file__).resolve().parents[1] / 'harness/milestone_hook.py'
MARK = b'# game-knowledge milestone v1'


def install(project, profile=None):
    project = Path(project).resolve()
    def git(*args):
        return subprocess.check_output(['git', '-C', str(project), *args], text=True, encoding='utf-8', errors='replace').strip()
    if Path(git('rev-parse', '--show-toplevel')).resolve() != project:
        raise ValueError('target must be the repository root')
    dest = Path(git('rev-parse', '--path-format=absolute', '--git-path', 'hooks/post-commit'))
    common = Path(git('rev-parse', '--path-format=absolute', '--git-common-dir')).resolve()
    if dest.is_symlink() or not dest.resolve().is_relative_to(common):
        raise ValueError('shared or redirected hooks path, refusing to affect other repositories')
    if profile:
        import re
        if not re.fullmatch(r'[a-zA-Z0-9_-]+', profile) or not (HOOK.parent/'profiles'/(profile+'.json')).is_file():
            raise ValueError('unknown profile')
        git('config','--local','gameknowledge.profile',profile)
    dest.parent.mkdir(parents=True, exist_ok=True)
    old = dest.read_bytes() if dest.exists() else b''
    suffix = b''
    original = dest.with_name('post-commit.before-game-knowledge')
    prefix = b'#!/bin/sh\n'
    backup_call = b'"$(dirname "$0")/post-commit.before-game-knowledge" "$@"\n'
    if MARK in old:
        prefix, _, section = old.partition(MARK+b'\n')
        invocation, _, suffix = section.partition(b'\n')
        if not prefix or b'milestone_hook.py' not in invocation or MARK in suffix:
            raise ValueError('unexpected managed hook format, preserving existing hook')
        # Migrate the old generated absolute backup call, leaving user lines intact.
        if original.exists():
            lines = prefix.splitlines(keepends=True)
            for index,line in enumerate(lines):
                if b'/post-commit.before-game-knowledge' in line and line.strip().endswith(b' "$@"'):
                    lines[index] = backup_call
            prefix = b''.join(lines)
    elif old:
        # An early exit or non-shell interpreter must not swallow the new hook.
        if old.startswith((b'#!/bin/sh\n', b'#!/bin/bash\n')) and b'exit' not in old and b'exec ' not in old:
            prefix = old + b'\n'
        else:
            with original.open('xb') as out:
                out.write(old)
            original.chmod(0o755)
            prefix += backup_call
    args = [Path(sys.executable).as_posix(), '-B', HOOK.as_posix(), '--project-dir', project.as_posix()]
    body = prefix + MARK + b'\n' + (shlex.join(args) + ' || :\n').encode()
    body += suffix
    if body == old:
        return dest
    temp = dest.with_suffix('.installing')
    with temp.open('xb') as out:
        out.write(body)
    temp.chmod(0o755)
    temp.replace(dest)
    return dest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir', required=True)
    parser.add_argument('--profile')
    args = parser.parse_args()
    print(install(args.project_dir, args.profile))
