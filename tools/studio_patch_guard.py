"""Validation and staged application for Studio patches. No external dependencies."""
from __future__ import annotations
import json, math, shutil, tempfile, os
from pathlib import Path

def apply_checked(patch_path, project_dir, apply_unchecked, model_preview):
    root=Path(project_dir).resolve()
    def fail(message):raise ValueError(message)
    def obj(x,name):
        if not isinstance(x,dict):fail(f'{name}: expected object')
        return x
    def num(x,lo,hi,name,integer=False):
        if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or not lo<=x<=hi or (integer and int(x)!=x):fail(f'{name}: expected {"integer" if integer else "number"} in [{lo}, {hi}]')
    def inside(p):
        p=p.resolve()
        if not p.is_relative_to(root):fail(f'Path outside project: {p.name}')
        return p
    def source(key,ext):
        p=Path(key);p=inside(p if p.is_absolute() else root/p)
        if not p.is_file() and not Path(key).is_absolute() and len(Path(key).parts)==1:
            matches=[inside(x) for x in root.rglob(key) if x.is_file()]
            if len(matches)!=1:fail(f'Missing or ambiguous asset: {key}')
            p=matches[0]
        if not p.is_file() or p.suffix.lower()!=ext:fail(f'Missing or unsupported {ext} asset: {key}')
        return p
    def destination(raw,src,ext):
        if raw is None:return src
        if not isinstance(raw,str) or not raw:fail('Invalid output path')
        p=Path(raw);p=inside(p if p.is_absolute() else root/p)
        if p.suffix.lower()!=ext or not p.parent.is_dir():fail('Bad output extension or parent directory')
        return p
    try:
        patch=obj(json.loads(Path(patch_path).read_text()),'patch')
        if 'project' in patch and patch['project'] != root.name:fail('Patch belongs to another project')
        allowed={'project','models','clips','audio','levels','sprites','lighting'}
        if set(patch)-allowed:fail('Unknown patch sections: '+', '.join(sorted(set(patch)-allowed)))
        normalized={};tasks=[];targets=set();inputs=set();notes={}
        for section,ext in [('models','.glb'),('clips','.json'),('audio','.wav'),('levels','.json')]:
            normalized[section]={}
            for key,data in obj(patch.get(section,{}),section).items():
                data=obj(data,key);src=source(key,ext);out_key='__out_path__' if section=='models' else 'out_path'
                dst=destination(data.get(out_key),src,ext)
                if src in inputs or dst in targets:fail('Duplicate input or output target')
                inputs.add(src);targets.add(dst)
                if dst!=src and dst.exists():fail('Refusing to overwrite existing distinct output: '+dst.name)
                if section=='models':
                    names={x['name'] for x in model_preview(src)['parts']}
                    for k,ed in data.items():
                        if k==out_key:continue
                        if k not in names:fail('Unknown model part: '+k)
                        ed=obj(ed,k)
                        if set(ed)-{'scale','dx','dy','dz','note'}:fail('Unknown model edit')
                        for field,value in ed.items():
                            if field=='note':
                                if not isinstance(value,str) or len(value)>2000:fail('Invalid model note')
                            elif field=='scale':num(value,.01,100,'model scale')
                            else:num(value,-10000,10000,field)
                elif section=='clips':
                    clip=obj(json.loads(src.read_text()),key);frames=clip.get('frames')
                    if not isinstance(frames,list) or not frames:fail('Clip has no frames')
                    for k,v in data.items():
                        if k==out_key:continue
                        if k=='fps':num(v,1,120,k)
                        elif k=='hitbox_scale':
                            if clip.get('schema')=='gdk-prop-motion/1':fail('Prop motion has no hitbox')
                            num(v,.01,10,k)
                        elif k in {'release','contact','sfx_frame','telegraph_start','start','active_start','active_end','end'}:
                            if v is not None:num(v,0,len(frames)-1,k,True)
                        elif k=='keys':
                            if not isinstance(v,dict) or len(v)>16:fail('Invalid clip keys edit')
                            allowed_tracks={'object_x','object_y','tip_x','tip_y','com_x','com_y','source_x','source_y'}
                            for tid,mapv in v.items():
                                if tid not in allowed_tracks:fail('Unknown keyframe track: '+str(tid))
                                if not isinstance(mapv,dict) or len(mapv)>200:fail('Invalid keyframe track: '+str(tid))
                                for fk,fv in mapv.items():
                                    if not isinstance(fk,str) or not fk.isdigit():fail('Keyframe frame must be a non-negative integer')
                                    num(fv,-10000,10000,'keyframe value',)
                                    num(int(fk),0,len(frames)-1,'keyframe frame',True)
                        else:fail('Unknown clip edit: '+k)
                elif section=='audio':
                    import wave
                    with wave.open(str(src),'rb') as w:duration=1000*w.getnframes()/w.getframerate();sr=w.getframerate()
                    for k,v in data.items():
                        if k==out_key:continue
                        if k in ('trim_start_ms','trim_end_ms'):num(v,0,duration,k)
                        elif k in ('gain_db','high_shelf_db'):num(v,-60,24,k)
                        elif k=='pitch_st':num(v,-24,24,k)
                        else:fail('Unknown audio edit: '+k)
                    if data.get('trim_start_ms',0)+data.get('trim_end_ms',0)>duration-32000/sr:fail('Audio trim leaves fewer than 32 samples')
                else:
                    raw=obj(json.loads(src.read_text()),key)
                    for k,v in data.items():
                        if k==out_key:continue
                        if k=='camera_fov':
                            num(v,1,179,k)
                            if not isinstance(raw.get('camera'),dict):fail('Level lacks camera')
                        elif k=='items':
                            for item,ed in obj(v,k).items():
                                prefix,sep,index=item.partition(':')
                                if not sep:fail('Invalid level item: '+item)
                                if prefix=='spawn':
                                    row=raw.get(index);valid=isinstance(row,list) and len(row)>=2
                                else:
                                    rows=raw.get(prefix);valid=prefix in {'layout','entities','actors','spawns','nodes','objects'} and index.isdigit() and isinstance(rows,list) and int(index)<len(rows)
                                    row=rows[int(index)] if valid else None
                                if not valid:fail('Unknown level item: '+item)
                                allowed_fields={'x','y','z','yaw','scale'}
                                if prefix=='spawn':allowed_fields={'x','y'}|({'z'} if len(row)>2 else set())
                                elif prefix=='layout':
                                    if not isinstance(row,list) or len(row)<4:fail('Invalid layout row')
                                    allowed_fields={'x','y','z'}|({'yaw'} if len(row)>4 else set())|({'scale'} if len(row)>5 else set())
                                elif not isinstance(row,dict):fail('Invalid level entity')
                                for field,value in obj(ed,item).items():
                                    if field not in allowed_fields:fail('Unsupported level field: '+field)
                                    num(value,.01 if field=='scale' else -10000,10000,field)
                        else:fail('Unknown level edit: '+k)
                tasks.append((section,key,src,dst,data,out_key))
        if any(s!=d and s in targets for _,_,s,d,_,_ in tasks):fail('Outputs overlap another input')
        for section in ('sprites','lighting'): normalized[section]=obj(patch.get(section,{}),section)
        with tempfile.TemporaryDirectory(prefix='.gdk-patch-',dir=root) as td:
            stage=Path(td);staged=[]
            for i,(section,key,src,dst,data,out_key) in enumerate(tasks):
                slot=stage/str(i);slot.mkdir();s=slot/src.name;shutil.copy2(src,s)
                d=s if dst==src else slot/'out'/dst.name
                d.parent.mkdir(exist_ok=True)
                cfg=dict(data);cfg[out_key]=str(d)
                normalized[section][str(s.relative_to(stage))]=cfg
                staged.append((key,s,d,dst,section))
            pp=stage/'patch.json';pp.write_text(json.dumps(normalized))
            report=apply_unchecked(pp,stage)
            # Revalidate output existence and model/clip format before any originals change.
            for key,s,d,dst,section in staged:
                if not d.exists():
                    if section=='models' and d==s:continue
                    fail('Requested output not produced: '+key)
                if section=='models':model_preview(d)
                elif section in ('clips','levels'):
                    checked=json.loads(d.read_text())
                    if section=='clips':
                        events=checked.get('events',{})
                        for a,b in [('start','end'),('active_start','active_end'),('telegraph_start','active_start'),('telegraph_start','start'),('active_end','end')]:
                            if a in events and b in events and events[a] is not None and events[b] is not None and events[a]>events[b]:fail('Inverted clip events: '+a+' > '+b)
                elif section=='audio':
                    with wave.open(str(d),'rb') as w:
                        if w.getnframes()<16:fail('Audio output too short')
            commits=[]
            try:
                for i,(key,s,d,dst,section) in enumerate(staged):
                    if not d.exists():continue
                    backup=stage/f'backup-{i}'
                    existed=dst.exists()
                    if existed:shutil.copy2(dst,backup)
                    os.replace(d,dst);commits.append((dst,backup,existed))
            except Exception:
                for dst,backup,existed in reversed(commits):
                    if existed:os.replace(backup,dst)
                    else:dst.unlink(missing_ok=True)
                raise
            report['remaining_model_part_notes']={key:report['remaining_model_part_notes'][str(s.relative_to(stage))] for key,s,d,dst,section in staged if section=='models' and str(s.relative_to(stage)) in report['remaining_model_part_notes']}
            report['complete']=not any(report.get(k) for k in ('remaining_model_part_notes','remaining_sprite_notes','remaining_lighting_recipe'))
            report['errors']=[]
            return report
    except Exception as e:
        return {'ok':False,'complete':False,'applied':[],'errors':[str(e)]}
