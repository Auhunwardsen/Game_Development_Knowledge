"""Validate known local files and claims; not visual, legal or game-engine acceptance."""
import csv,json,hashlib,pathlib
R=pathlib.Path(__file__).resolve().parent.parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit():
 errors=[]
 def assert_(ok,msg):
  if not ok:errors.append(msg)
 reg=json.loads((R/'research/category-registry.json').read_text());cats={x['id'] for x in reg['categories']}
 index=json.loads((R/'research/domain-index.json').read_text())
 assert_(len(cats)==len(reg['categories']),'duplicate category IDs')
 assert_(cats=={x['id'] for x in index},'registry/index mismatch')
 for x in index:assert_((R/x['path']).is_file(),'missing domain: '+x['id'])
 for p in R.rglob('*.json'):
  if '.git' in p.parts:continue
  try:json.loads(p.read_text())
  except Exception as e:errors.append(str(p)+': '+str(e))
 p=R/'assets/batches/human-0001';m=json.loads((p/'batch-manifest.json').read_text());ids=set();hashes=set()
 for a in m['clips']:
  f=p/a['file'];assert_(f.is_file() and digest(f)==a['sha256'],'clip checksum '+a['id'])
  assert_(a['id'] not in ids and a['sha256'] not in hashes,'duplicate asset '+a['id']);ids.add(a['id']);hashes.add(a['sha256'])
 assert_(len(ids)==m['counts']['exported'],'exported count mismatch')
 assert_(sum(x['training_approved'] for x in m['clips'])==m['counts']['training_approved'],'approval count mismatch')
 d=R/'training/human-motion/references';s=json.loads((d/'catalog-summary.json').read_text());f=d/'humanml3d-index.csv'
 with f.open() as fp:rows=list(csv.DictReader(fp))
 assert_(len(rows)==s['entries'] and len({x['new_name'] for x in rows})==s['unique_clip_ids'],'catalog count mismatch')
 assert_(digest(f)==s['sha256'],'catalog checksum mismatch')
 report=json.loads((R/'training/human-motion/evaluation/training-report.json').read_text())
 assert_(report['fine_tuning_updates']==1000000 and report['post_tuning_updates']==10000,'historical update count mismatch')
 return dict(category_count=len(cats),indexed_motion_metadata_records=len(rows),known_batch_exported=len(ids),known_batch_training_approved=m['counts']['training_approved'],historical_optimizer_updates=report['fine_tuning_updates'],historical_post_updates=report['post_tuning_updates'],errors=errors,scope='local structural checks; not independent rights, quality, or engine validation')
if __name__=='__main__':
 result=audit();print(json.dumps(result,indent=2));raise SystemExit(bool(result['errors']))
