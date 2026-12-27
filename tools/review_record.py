"""Check review records made with harness/critic_rubrics.json. review_record.py REVIEW.json [--root DIR] [--measured REPORT.json]
REVIEW.json is a list of records, one answer each: rubric_version, item, reviewer_kind (human, vision_model, audio_model, text_model), reviewer_name, evidence_kind, evidence_path (relative to --root, default the folder of the review), evidence_sha256, answer (pass, fail, cannot_tell), observation (one sentence), date (YYYY-MM-DD).
Refused: unknown items or keys, a score of any kind, evidence that is missing, changed, outside the folder or of a kind that cannot answer the question, a reviewer who cannot take in that evidence, pass or fail without an observation.
--measured: a report of a grader ({"checks": {name: {"passed": bool}}}). What it failed stays failed next to any review.
Prints one state per question: PASS, FAIL (one fail is enough) or OPEN (no answer, or only cannot_tell). No average. Exit 0: valid and nothing failed or open; 1: valid, something failed or is open; 2: not valid.
It checks form and files. It cannot check that a reviewer really looked, or was right."""
import datetime,hashlib,json,pathlib,re,sys
R=pathlib.Path(__file__).resolve().parent.parent;KEYS={'rubric_version','item','reviewer_kind','reviewer_name','evidence_kind','evidence_path','evidence_sha256','answer','observation','date'}
def rubrics(p=R/'harness/critic_rubrics.json'):return json.loads(pathlib.Path(p).read_text(encoding='utf-8'))
def items(B):return {q['id']:q for Q in B['disciplines'].values() for q in Q}
def problems(rows,root,B=None):
 """Everything wrong with a review; an empty list means that it can be used."""
 B=B or rubrics();I=items(B);e=[];root=pathlib.Path(root).resolve();seen=set()
 if not isinstance(rows,list) or not rows:return ['a review is a non-empty list of records']
 for n,x in enumerate(rows):
  at=f'record {n}'
  if not isinstance(x,dict):e.append(at+' is not an object');continue
  if set(x)-KEYS:e.append(f"{at}: unknown keys {sorted(map(str,set(x)-KEYS))}; there is no overall score")
  if KEYS-set(x):e.append(f'{at} lacks {sorted(KEYS-set(x))}');continue
  if not all(isinstance(v,str) for v in x.values()):e.append(at+': every value is text');continue
  q=I.get(x['item'])
  if x['rubric_version']!=B['schema_version']:e.append(f"{at}: made with rubric {x['rubric_version']!r}, this is {B['schema_version']}")
  if not q:e.append(f"{at}: unknown item {x['item']!r}");continue
  if x['answer'] not in q['scale']:e.append(f"{at}: answer {x['answer']!r} is not one of {', '.join(q['scale'])}")
  if x['evidence_kind'] not in q['evidence']:e.append(f"{at}: {x['evidence_kind']!r} cannot answer {q['id']}; it needs {' or '.join(q['evidence'])}")
  k=B['reviewer_kinds'].get(x['reviewer_kind'])
  if k is None:e.append(f"{at}: unknown reviewer kind {x['reviewer_kind']!r}")
  elif '*' not in k and x['evidence_kind'] not in k:e.append(f"{at}: a {x['reviewer_kind']} cannot take in {x['evidence_kind']}")
  if not x['reviewer_name'].strip():e.append(at+': who reviewed?')
  o=x['observation'].strip()
  if x['answer']!='cannot_tell' and len(o.split())<4:e.append(at+': pass or fail needs a sentence about what was seen or heard')
  if len(o)>400 or '\n' in o:e.append(at+': one sentence, at most 400 characters')
  if re.search(r'\b\d+(\.\d+)?\s*(/|out of)\s*(5|10|100)\b',o):e.append(at+': no scores in the observation')
  try:
   if not re.fullmatch(r'\d{4}-\d\d-\d\d',x['date']):raise ValueError
   datetime.date.fromisoformat(x['date'])
  except ValueError:e.append(f"{at}: date {x['date']!r} is not YYYY-MM-DD")
  try:
   f=(root/x['evidence_path']).resolve()
   if not f.is_relative_to(root):e.append(at+': the evidence lies outside the folder')
   elif not f.is_file():e.append(f"{at}: evidence {x['evidence_path']} is missing")
   elif hashlib.sha256(f.read_bytes()).hexdigest()!=x['evidence_sha256'].lower():e.append(f"{at}: evidence {x['evidence_path']} changed since the review")
  except (ValueError,OSError):e.append(at+': the evidence path cannot be read')
  who=(x['item'],x['reviewer_kind'],x['reviewer_name'],x['evidence_sha256'])
  if who in seen:e.append(at+': the same reviewer answers the same question twice')
  seen.add(who)
 return e
def states(rows,B=None,measured=None):
 """One state per question that was asked, and one per measured check. Only for reviews without problems."""
 A={}
 for x in rows:A.setdefault(x['item'],set()).add(x['answer'])
 out={i:'FAIL' if 'fail' in a else 'PASS' if 'pass' in a else 'OPEN' for i,a in A.items()}
 for c,v in ((measured or {}).get('checks') or {}).items():out['measured.'+c]='PASS' if v.get('passed') is True else 'FAIL'
 return out
def main(a):
 opt=lambda k:a[a.index(k)+1] if k in a else None
 if not a or a[0].startswith('--'):print(__doc__);return 2
 try:p=pathlib.Path(a[0]);rows=json.loads(p.read_text(encoding='utf-8'));m=json.loads(pathlib.Path(opt('--measured')).read_text(encoding='utf-8')) if opt('--measured') else None
 except (OSError,ValueError) as x:print('NOT VALID',x);return 2
 e=problems(rows,opt('--root') or p.parent)
 if e:print(*('NOT VALID '+x for x in e),sep='\n');return 2
 S=states(rows,measured=m);print(*(f'{v} {k}' for k,v in S.items()),sep='\n');return int(any(v!='PASS' for v in S.values()))
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
