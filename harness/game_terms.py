#!/usr/bin/env python3
"""The few game development terms that fit a request, each with its usual fault and the check for it (docs/terms).
Usage: game_terms.py "a campfire at night" [-n 5]      context.py prints the best two or three in every briefing."""
import collections,math,pathlib,re,sys
ROOT=pathlib.Path(__file__).resolve().parents[1];SHEETS=('light','surfaces','world','picture','motion','speed')
STOP=set('a an the of to in on for and or is it its my i with when that this be are so from at by as into than then not no one each every all any more most up out can use used using make making made build create add fix new game good better look work thing part want need like please me we our your you too just real check show same only without feel clip clips bar second write look better nice fix thing fake closer'.split())
# Everyday words, and the words the sheets use for the same thing.
MEANS={'sunset':'sun sky time day warm','sunrise':'sun sky time day warm','dusk':'sun time day','dawn':'sun time day','night':'moon exposure','noon':'sun time day','campfire':'flame fire emissive practical cause','fire':'flame emissive','torch':'flame emissive lamp','lantern':'lamp emissive','candle':'flame lamp emissive','rain':'wet weather puddle','storm':'weather wind rain','heavy':'hit stop hold','heavier':'hit stop hold','echo':'reverb','angry':'facial expression','scared':'facial expression','sad':'facial expression','smile':'facial expression','pop':'lod','popping':'lod','shore':'shoreline foam','metal':'metallic roughness','glow':'emissive','lava':'emissive','rusty':'rust wear edge','lip':'facial','mirror':'planar reflection','fps':'frame budget','cloak':'cloth','unloaded':'load cell world partition','teleport':'load','freeze':'hitch state','sword':'weapon trail hit','punch':'hit impact','attack':'hit anticipation','jump':'anticipation landing','walk':'foot gait','run':'gait','skin':'subsurface','hair':'strand','shirt':'cloth','skirt':'cloth','clothes':'cloth','dress':'cloth','cape':'cloth','lag':'frame budget','slow':'frame budget','stutter':'hitch frame','forest':'foliage tree','river':'water','lake':'water','sea':'ocean water','explosion':'debris shake particle','dark':'exposure','bright':'exposure','face':'facial expression','crack':'fracture'}
def words(text):
 out=[]
 for w in re.findall(r'[a-z0-9]+',text.lower()):
  if w in STOP or len(w)<2:continue
  for e in ('ing','ies','es','ed','s'):
   if w.endswith(e) and len(w)-len(e)>=3 and not w.endswith('ss'):w=w[:-len(e)]+('y' if e=='ies' else '');break
  out.append(w[:-1] if len(w)>3 and w[-1]=='e' else w)
 return out
def rows():
 found=[]
 for sheet in SHEETS:
  part=''
  for line in (ROOT/'docs/terms'/f'{sheet}.md').read_text(encoding='utf-8').splitlines():
   if line.startswith('## '):part=line[3:]
   cell=[c.strip() for c in line.strip().strip('|').split('|')]
   if len(cell)==4 and cell[0]!='Terms' and not set(cell[0])<=set('-: '):found.append(dict(sheet=sheet,part=part,terms=cell[0],use=cell[1],fault=cell[2].split('Check:')[0].strip(),check=cell[2].split('Check:')[-1].strip(),studio=cell[3]))
 return found
def names(row):
 """Every way the row names its terms, as word sets: 'Foot IK / Foot Placement' is two, 'IK (Inverse Kinematics)' is two."""
 return {n for t in row['terms'].split(';') for p in [t,*re.split(r'\s/\s|[()]',t)] if (n:=frozenset(words(p)))}
HEARD=set(words('sound audio voice hear heard music muffle echo loud quiet footstep noise reverb'))
NOT=re.compile(r"\b(?:don'?t|do not|never|without|avoid)\b(?:\s+(?:add|use|want|put|any|the|a))*\s+[^.,;:!?]*?(?=\band\b|\bbut\b|[.,;:!?]|$)",re.I)
def find(request,n=2):
 """Rows the request is about, best first. Two at most, a third only when it fits as well; none when nothing really fits."""
 table=rows();named=[names(r) for r in table];name=[set().union(*k) for k in named];rest=[set(words(r['use']+' '+r['fault'])) for r in table]
 common=collections.Counter(w for a,b in zip(name,rest) for w in a|b);idf=lambda w:math.log(1+len(table)/(1+common[w]))
 said=set(words(NOT.sub(' ',request)));meant={v for w,t in MEANS.items() if set(words(w))&said for v in words(t)}-said
 whole={t for k in named for t in k if t<=said};whole={t for t in whole if not any(t<o for o in whole)} # the longest name wins: memory streaming, not streaming
 if len(said)==1 and not meant and not any(t==said for t in whole) or len(said)==1 and sum(said<=k for k in name)>1:return [] # one word that several rows share
 taken={w for t in whole if len(t)>1 for w in t};heard=bool(said&HEARD)
 def score(i):
  own={w for t in named[i] if t in whole for w in t};v=0
  for group,k in ((said,1),(meant,.6)):
   for w in group:
    hit=(3 if w in name[i] else 0)+(1.5 if w in rest[i] else 0)
    v+=idf(w)*hit*k*(.2 if w in taken and w not in own and w in name[i] else 1)
  if own:v*=1.5+.25*len(own)
  return v*(.3 if heard!=(table[i]['part']=='Sound') and (heard or not own) else 1)
 best=sorted(((score(i),-i) for i in range(len(table))),reverse=True);top=best[0][0]
 def touches(i):return len((said|meant)&(name[i]|rest[i]))>1 or any(w in name[i] and sum(w in k for k in name)<=3 for w in said|meant) or any(t in whole for t in named[i]) # one shared everyday word is not a match
 def called(i):
  r=table[i];return dict(r,called=max((t.strip() for t in r['terms'].split(';')),key=lambda t:(any(frozenset(words(p)) in whole for p in [t,*re.split(r'\s/\s|[()]',t)]),sum(idf(w)*(1 if w in said else .6) for w in set(words(t))&(said|meant)))))
 good=[(s,-i) for s,i in best if s>=6 and touches(-i)];return [called(i) for k,(s,i) in enumerate(good[:n+1]) if s>=(.55 if k<2 else .8)*top]
def lines(request,n=2,most=150,covered=()):
 """Short lines for the briefing. covered: titles of verified concepts already in it; a term they name is left out, because the concept wins."""
 cut=lambda t,k:t if len(t)<=k else t[:k].rsplit(' ',1)[0]+'…';known=[set(words(t)) for t in covered]
 found=[r for r in find(request,n) if not any(k and k<=set(words(r['called'])) for k in known)];return ['## Game dev terms (not tested here: verified concepts and exams win; more: harness/game_terms.py "words")']+[f"- {cut(r['called'],44)} [{r['sheet']}]: {cut(r['fault'],80)} Check: {cut(r['check'],most-80)}" for r in found] if found else []
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('request');p.add_argument('-n',type=int,default=5);a=p.parse_args();sys.stdout.reconfigure(encoding='utf-8',errors='replace')
 for r in find(a.request,a.n):print(f"{r['terms']} [docs/terms/{r['sheet']}.md]\n  For: {r['use']}\n  Goes wrong, and the check: {r['fault']} Check: {r['check']}\n  Studio: {r['studio']}")
