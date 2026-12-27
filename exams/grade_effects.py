"""Grade effect sheets, ground markers and material textures from the .png alone."""
import numpy as np
from PIL import Image
load=lambda p:np.asarray(Image.open(p)).astype(float)/255
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4);lum=lambda c:lin(c)@np.array([.2126,.7152,.0722])
def explosion(p,b):
 a=load(p);n=b['cell'];C=[];add=lambda q,v,l,k:C.append((q,round(float(v),4),l,bool(k)));X=a.reshape(8,n,8,n,4).swapaxes(1,2).reshape(64,n,n,4);A=X[...,3];m=A.mean((1,2));I=(A*lum(X[...,:3])).mean((1,2));pk=I.argmax()
 add('starts_empty',m[0]/m.max(),'first frame under 5% of peak',m[0]<.05*m.max());add('ends_empty',m[-1]/m.max(),'last frame under 2% of peak',m[-1]<.02*m.max());add('hits_fast',pk/63,'brightest within the first 20%',pk/63<=.2)
 e=max(A[:,0].max(),A[:,-1].max(),A[:,:,0].max(),A[:,:,-1].max());add('stays_inside_cell',e,'edge opacity under 2%',e<.02)
 # flash count: opposing swings of over 10% of peak brightness, as in the accessibility rule on flashing
 s=[I[0]];d=0;T=[]
 for i,v in enumerate(I[1:]):
  if d>=0 and v<max(s)-.1*I.max():T.append(i);d=-1;s=[v]
  elif d<=0 and v>min(s)+.1*I.max():T.append(i);d=1;s=[v]
  else:s.append(v)
 r=max(sum(q<=z<q+b['fps'] for z in T) for q in T)/2;add('no_strobing',r,'at most 3 flashes in any second',r<=3);cov=(A.max(0)>.05).mean();add('uses_the_cell',cov,'covers at least 45% of the cell',cov>.45)
 w=X[...,:3];k=lambda i:(w[i][...,0]*A[i]).sum()/max((w[i][...,2]*A[i]).sum(),1e-6);h=lambda i:(lum(w[i])*A[i]).sum()/A[i].sum();add('cools_over_time',h(45)/h(4),'late color under half as bright as early',h(45)<.5*h(4));return C
def telegraph(p,b):
 a=load(p);n=a.shape[0];C=[];add=lambda q,v,l,k:C.append((q,round(float(v),4),l,bool(k)));y,x=np.mgrid[0:n,0:n];d=np.hypot(x-(n-1)/2,y-(n-1)/2)/(n/2)*b['cell_m']/2;D,S=a[:,:n],a[:,n:]
 R=d[D[...,3]>.5].max();add('marker_matches_damage_area',R-b['danger_radius_m'],'edge within 10 cm of the real radius',abs(R-b['danger_radius_m'])<.1)
 cr=[]
 for g in ((.36,.33,.28),(.80,.76,.65),(.22,.36,.16),(.86,.90,.95)):
  q=lum(D[...,:3]*D[...,3:]+np.array(g)*(1-D[...,3:]));k=D[...,3]>.5;hi,lo=np.percentile(q[k],[97,3]);G=float(lum(np.array(g)));cr.append(max((hi+.05)/(G+.05),(G+.05)/(lo+.05)))
 add('visible_on_every_ground',min(cr),'contrast at least 3:1 on dirt, sand, grass and snow',min(cr)>=3)
 s=lambda m:lum(m[...,:3]*m[...,3:]);u,v=s(D),s(S);z=lambda q:(q-q.mean())/q.std()
 from scipy.ndimage import zoom
 def norm(m):k=m[...,3]>.5;i=np.flatnonzero(k.any(1));q=s(m)[i[0]:i[-1]+1,i[0]:i[-1]+1];return zoom(q,128/len(q),order=1)[:127,:127]
 c=float((z(norm(D))*z(norm(S))).mean());add('shape_tells_them_apart',c,'gray, same-size pictures correlate under 0.6',c<.6);return C
def seam(h):
 """Step from the last row to the first, against the three steps on each side of it. A steep but smooth place at the border is not a seam."""
 d=abs(np.diff(np.vstack([h[-4:],h[:4]]),axis=0)).mean(1);return d[3]/max(np.delete(d,3).max(),1e-9)
def material(p,b):
 a=load(p);n=a.shape[0];C=[];add=lambda q,v,l,k:C.append((q,round(float(v),4),l,bool(k)));B,N,O,H=[a[:,i*n:i*n+n] for i in range(4)];h=H[...,0]
 s=max(seam(h),seam(h.T));add('tiles_without_seam',s,'the step across each edge under 1.6 times the steps right beside it',s<1.6)
 v=N*2-1;l=np.linalg.norm(v,axis=2);add('normals_are_unit_length',abs(l-1).max(),'within 3%',abs(l-1).max()<.03)
 gy=np.roll(h,1,0)-np.roll(h,-1,0);gx=np.roll(h,-1,1)-np.roll(h,1,1);cy=np.corrcoef((-v[...,1]/v[...,2])[2:-2,2:-2].ravel(),gy[2:-2,2:-2].ravel())[0,1];cx=np.corrcoef((-v[...,0]/v[...,2])[2:-2,2:-2].ravel(),gx[2:-2,2:-2].ravel())[0,1]
 C.append(('bumps_look_raised',round(float(min(cx,cy)),4),'normals agree with height, green up',bool(min(cx,cy)>.9),bool(min(cx,cy)<0)));m=O[...,2];mid=((m>.1)&(m<.9)).mean();add('metal_is_yes_or_no',mid,'under 5% in between',mid<.05)
 g=(B[m<=.55] if (m<=.55).any() else B.reshape(-1,3))*255;lo,hi=np.percentile(g.max(1),2),np.percentile(g,99);add('base_color_in_real_range',lo,'between 30 and 240 of 255',lo>=30 and hi<=240)
 q=B.mean(2)[:n//4*4];dv=[np.median(k) for k in np.where(m[:n//4*4]<=.5,q,np.nan).reshape(4,-1) for k in [k[~np.isnan(k)]] if len(k)] or [1.];e=max(dv)/min(dv);add('no_baked_shadow',e,'top to bottom brightness within 12%',e<1.12);return C
GRADE=dict(explosion=explosion,telegraph=telegraph,material=material)
FAULTS=dict(explosion={'pops_on_at_the_start':'starts_empty','pops_off_at_the_end':'ends_empty','starts_too_slowly':'hits_fast','cut_off_by_cell':'stays_inside_cell','strobes':'no_strobing','wastes_texture_space':'uses_the_cell'},telegraph={'wrong_radius':'marker_matches_damage_area','hard_to_see':'visible_on_every_ground','color_is_the_only_difference':'shape_tells_them_apart'},
material={'seam_shows':'tiles_without_seam','normals_not_unit':'normals_are_unit_length','green_channel_flipped':'bumps_look_raised','half_metal':'metal_is_yes_or_no','base_color_too_dark':'base_color_in_real_range','shadow_painted_in':'no_baked_shadow'})
