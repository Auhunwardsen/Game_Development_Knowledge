#!/usr/bin/env python3
"""Did the last approved commit really reach main? Read-only. Run it after a merge; stacked pull requests and late pushes have been missed before.
Usage: merge_check.py COMMIT [--into origin/main]     exit 0: in, 1: not proven, 2: unknown commit. Fetch first."""
import argparse,pathlib,subprocess,sys

def git(root,*a):
 r=subprocess.run(['git','-C',str(root),*a],capture_output=True,text=True,encoding='utf-8');return r.returncode,r.stdout.strip()
def check(root,commit,into='origin/main'):
 """('in'|'same content'|'missing'|'unknown', files that differ)"""
 if any(git(root,'rev-parse','--verify','--quiet',c+'^{commit}')[0] for c in(commit,into)):return 'unknown',[]
 if not git(root,'merge-base','--is-ancestor',commit,into)[0]:return 'in',[]
 code,base=git(root,'merge-base',commit,into)
 if code:return 'missing',[]
 files=[f for f in git(root,'diff','--name-only','--no-renames','-z',base,commit)[1].split('\0') if f] # a squash merge has another commit ID, so its files are compared
 off=[f for f in files if git(root,'rev-parse','--verify','--quiet',f'{commit}:{f}')!=git(root,'rev-parse','--verify','--quiet',f'{into}:{f}')]
 return ('missing',off) if off or not files else ('same content',[])
def main(argv=None):
 a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);a.add_argument('commit');a.add_argument('--into',default='origin/main');a.add_argument('--root',type=pathlib.Path,default=pathlib.Path(__file__).resolve().parents[1]);x=a.parse_args(argv);state,off=check(x.root,x.commit,x.into)
 if state=='unknown':print(f'UNKNOWN {x.commit} or {x.into} is not here. Fetch first.');return 2
 if state=='missing':print(f'NOT PROVEN {x.commit} is not in {x.into}. Files that differ, or that later work changed: {", ".join(off[:10]) or "no shared history"}');return 1
 print(f'PASS {x.commit} is in {x.into}'+(' by content (squash merge)' if state!='in' else ''));return 0
if __name__=='__main__':sys.exit(main())
