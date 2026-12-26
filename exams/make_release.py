"""Build the release exam: one shippable content pack (.zip) from a random brief, and its broken twins. Usage: make_release.py OUT SEED"""
import hashlib,io,json,pathlib,sys,zipfile
import numpy as np
NAMES='crate lantern gate barrel banner bench rope anvil shelf statue'.split();LANG=['en','de','fr','es','ja','pl']
TEXT=[('hud_ammo',{'en':'{count} left','de':'{count} übrig','fr':'{count} restants','es':'Quedan {count}','ja':'残り{count}','pl':'Zostało {count}'}),('door_open',{'en':'Open the gate','de':'Tor öffnen','fr':'Ouvrir la porte','es':'Abrir la puerta','ja':'門を開ける','pl':'Otwórz bramę'}),('quest_find',{'en':'Bring {item} to {name}','de':'Bring {name} {item}','fr':'Apporte {item} à {name}','es':'Lleva {item} a {name}','ja':'{name}に{item}を渡す','pl':'Zanieś {item}: {name}'}),('menu_quit',{'en':'Quit','de':'Beenden','fr':'Quitter','es':'Salir','ja':'終了','pl':'Wyjdź'})]
def png(r,n,m):
 from PIL import Image
 o=io.BytesIO();Image.fromarray(r.integers(0,256,(m,n,3),np.uint8)).save(o,'PNG');return o.getvalue()
def wav(r):
 from scipy.io import wavfile
 o=io.BytesIO();wavfile.write(o,48000,(r.normal(size=2400)*3000).astype(np.int16));return o.getvalue()
def pack(r,b,F=None):
 """Everything is generated from sources in a fixed order; the list of contents is written last, from the bytes that really go in."""
 f={};credit=['file,author,license']
 for i,n in enumerate(b['props']):
  s=int(r.choice([64,128,256]));t=f'textures/T_{n}_BC.png';f[t]=png(r,s+(3 if F=='odd_texture_size' and i==0 else 0),s);f[f'textures/T_{n}_N.png']=png(r,s,s);f[f'audio/A_{n}_use.wav']=wav(r)
  if n in b['outside_assets']:credit+=[f'{t},Example Author {i},CC-BY-4.0']
 if F=='credit_missing':credit.pop()
 L=b['languages'];rows=['key,'+','.join(L)]
 for i,(k,v) in enumerate(TEXT):
  c=[v[l] for l in L]
  if F=='translation_missing' and i==1:c[-1]=''
  if F=='placeholder_lost' and i==0:c[-1]=c[-1].replace('{count}','{anzahl}')
  rows.append(k+','+','.join(c))
 f['text/strings.csv']='\n'.join(rows).encode();f['text/credits.csv']='\n'.join(credit).encode();f['config/game.json']=json.dumps(dict(start_map='maps/start',log_path='/home/builder/game/logs' if F=='private_path' else 'user://logs'),sort_keys=True).encode()
 if F=='bad_name':k=sorted(f)[0];f['audio/final sound NEW(2).wav']=f.pop(k)
 if F=='source_left_in':f['textures/T_crate_BC.psd']=b'8BPS'+bytes(60)
 M=dict(version=b['version'],commit=b['commit'],files={k:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest()) for k,v in sorted(f.items())})
 if F=='no_commit':M.pop('commit')
 if F=='list_made_too_early':k=sorted(f)[-1];f[k]=f[k]+b'\n'
 f['manifest.json']=json.dumps(M,sort_keys=True,indent=1).encode();o=io.BytesIO()
 with zipfile.ZipFile(o,'w',zipfile.ZIP_DEFLATED) as z:
  for i,k in enumerate(sorted(f)):
   e=zipfile.ZipInfo(k,(1980,1,1,0,0,0) if F!='build_time_inside' else (2026,12,25,10,i%60,0));e.compress_type=zipfile.ZIP_DEFLATED;e.external_attr=0o644<<16;z.writestr(e,f[k])
 return o.getvalue()
MAKE=dict(pack=pack)
def main(O,seed):
 import grade_release as G
 O.mkdir(parents=True,exist_ok=True);r=np.random.default_rng([seed,11]);P=[str(x) for x in r.choice(NAMES,int(r.integers(3,6)),False)]
 B=dict(pack=dict(version='.'.join(str(int(x)) for x in r.integers(0,9,3)),commit=hashlib.sha256(str(seed).encode()).hexdigest()[:12],props=P,outside_assets=P[:int(r.integers(1,3))],languages=['en']+[str(x) for x in r.choice(LANG[1:],int(r.integers(2,5)),False)],largest_texture=256))
 (O/'release.json').write_text(json.dumps(B,indent=1))
 for F in (None,*G.FAULTS['pack']):(O/('pack'+('--'+F if F else '')+'.zip')).write_bytes(pack(np.random.default_rng([seed,12]),B['pack'],F))
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(pathlib.Path(sys.argv[1]),int(sys.argv[2]))
