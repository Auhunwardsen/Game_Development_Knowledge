"""Check a game-local delivery manifest and real evidence. No engine or art generation."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from harness import studio
from tools.gate import review


def number(value):
    return type(value) in (float,int) and math.isfinite(value)


def grade(root):
    root = Path(root).resolve()
    def file(name):
        path = (root/name).resolve()
        if not path.is_relative_to(root) or not path.is_file() or not path.stat().st_size:
            raise ValueError('missing or external evidence')
        return path
    def require(ok,message):
        if not ok:
            raise ValueError(message)
    link = studio.linked(root)
    require(link,'missing game link')
    manifest = file('delivery.json')
    data = studio.read(manifest)
    catalog = file('asset_catalog.json')
    rows = studio.read(catalog)
    assets = [manifest,catalog,file(studio.GAME if studio.IN_GAME else studio.LINK)]
    require(isinstance(data['assets'],list) and data['assets'],'empty inventory')
    for key in data['assets']:
        item = rows[key]
        from harness import training_guard
        training_guard.validate_delivery_asset(key, item, link['engine'])
        assets.extend([file(item['source']),file(item['rights'])])
    require(link['style']!='unspecified','Confirm project style before delivery')
    limits=studio.performance_budget(root)
    if limits:
        assets.append(file('gdk-budget.json'))
    # Preserve the historical ceiling for legacy deliveries without a target.
    require(number(data['peak_vram_gb']) and 0<data['peak_vram_gb']*1024<=limits.get('vram_mib',10240),'VRAM limit')
    require(all(number(v) and v==1 for v in data['scale']) and len(data['scale'])==3,'unbaked scale')
    require(data['rotation']==[0,0,0],'unbaked rotation')
    require(data['collision'] in ('convex','primitive','composite','merged'),'collision')
    if link['style'] in ('2d','hd2d'):
        require(number(data['ppu']) and data['ppu']>0 and data['ppu']==data['reference_ppu'],'PPU')
        require(data['atlas_padding_px'] in (1,2),'atlas padding')
    if link['style'] in ('3d','hd2d','voxel'):
        require(data['material_slots'] in (1,2) and data['orm_srgb'] is False,'material packing')
        painted = link['style']=='hd2d' and data['alpha']=='translucent' and data['surface']=='painted_sprite'
        if painted: # allowed by section 4 of the standard only after a look in motion at sorting, shadows and depth of field
            require(isinstance(data.get('soft_edge_proof'),str),'painted sprite without a soft_edge_proof file')
            assets.append(file(data['soft_edge_proof']))
        require(painted or data['alpha'] in ('opaque','masked') or
                (data['alpha']=='translucent' and data['surface'] in ('glass','water','soft_vfx')),
                'unjustified translucency')
    if studio.needs_cpp(link):
        build = file(data['build_log'])
        assets.append(build)
        result = studio.read(build)
        require(result['exit_code']==result['warnings']==result['errors']==0 and
                result['version']==link['version'] and result['target'].strip() and
                type(result['thread_cap']) is int and result['thread_cap']>0,'build evidence')
        if 'workers' in limits:
            require(result['thread_cap']<=limits['workers'],'build worker budget')
    frames = data['frames']
    require(len(frames)>=3,'motion sequence required')
    times = [f['seconds'] for f in frames]
    require(all(map(number,times)) and all(a<b for a,b in zip(times,times[1:])),'frame order')
    for field in ('camera_xyz','light_xyz'):
        samples = [f[field] for f in frames]
        require(all(len(p)==3 and all(map(number,p)) for p in samples) and
                len(set(map(tuple,samples)))>1,'static '+field)
    paths = [file(f['capture']) for f in frames]
    telemetry = file(data['telemetry'])
    require(telemetry not in assets + paths,'separate engine telemetry required')
    samples = studio.read(telemetry)
    require(isinstance(samples,list) and len(samples)==len(frames),'telemetry frame count')
    for frame,path,sample in zip(frames,paths,samples):
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream,'sha256').hexdigest()
        require(sample['capture_sha256']==digest,'capture differs from telemetry')
        for key in ('seconds','camera_xyz','light_xyz'):
            value = sample[key]
            require(value==frame[key] and (number(value) if key=='seconds' else
                    all(map(number,value))),'telemetry mismatch '+key)
        require(number(sample['vram_gb']) and sample['vram_gb']>0,'invalid VRAM sample')
        if 'fps' in limits:
            require(number(sample.get('fps')) and sample['fps']>=limits['fps'],'frame rate budget')
        if 'ram_mib' in limits:
            require(number(sample.get('ram_mib')) and 0<sample['ram_mib']<=limits['ram_mib'],'RAM budget')
    require(max(s['vram_gb'] for s in samples)==data['peak_vram_gb'],'VRAM mismatch')
    assets.append(telemetry)
    from PIL import Image
    fingerprints = set()
    for path in paths:
        with Image.open(path) as image:
            fingerprints.add(hashlib.sha256(image.convert('RGB').tobytes()).digest())
    require(len(fingerprints)>=3,'repeated stills')
    return review(paths,assets,root/'delivery_approval.json',expected=len(paths))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir',required=True)
    try:
        result = grade(parser.parse_args().project_dir)
        print(json.dumps(result))
        sys.exit(0 if result['visual_approved'] else 1)
    except (ValueError,TypeError,AttributeError,KeyError,OSError) as exc:
        sys.exit('BLOCKED '+str(exc))
