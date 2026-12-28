"""Collect scoped lessons privately. Only explicit curator review can publish a rule."""
import argparse
from harness import studio as s


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--promote',metavar='ID')
    parser.add_argument('--rule',help='reviewed, reusable wording')
    parser.add_argument('--suite',help='tests.test_module.TestClass with test_golden and test_broken_twin')
    args = parser.parse_args()
    if any(vars(args).values()) and not all(vars(args).values()):
        parser.error('supply --promote, --rule and --suite together')
    pending = s.harvest()
    if args.promote:
        if not s.git(s.ROOT,'branch','--show-current').startswith('curator/'):
            parser.error('start a curator branch through harness/sync.py first')
        s.promote(pending,args.promote,args.rule,args.suite)
        pending = s.harvest()
    print(len(pending),'pending in HARVEST_QUEUE.md')


if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError) as exc:
        raise SystemExit('BLOCKED '+str(exc))
