"""Evaluate declared wave ledger (not an independent artifact or rights audit).
Manifest schema: {wave:1, assets:[{id,sha256,category,exported,validated,
training_approved,rights_cleared,evidence}], references:[{id,new_this_wave,url}]}
Callers must verify artifacts, dedupe against prior waves, and review evidence.
"""
import argparse,collections,json,pathlib,re
def load_registry():
    here=pathlib.Path(__file__).resolve().parent.parent
    local=here/'references/category-registry.json'
    target=local if local.is_file() else here.parent.parent/'research/category-registry.json'
    return json.loads(target.read_text(encoding='utf-8'))
def gate(reg,manifest):
    wave=manifest['wave']
    if isinstance(wave,bool) or not isinstance(wave,int) or wave<1:raise ValueError('positive integer wave required')
    cats={x['id'] for x in reg['categories']}
    q=reg['first_three_wave_items_per_category'] if wave<=3 else reg['subsequent_wave_items_per_category']
    assets=manifest['assets'];counts=collections.Counter(); ids=set();hashes=set();duplicates=0
    for a in assets:
        if not all(a.get(k) is True for k in ('exported','validated','training_approved','rights_cleared')):continue
        if a.get('category') not in cats or not a.get('id') or not a.get('evidence') or not re.fullmatch(r'[0-9a-f]{64}',a.get('sha256','')):continue
        if a['id'] in ids or a['sha256'] in hashes:duplicates+=1;continue
        ids.add(a['id']);hashes.add(a['sha256']);counts[a['category']]+=1
    refs={r['id'] for r in manifest['references'] if r.get('id') and r.get('url') and r.get('new_this_wave') is True}
    missing={k:max(0,q-counts[k]) for k in sorted(cats)}
    need_refs=max(0,reg['new_references_per_wave']-len(refs))
    return dict(wave=wave,category_count=len(cats),items_per_category=q,requested_independent_experiments=len(cats)*reg['requested_independent_experiments_per_category'],approved_by_category=dict(counts),remaining=missing,unique_new_reference_records=len(refs),remaining_references=need_refs,duplicate_approved_assets=duplicates,ledger_gate_pass=not any(missing.values()) and need_refs==0,warning='Declared ledger gate only; independent source, quality and domain-specific evaluation review required before training.')
def main():
    p=argparse.ArgumentParser();p.add_argument('manifest',type=pathlib.Path);args=p.parse_args()
    print(json.dumps(gate(load_registry(),json.loads(args.manifest.read_text(encoding='utf-8'))),indent=2))
if __name__=='__main__':main()
