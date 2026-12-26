"""Grade a finished content pack from the .zip alone. Returns (check, value, limit, passed)."""
import csv,hashlib,io,json,re,zipfile
FAULTS=dict(pack=dict(bad_name='names_follow_the_rules',list_made_too_early='list_matches_contents',no_commit='version_and_commit_inside',source_left_in='nothing_left_over',build_time_inside='same_order_and_time_every_build',translation_missing='every_text_in_every_language',placeholder_lost='placeholders_survive_translation',odd_texture_size='texture_sizes_fit_the_gpu',credit_missing='outside_assets_are_credited',private_path='no_private_paths'))
RULE=dict(textures=r'T_[a-z0-9]+_(BC|N|ORM)\.png',audio=r'A_[a-z0-9]+(_[a-z0-9]+)*\.wav',text=r'[a-z_]+\.csv',config=r'[a-z_]+\.json')
def pack(p,b):
 z=zipfile.ZipFile(p);I=z.infolist();f={i.filename:z.read(i) for i in I};M=json.loads(f['manifest.json']);c={k:v for k,v in f.items() if k!='manifest.json'};R=[]
 a=lambda n,v,l,ok:R.append((n,v,l,bool(ok)))
 known=[k for k in c if k.rsplit('.',1)[-1] in ('png','wav','csv','json')];bad=[k for k in known if '/' not in k or not re.fullmatch(RULE.get(k.split('/')[0],'$^'),k.split('/',1)[1])];a('names_follow_the_rules',bad,'none',not bad)
 L=M.get('files',{});w=[k for k in set(L)|set(c) if k not in L or k not in c or L[k]['bytes']!=len(c[k]) or L[k]['sha256']!=hashlib.sha256(c[k]).hexdigest()];a('list_matches_contents',w,'none',not w)
 a('version_and_commit_inside',[M.get('version'),M.get('commit')],[b['version'],b['commit']],[M.get('version'),M.get('commit')]==[b['version'],b['commit']])
 x=[k for k in c if k not in known];a('nothing_left_over',x,'none',not x)
 a('same_order_and_time_every_build',len({i.date_time for i in I}),'one fixed time, sorted names',len({i.date_time for i in I})==1 and [i.filename for i in I]==sorted(f))
 T=list(csv.DictReader(io.StringIO(f['text/strings.csv'].decode())));e=[(t['key'],l) for t in T for l in b['languages'] if not (t.get(l) or '').strip()];a('every_text_in_every_language',e,'none',T and not e)
 h=lambda s:sorted(re.findall(r'\{\w+\}',s or ''));q=[(t['key'],l) for t in T for l in b['languages'] if t.get(l) and h(t[l])!=h(t['en'])];a('placeholders_survive_translation',q,'none',T and not q)
 S={k:(int.from_bytes(v[16:20],'big'),int.from_bytes(v[20:24],'big')) for k,v in c.items() if k.endswith('.png')};o=[k for k,s in S.items() if any(n&(n-1) or n>b['largest_texture'] for n in s)];a('texture_sizes_fit_the_gpu',o,f"powers of two up to {b['largest_texture']}",S and not o)
 C={t['file'] for t in csv.DictReader(io.StringIO(f['text/credits.csv'].decode())) if t.get('author') and t.get('license')};m=[n for n in b['outside_assets'] if f'textures/T_{n}_BC.png' not in C];a('outside_assets_are_credited',m,'none',not m)
 v=[k for k,d in f.items() if k.endswith(('.json','.csv')) and re.search(rb'/home/|/Users/|[A-Z]:\\\\|(api|secret)_?key',d)];a('no_private_paths',v,'none',not v)
 return R
GRADE=dict(pack=pack)
