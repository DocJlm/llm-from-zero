"""Optional restoration of ONLY the pinned small source files; never download weights.
Initial acquisition used the GitHub connector; this utility enables later review.
"""
from pathlib import Path
import urllib.request,hashlib,json,argparse
R=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser();parser.add_argument('--proxy');args=parser.parse_args()
manifest=json.loads((R/'research/manifests/hunyuan-audio-code-v1.json').read_text(encoding='utf8'))
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':args.proxy,'http':args.proxy}) if args.proxy else urllib.request.ProxyHandler())
root=(R/'.references/hunyuan-audio-code-v1').resolve()
for row in manifest['files']:
 p=(R/row['path']).resolve();assert p.is_relative_to(root)
 if p.exists():data=p.read_bytes()
 else:
  with opener.open(row['raw_url'],timeout=90) as response:data=response.read(row['bytes']+1)
 assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256']
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==row['git_blob']
 if not p.exists():
  p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb') as f:f.write(data)
 print(row['path'])
