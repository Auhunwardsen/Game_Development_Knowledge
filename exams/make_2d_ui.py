"""Sprite sheets, palettes, screen layouts and fonts with a resolved spec, plus broken twins, for grade_2d_ui.py. NumPy and Pillow only. Usage: make_2d_ui.py OUT SEED
sprite_atlas, tile_atlas: atlas.json with sheet.png. level_palette: palette.json with level pictures. ui_screens, ui_font: one .json. ui_pack: atlas, screens and font in one folder. Each fault is sized from the limits of its own brief."""
import colorsys,json,math,pathlib,sys
import numpy as np
from PIL import Image
from make_character_rig import run
def dump(p,j):pathlib.Path(p).write_text(json.dumps(j))
def art(r,w,h,solid):
 """A noisy picture; loose sprites get clear corners."""
 a=np.zeros((h,w,4),np.uint8);a[...,:3]=np.clip(r.integers(40,215,3)+r.integers(-35,36,(h,w,3)),0,255);y,x=np.mgrid[:h,:w];a[...,3]=255 if solid else np.where(((x+.5)/w*2-1)**2+((y+.5)/h*2-1)**2<=1.05,255,0);return a
def pack(A,gap,ext,most):
 """Shelves of pictures with repeated edges: the sheet and the rects."""
 W=64
 while True:
  R=[];x=y=gap;row=0
  for a in A:
   h,w=a.shape[:2]
   if x+w+gap>W:x=gap;y+=row+gap;row=0
   R.append([x,y,w,h]);x+=w+gap;row=max(row,h)
  if y+row+gap<=W and max(a.shape[1] for a in A)+2*gap<=W:break
  W*=2
 assert W<=most,'the sheet is too large for the brief'
 P=np.zeros((W,W,4),np.uint8)
 for a,(x,y,w,h) in zip(A,R):paste(P,a,x,y,ext)
 return P,R
def paste(P,a,x,y,ext):h,w=a.shape[:2];P[y-ext:y+h+ext,x-ext:x+w+ext]=np.pad(a,((ext,ext),(ext,ext),(0,0)),mode='edge')
def atlas(path,b,r,F=None):
 path=pathlib.Path(path);path.mkdir(parents=True,exist_ok=True);e=b['art2d'];pad,ext=e['atlas_padding_px'],e['atlas_extrude_px'];tile=b['tiles'];u=lambda a,c:int(r.integers(a,c+1));hidden=F in('rect_one_pixel_off','edges_not_repeated','neighbor_in_one_corner') # there the gap is wide enough, so only the lookups can show the fault
 if tile:
  from grade_2d_ui import SCHEME
  M=sorted(SCHEME[e['autotile_scheme']][b['order'] if e['autotile_scheme']=='blob_47' else 0]);s=b['tile_px'];A=[art(r,s,s,True) for _ in M];N=[f'tile_{m}' for m in M]
 else:n=b['sprites'];A=[art(r,u(8,60),u(8,60),r.random()<.5) for _ in range(n)];N=[f'icon_{i}' for i in range(n)];l,t,q,d=B0=b['border'];A[0]=art(r,l+q+u(4,20),t+d+u(4,20),True);N[0]='panel'
 i=int(r.integers(1,len(A)))
 if hidden:A[i]=art(r,*A[i].shape[1::-1],True)
 gap=pad+2 if hidden else pad+b['slack'];none=F in('no_padding','tiles_without_padding','atlas_without_padding');P,R=pack(A,0 if none else gap,0 if none else ext,e['atlas_max_px']);x,y,w,h=R[i]
 if F=='one_gap_a_pixel_short':
  P[:]=0;k=next(k for k in range(1,len(R)) if R[k][1]==R[k-1][1]);R[k][0]=R[k-1][0]+R[k-1][2]+pad-1
  for a,(x,y,w,h) in zip(A,R):paste(P,a,x,y,ext)
 if F=='edges_not_repeated':P[y-ext:y+h+ext,x-ext:x+w+ext]=0;P[y:y+h,x:x+w]=A[i]
 if F=='rect_one_pixel_off':R[i][u(0,1)]+=1
 if F=='neighbor_in_one_corner':P[y-1 if r.random()<.5 else y+h,x-1 if r.random()<.5 else x+w]=[255,0,255,255]
 X=[dict(name=n,rect=q,pivot=[.5,round(float(r.choice([0,.5,1])),1)],border=None) for n,q in zip(N,R)];size=list(P.shape[1::-1])
 if not tile:
  z=[B0[0]+B0[2]+u(0,20),B0[1]+B0[3]+u(0,20)];X[0].update(border=list(B0),min_size=z)
  if F=='borders_meet_in_the_middle':w=R[0][2];X[0].update(border=[w//2,B0[1],w-w//2,B0[3]],min_size=[w+9,z[1]])
  if F=='corners_overlap_when_small':z[1]=B0[1]+B0[3]-1
 if F=='sprite_over_the_border':X[i]['rect'][0]=size[0]-X[i]['rect'][2]+1
 if F=='declared_size_is_old':size=[size[0]//2,size[1]]
 T=None
 if tile:
  T={str(m):n for m,n in zip(M,N)};k=list(T)[int(r.integers(1,len(T)-1))]
  if F=='one_mask_missing':del T[k]
  if F=='corner_without_its_sides':
   # a mask outside the scheme takes the place of a real one
   bad=next(m for m in map(int,r.permutation(256)) if m not in SCHEME[e['autotile_scheme']][0] and m not in SCHEME[e['autotile_scheme']][-1]);T[str(bad)]=T.pop(k)
  if F=='two_masks_share_a_picture':T[k]=T[list(T)[0]]
  if F=='tile_name_unknown':T[k]='tile_old'
 Image.fromarray(P).save(path/'sheet.png',compress_level=1);dump(path/'atlas.json',dict(size=size,padding_px=pad,extrude_px=ext,sprites=X,autotile=dict(scheme=e['autotile_scheme'],tiles=T) if tile else None));return X
def off(C,c,far,r):
 """A color just too far from every palette color, starting from c."""
 from grade_2d_ui import ciede,lab
 L=lab(C)
 for g in np.repeat(np.arange(8,160,4),6):
  q=np.clip(c+r.normal(size=3)*g,0,255).round();d=ciede(lab(q)[None],L).min()
  if 1.15*far<d<4*far:return q
 return None
def levels(path,b,r,F=None):
 from grade_2d_ui import lab
 path=pathlib.Path(path);path.mkdir(parents=True,exist_ok=True);e=b['art2d'];far=e['palette_lock_delta_e_max'];C=np.array([np.array(colorsys.hls_to_rgb((h+.03*k)%1,l,s))*255 for h,s in b['ramps'] for k,l in enumerate((.12,.3,.45,.6,.75,.92))]).round();seen=set()
 for c in C: # two ramps can meet in the dark: move the second by one step
  while tuple(c) in seen:c[2]=c[2]+1
  seen.add(tuple(c))
 L=lab(C)[:,0];n=b['px'];bad=int(r.integers(b['levels']));O=[]
 for i in range(b['levels']):
  A=np.array([int(np.argmin(L)),int(np.argmax(L)),int(np.argmin(abs(L-55)))]);z=r.integers(len(C),size=(n//8,n//8));z[r.random(z.shape)<.5]=A[r.integers(3)];z.flat[:3*z.shape[1]]=np.repeat(A,z.shape[1])
  if F=='one_level_all_mid_tones' and i==bad:k=np.flatnonzero(abs(L-L[A[2]])<=9);z=r.choice(k,z.shape)
  p=C[np.kron(z,np.ones((8,8),int))].copy()
  if b['noise'] and not e['palette_max_colors']:p=np.clip(p+r.integers(-1,2,p.shape),0,255)
  if i==bad and F in('one_level_shifted_in_hue','one_percent_off_the_palette'):
   if F=='one_level_shifted_in_hue':
    # every color of this level moves a little too far, as after a wrong color profile
    for c in np.unique(z):
     q=off(C,C[c],far,r)
     if q is not None:p[np.kron(z==c,np.ones((8,8),bool))]=q
   else:p.reshape(-1,3)[r.choice(n*n,n*n//100+1,False)]=next(q for q in(off(C,C[c],far,r) for c in r.permutation(len(C))) if q is not None)
  a=np.dstack([p,np.full((n,n),255)]).astype(np.uint8);a[-8:,-8:,3]=0;Image.fromarray(a).save(path/f'level_{i}.png',compress_level=1);O.append(dict(name=f'biome_{i}',file=f'level_{i}.png'))
 y,x=np.mgrid[:32,:32];Image.fromarray(np.dstack([0*x,0*x,0*x,255*((x-16)**2+(y-16)**2<200)]).astype(np.uint8)).save(path/'hero.png');dump(path/'palette.json',dict(colors=['#%02x%02x%02x'%tuple(int(v) for v in c) for c in C],levels=O,silhouettes=['hero.png']))
def screens(b,r,F=None,sprite=None):
 e=b['ui'];S=[];nr,nc=b['grid'];wrap=b['wrap'] and not(F=='left_and_right_swapped' and nc==2);small=None
 for a,(W,H) in b['sizes']:
  my=e['safe_margin_16_9'] if a!='handheld' else e['safe_margin_handheld'];mx=e['safe_margin_21_9_x'] if a=='21:9' else my;x0,y0=math.ceil(mx*W+1e-6),math.ceil(my*H+1e-6);g=lambda f:max(1,round(f*H))
  def text(n,px,room):w=round(n*px*float(r.uniform(.42,.58)),1);return dict(px=px,width_px=w,box_px=round(min(room,w*float(r.uniform(1.02,1.4))*(1+e['text_expansion_min'])),1),chars=n)
  low=math.ceil(e['text_px_min_1080p']*H/1080)
  N=[dict(id='root',parent=None,rect=[0,0,W,H],kind='panel',critical=False,focusable=False,neighbors=None,text=None),dict(id='health',parent='root',rect=[x0,y0,g(.3),g(.04)],kind='bar',critical=True,focusable=False,neighbors=None,text=None),dict(id='minimap',parent='root',rect=[W-x0-g(.2),H-y0-g(.2),g(.2),g(.2)],kind='image',critical=True,focusable=False,neighbors=None,text=None),
   dict(id='hint',parent='root',rect=[x0,H-y0-g(.06),g(.5),g(.06)],kind='label',critical=True,focusable=False,neighbors=None,text=text(int(r.integers(8,19)),low+int(r.integers(0,3)),g(.5)))]
  if sprite:N[1]['sprite']=sprite['name'];N[1]['rect'][2:]=[max(N[1]['rect'][2],sprite['border'][0]+sprite['border'][2]),max(N[1]['rect'][3],sprite['border'][1]+sprite['border'][3])]
  w,h=g(.36),g(.085);tx,ty=(W-nc*w-(nc-1)*g(.03))//2,g(.25);I=lambda i,j:f'button_{i%nr}_{j%nc}'
  for i in range(nr):
   for j in range(nc):N.append(dict(id=I(i,j),parent='root',rect=[tx+j*(w+g(.03)),ty+i*(h+g(.02)),w,h],kind='button',critical=True,focusable=True,neighbors=dict(up=I(i-1,j) if i or wrap else None,down=I(i+1,j) if i<nr-1 or wrap else None,left=I(i,j-1) if nc>1 and (j or wrap) else None,right=I(i,j+1) if nc>1 and (j<nc-1 or wrap) else None),text=text(int(r.integers(3,13)),max(low,g(.026)),w)))
  B={n['id']:n for n in N};i,j=nr-1,int(r.integers(nc))
  if a==b['bad'] and F:
   if F=='broken_focus_cycle':
    for j in range(nc):B[I(nr-2,j)]['neighbors']['down']=I(0,j);B[I(0,j)]['neighbors']['up']=I(nr-2,j)
   if F=='focus_trap':B[I(1,j)]['neighbors']=dict(up=None,down=I(1,j),left=None,right=None)
   if F=='button_never_reached':
    for n in N:
     for k,v in (n['neighbors'] or {}).items():
      if v==I(i,j):n['neighbors'][k]=None
   if F=='left_and_right_swapped':q=B[I(i,nc-2)]['neighbors'];q['left'],q['right']=q['right'],q['left']
   if F=='neighbor_is_a_label':B[I(0,j)]['neighbors']['up']='hint'
   if F=='one_pixel_outside':B['minimap']['rect'][0]=math.floor(W*(1-mx))-B['minimap']['rect'][2]+1
   if F=='no_room_to_translate':t=B[I(i,j)]['text'];t['box_px']=round(t['width_px']*(1+.8*e['text_expansion_min']),1)
   if F=='box_wider_than_its_node':B[I(i,j)]['text']['box_px']=w*1.1
   if F=='text_too_small':B['hint']['text']['px']=round(.93*e['text_px_min_1080p']*H/1080,2)
  if F=='badge_outside_on_ultrawide' and a=='21:9':B['minimap']['rect'][0]=W-math.ceil(e['safe_margin_16_9']*W)-g(.2)
  if F=='small_touch_target' and a=='handheld':B[I(i,j)]['rect'][3]=e['touch_target_px_min']-4
  if F=='panel_smaller_than_its_corners':B['health']['rect'][3]=sprite['border'][1]+sprite['border'][3]-1
  if F=='key_misspelled':B['hint']['focussable']=B['hint'].pop('focusable')
  small=min([small or 1e9]+[n['text']['px'] for n in N if n['text']]);S.append(dict(name='pause_menu',aspect=a,size=[W,H],nodes=N,start=I(0,0)))
 return dict(screens=S),small
def font(b,r,F=None,small=None):
 e=b['ui'];rg,px=b['range'],b['glyph_px']
 if F=='range_too_small':rg=e['sdf_px_range_min']-1
 if F=='glyphs_low_resolution':px=round(.75*e['sdf_glyph_px_min'])
 if F=='font_blurred_at_the_smallest_text':rg=e['sdf_px_range_min'];px=math.ceil(1.12*rg*small)
 W=256
 while True:
  G=[dict(unicode=32,advance=.25,plane=None,atlas=None)];x=y=.5;row=0
  for c in [*range(33,127),*b['extra']]:
   q=np.random.default_rng([c,7]);w,h=round(px*q.uniform(.12,.7))+math.ceil(rg)+1,round(px*q.uniform(.12,.8))+math.ceil(rg)+1
   if x+w+.5>W:x=.5;y+=row+b['gap'];row=0
   l,d=round(-.5*rg/px,5),round(q.uniform(-.2,.1),5);G.append(dict(unicode=c,advance=round((w-rg)/px+.05,4),plane=[l,d,round(l+w/px,5),round(d+h/px,5)],atlas=[x,y,x+w,y+h]));x+=w+b['gap'];row=max(row,h)
  if y+row+.5<=W:break
  W*=2
 i=int(r.integers(2,len(G)-1))
 if F=='letter_missing':c=ord('qQxZ7;'[int(r.integers(6))]);G=[g for g in G if g['unicode']!=c]
 if F=='glyphs_overlap':i=next(k for k in range(i,len(G)) if G[k]['atlas'][1]==G[k-1]['atlas'][1]);a=G[i]['atlas'];d=a[0]-G[i-1]['atlas'][2]+1;a[0]-=d;a[2]-=d
 if F=='one_glyph_at_another_scale':p=G[i]['plane'];p[2]=round(p[0]+(p[2]-p[0])*1.1,5)
 return dict(px_range=rg,glyph_px=px,atlas=[W,W],glyphs=G)
def pack_all(path,b,r,F=None):path=pathlib.Path(path);X=atlas(path,b,r,F);j,small=screens(b,r,F,X[0]);dump(path/'ui_tree.json',j);dump(path/'font.json',font(b,r,F,small))
MAKE=dict(sprite_atlas=atlas,tile_atlas=atlas,level_palette=levels,ui_screens=lambda p,b,r,F=None:dump(p,screens(b,r,F)[0]),ui_font=lambda p,b,r,F=None:dump(p,font(b,r,F)),ui_pack=pack_all)
def briefs(seed):
 r=np.random.default_rng([seed,141]);u=lambda a,b:int(r.integers(a,b+1));B={}
 for k in MAKE:
  retro=bool(r.random()<.3);ext=1 if r.random()<.6 else 2;pad=max(2*ext,u(2,4));sizes=[('16:9',[[1920,1080],[1280,720],[2560,1440],[3840,2160]][u(0,3)]),('21:9',[[2560,1080],[3440,1440]][u(0,1)]),('handheld',[[1280,800],[1920,1080],[1920,1200]][u(0,2)])]
  B[k]=dict(style='retro' if retro else 'smooth',art2d=dict(atlas_padding_px=pad,atlas_extrude_px=ext,atlas_max_px=1024 if retro else 4096,sprite_ppu=100,autotile_scheme='blob_47' if r.random()<.6 else 'wang_16',palette_max_colors=256 if retro else None,palette_lock_delta_e_max=int(r.choice([3,5])),value_steps_min=3),
   ui=dict(safe_margin_16_9=.05,safe_margin_21_9_x=float(r.choice([.08,.12,.15])),safe_margin_handheld=float(r.choice([.03,.05])),focus_required=True,text_expansion_min=float(r.choice([.35,.4])),text_px_min_1080p=18,text_px_min_1080p_console=26,sdf_px_range_min=4,sdf_glyph_px_min=32,touch_target_px_min=44),
   tiles=k=='tile_atlas',order=u(0,1),tile_px=int(r.choice([8,16,24])),slack=u(0,2),sprites=u(4,12),border=[u(3,9) for _ in range(4)],ramps=[[round(float(r.random()),3),round(float(r.uniform(.25,.7)),3)] for _ in range(u(1,3))],levels=u(2,4),px=int(r.choice([64,96])),noise=bool(r.random()<.5),
   grid=[u(3,5),u(1,3) if k=='ui_pack' else u(2,3)],wrap=bool(r.random()<.5),sizes=sizes,bad=['16:9','21:9','handheld'][u(0,2)],range=u(4,8),glyph_px=int(r.choice([32,40,48])),gap=u(0,2),extra=[0xe4,0xf6,0xfc,0xdf][:u(0,4)])
 return B
def main(O,seed,only=None):
 import grade_2d_ui as G
 run(O,seed,only,'2d_ui',G,MAKE,briefs,143)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
