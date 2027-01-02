"""Keeps the repository tidy: no dead links between guides, and no new folder that the README does not explain."""
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
# Made when the skill package is built (tools/package_skills.py), so they are not in the folder.
PACKAGED = ('references/training-plan.json', 'references/category-registry.json')


def tracked():
    return [n for n in subprocess.check_output(['git', 'ls-files'], cwd=ROOT, encoding='utf8').splitlines()
            if (ROOT/n).exists()]


def anchors(text):
    return {re.sub(r'[^\w\- ]', '', re.sub(r'[`*]', '', h).strip().lower()).replace(' ', '-')
            for h in re.findall(r'(?m)^#+ (.+)$', text)}


def dead_links(name, text, root=ROOT):
    bad = []
    for link in re.findall(r'\]\(([^)\s]+)\)', text):
        if re.match(r'[a-z]+:', link) or link in PACKAGED:
            continue
        path, _, anchor = link.partition('#')
        target = (root/name).parent/path if path else root/name
        if not target.exists():
            bad.append(f'{name}: {link}')
        elif anchor and target.suffix == '.md' and anchor not in anchors(target.read_text(encoding='utf8')):
            bad.append(f'{name}: {link}')
    return bad


class Tidy(unittest.TestCase):
    def test_links_between_guides_work(self):
        bad = [b for n in tracked() if n.endswith('.md') for b in dead_links(n, (ROOT/n).read_text(encoding='utf8'))]
        self.assertEqual(bad, [])

    def test_a_dead_link_is_found(self):
        self.assertEqual(len(dead_links('README.md', '[a](docs/NOT_HERE.md) [b](COMMANDS.md#not-a-heading) [c](COMMANDS.md)')), 2)

    def test_every_folder_is_explained(self):
        folders = {n.split('/')[0] for n in tracked() if '/' in n and not n.startswith('.')}
        table = (ROOT/'README.md').read_text(encoding='utf8').split('## What is where')[1].split('\n## ')[0]
        self.assertEqual(sorted(folders-set(re.findall(r'`([\w-]+)/`', table))), [], 'put it in an existing folder, or add it to the table')
        self.assertEqual([f for f in re.findall(r'(?m)^\| `([\w-]+)/`', table) if not (ROOT/f).is_dir()], [])


if __name__ == '__main__':
    unittest.main()
