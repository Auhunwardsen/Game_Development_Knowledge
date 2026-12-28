"""Check a visual review package against a human-authored approval record."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'harness'))
from approval_state import inactive


def review(images, assets, record, expected=9):
    from PIL import Image
    result = dict(artifacts_generated=False, visual_approved=False)
    if expected < 1 or len(images) != expected or len({p.resolve() for p in images}) != expected:
        return result
    digest = hashlib.sha256()
    try:
        for path in images:
            with Image.open(path) as image:
                image.load()
        result['artifacts_generated'] = True
        for path in [*images, *assets]:
            if not path.stat().st_size:
                return result
            with path.open('rb') as stream:
                digest.update(hashlib.file_digest(stream,'sha256').digest())
        result['asset_hash'] = digest.hexdigest()
        row = json.loads(record.read_text(encoding='utf-8-sig'))
        result['visual_approved'] = (
            isinstance(row,dict) and row.get('status') == 'approved'
            and row.get('human') is True and isinstance(row.get('reviewer'),str)
            and bool(row['reviewer'].strip()) and not inactive(row) and row.get('asset_hash') == result['asset_hash'])
    except (OSError,ValueError):
        return result
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--approval',type=Path,required=True)
    parser.add_argument('--asset',type=Path,action='append',default=[])
    parser.add_argument('--expected',type=int,default=9)
    parser.add_argument('images',type=Path,nargs='+')
    args = parser.parse_args()
    result = review(args.images,args.asset,args.approval,args.expected)
    print(json.dumps(result))
    print('PASS' if result['visual_approved'] else 'REVIEW REQUIRED' if 'asset_hash' in result else 'FAIL')
    raise SystemExit(0 if result['visual_approved'] else 1)
