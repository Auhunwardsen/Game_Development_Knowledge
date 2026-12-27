"""Scene plans that fit a hardware tier, plus broken twins, for grade_runtime_budgets.py. NumPy only. Usage: make_runtime_budgets.py OUT SEED
runtime_scene: a level with instanced groups, up to three loose copies of a mesh, streamed music, a streamed one-second stinger and prewarmed pipeline states. runtime_shared: many rows and copies share materials and meshes; added up per copy or per row they would be far over the pool, counted once they fit.
Each fault is sized from the limits of its own brief."""
import json,pathlib,sys
import numpy as np
from make_character_rig import run
def scene(b,r,F=None):
 o=b['optimization'];u=lambda a,c,n=3:round(float(r.uniform(a,c)),n);m=o['instancing_min_copies'];n=b['rows'];A=[];tex=o['texture_pool_mb'];card=o['vram_pool_mb'];dr,tri=o['draw_calls_max'],o['triangles_in_view_max']
 for i in range(n):
  few=i%2==0;c=int(r.integers(1,m)) if few else int(r.integers(m,40));A.append(dict(name=f'row_{i}',mesh=f'SM_{i}',material=f'M_{i}',copies=c,instanced=not few or bool(r.random()<.2),draws=int(r.integers(1,4)),triangles=int(tri*u(.1,.9)/n/c),texture_mb=u(.2,.9)*tex/n//.01/100,mesh_mb=u(.1,.9)*(card-tex)/n//.01/100))
 if b['shared']: # one third as many materials and meshes as rows
  k=max(2,n//3)
  for i,a in enumerate(A):
   s=i%k;a.update(material=f'M_{s}',mesh=f'SM_{i%(k+1)}',instanced=True,copies=int(r.integers(20,200)),texture_mb=round(.9*tex/k,2),mesh_mb=round(.8*(card-tex)/(k+1),2));a['triangles']=int(.9*tri/n/a['copies'])
 G=o['gpu_passes_ms'];P=[dict(name=k,ms=round(v*u(.5,1),3)) for k,v in G.items()];r.shuffle(P);far=o['stream_over_s'];S=[dict(name='MUS_Level',seconds=300,channels=2,sample_rate=48000,format='wav',streamed=True,voices=1),dict(name='AMB_Wind',seconds=60,channels=2,sample_rate=48000,format='ogg',streamed=True,voices=1),dict(name='SFX_Stinger',seconds=1,channels=1,sample_rate=48000,format='wav',streamed=True,voices=1)]+[dict(name=f'SFX_{i}',seconds=u(.1,min(far,3)),channels=int(r.integers(1,3)),sample_rate=int(r.choice([24000,48000])),format='wav',streamed=False,voices=int(r.integers(1,3))) for i in range(b['sounds'])]
 U=[f'PSO_{x}_{i}' for i,x in enumerate(r.choice(['Opaque','Masked','Glass','Skin','Foliage'],b['pso']))]
 J=dict(tier=o['tier'],assets=A,passes=P,cpu=dict(game_ms=round(o['cpu_game_ms']*u(.5,1),3),render_ms=round(o['cpu_render_ms']*u(.5,1),3)),transparent=[dict(name=f'VFX_{i}',layers=int(r.integers(1,b['vfx']['overdraw_layers_max']+1))) for i in range(int(r.integers(0,4)))],sounds=S,pso=dict(used=U,prewarmed=U[::-1]))
 a=A[int(r.integers(n))];music=S[0]
 if F=='key_misspelled':a['instansed']=a.pop('instanced') if r.random()<.5 else 1;a.setdefault('instanced',False)
 if F=='other_tier':J['tier']='high_end_pc_16gb' if o['tier']!='high_end_pc_16gb' else 'mobile_astc'
 if F=='textures_over_the_pool':a['texture_mb']=round(a['texture_mb']+tex-sum(x['texture_mb'] for x in A)+.5,2)
 if F=='meshes_over_the_card':a['mesh_mb']=round(a['mesh_mb']+card-sum(x['mesh_mb']+x['texture_mb'] for x in A)+.5,2)
 if F=='one_draw_too_many':t=A[0];t.update(copies=1,instanced=False,draws=1);t['draws']+=dr+1-sum(x['draws']*(1 if x['instanced'] else x['copies']) for x in A)
 if F=='copies_not_instanced':a=A[1];a.update(copies=m if r.random()<.5 else a['copies'],instanced=False)
 if F=='copies_split_over_two_rows':t=A[0];t.update(copies=m-1,instanced=False);A.append(dict(t,name='row_more',copies=1))
 if F=='one_triangle_too_many':t=A[0];t.update(copies=1,triangles=1);t['triangles']+=tri+1-sum(x['triangles']*x['copies'] for x in A)
 if F=='one_layer_too_many':J['transparent'].append(dict(name='VFX_Smoke',layers=b['vfx']['overdraw_layers_max']+1))
 if F=='pass_name_wrong':p=P[0];p['name']={'shadows':'shadow','base':'basepass','lighting':'lights','transparent':'transparency','post':'postfx'}[p['name']]
 if F=='passes_a_tenth_over':[p.update(ms=G[p['name']]) for p in P];P[0]['ms']=round(P[0]['ms']+o['gpu_ms']-sum(G.values())+.1,3)
 if F=='game_thread_over':J['cpu']['game_ms']=round(o['cpu_game_ms']+.1,3)
 if F=='long_music_in_memory':music['streamed']=False
 if F=='ambience_60_s_in_memory':S[1].update(streamed=False,channels=1,sample_rate=24000)
 if F=='many_short_sounds':S+=[dict(name=f'VO_{i}',seconds=far,channels=2,sample_rate=48000,format='ogg',streamed=False,voices=1) for i in range(int(o['decompressed_audio_mb_max']*(1<<20)/(far*192000))+1)]
 if F=='one_voice_too_many':S[-1]['voices']+=o['voices_max']+1-sum(x['voices'] for x in S)
 if F=='prewarm_missing':J['pso']['prewarmed'].pop(int(r.integers(len(U))))
 if F=='prewarm_typo':q=J['pso']['prewarmed'];i=int(r.integers(len(q)));q[i]=q[i].replace('PSO','PS0')
 if F=='one_material_two_sizes':k=next(x for x in A[1:] if x['material']==A[0]['material']);k['texture_mb']=round(k['texture_mb']*.5,2)
 if F=='a_shared_set_too_many':A.append(dict(A[0],name='row_more',material='M_Other',texture_mb=round(.2*tex,2)))
 return J
def write(path,b,r,F=None):pathlib.Path(path).write_text(json.dumps(scene(b,r,F),indent=1))
MAKE=dict(runtime_scene=write,runtime_shared=write)
# frame, game, render, gpu; passes; pools; draws, triangles, audio MB, voices
TIER=dict(handheld_60fps=((60,16.667,10,8,14),(2.5,4.5,3.5,1.5,2),(3000,1500),(2000,2*10**6,64,48)),mid_range_pc_8_10gb=((60,16.667,10,8,14),(2.5,4.5,3.5,1.5,2),(6000,3500),(4000,5*10**6,128,64)),high_end_pc_16gb=((120,8.333,6,5,7),(1.2,2.2,1.8,.8,1),(11000,7000),(6000,10**7,256,96)),mobile_astc=((60,16.667,8,6,12),(1.5,5,2.5,1.5,1.5),(1200,600),(500,5*10**5,32,24)))
def briefs(seed):
 r=np.random.default_rng([seed,151]);B={}
 for k in MAKE:t=str(r.choice(list(TIER)));(fps,f,g,c,q),P,(v,x),(d,n,a,s)=TIER[t];B[k]=dict(vfx=dict(overdraw_layers_max=4),optimization=dict(tier=t,fps_target=fps,frame_ms=f,cpu_game_ms=g,cpu_render_ms=c,gpu_ms=q,gpu_passes_ms=dict(zip(('shadows','base','lighting','transparent','post'),P)),vram_pool_mb=v,texture_pool_mb=x,draw_calls_max=d,instancing_min_copies=4,triangles_in_view_max=n,voices_max=s,stream_over_s=10,decompressed_audio_mb_max=a,pso_manifest_required=True,pso_coverage_min=1.),shared=k=='runtime_shared',rows=int(r.integers(6,30)),sounds=int(r.integers(2,9)),pso=int(r.integers(2,30)))
 return B
def main(O,seed,only=None):
 import grade_runtime_budgets as G
 run(O,seed,only,'runtime_budgets',G,MAKE,briefs,153)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
