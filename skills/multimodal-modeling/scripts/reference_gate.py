"""Check declared reference counts; not a rights or experiment verification tool.
Input {wave:1, references:[{id,source_family,specialty,url,inspection,provenance,new_this_wave}]}
Repeat across specialties may be relevant but count global IDs separately.
"""
import argparse,collections,json,pathlib
def load_plan():
 here=pathlib.Path(__file__).resolve().parent.parent
 local=here/'references/training-plan.json'
 target=local if local.is_file() else here.parent.parent/'research/multimodal-training-plan.json'
 return json.loads(target.read_text(encoding='utf-8'))
def gate(plan,ledger):
 wave=ledger['wave']
 if isinstance(wave,bool) or not isinstance(wave,int) or wave<1:raise ValueError('wave must be positive integer')
 cats=set(plan['specialties']); q=plan['new_references_per_specialty_per_initial_wave'] if wave<=plan['initial_reference_waves'] else plan['new_references_per_specialty_per_later_wave']
 seen=set();families=set();global_ids=set();counts=collections.Counter()
 for r in ledger['references']:
  cat=r.get('specialty');rid=r.get('id');fam=r.get('source_family')
  if cat not in cats or not rid or not fam or not r.get('url') or not r.get('provenance') or r.get('new_this_wave') is not True:continue
  if r.get('inspection') not in ('reviewed','downloaded_verified','training_approved'):continue
  if (cat,rid) in seen or (cat,fam) in families:continue
  seen.add((cat,rid));families.add((cat,fam));global_ids.add(rid);counts[cat]+=1
 remaining={k:max(0,q-counts[k]) for k in sorted(cats)}
 return {'wave':wave,'required_per_specialty':q,'inspected_assignments':sum(counts.values()),'unique_global_reference_ids':len(global_ids),'counts':dict(counts),'remaining':remaining,'declared_reference_gate_met':not any(remaining.values()),'training_authorized':False,'warning':'Separate independent training-data rights, holdouts, quality and compute gates required; a ledger count does not authorize training.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('ledger',type=pathlib.Path);a=p.parse_args();print(json.dumps(gate(load_plan(),json.loads(a.ledger.read_text(encoding='utf-8'))),indent=2))
