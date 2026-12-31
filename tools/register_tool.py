"""Register a tool from one JSON object, for example register_tool.py '{"id": ...}'."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'harness'))
import tool_registry as registry


def register(item):
    rows = registry.validate([*registry.read(), item])
    if 'skill_path' in item:
        registry.skill(item)
    temp = registry.FILE.with_suffix('.json.tmp')
    with temp.open('x', encoding='utf8', newline='\n') as out:
        out.write(json.dumps(rows, ensure_ascii=False, indent=2) + '\n')
    temp.replace(registry.FILE)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('entry', type=json.loads)
    try:
        register(parser.parse_args().entry)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
