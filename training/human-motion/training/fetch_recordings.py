"""Fetch the explicitly listed capture files, validating the recorded hash.
Run only after checking rights and attribution. Network access required."""
import argparse,hashlib,json,pathlib,urllib.request
p=argparse.ArgumentParser();p.add_argument('destination',type=pathlib.Path);a=p.parse_args()
manifest=json.loads((pathlib.Path(__file__).parent.parent/'references/recording-manifest.json').read_text())
for r in manifest['recordings']:
 f=a.destination/r['relative_path']; f.parent.mkdir(parents=True,exist_ok=True)
 if not f.exists():
  with urllib.request.urlopen(r['source_url'],timeout=120) as res:f.write_bytes(res.read())
 if hashlib.sha256(f.read_bytes()).hexdigest()!=r['sha256']:raise ValueError('Checksum mismatch: '+str(f))
 print('verified',f)
