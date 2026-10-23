from pathlib import Path
import argparse
from common import fresh,save,lines,file_sha,digest
from worlds import make_world,make_requests,validate_dataset
p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
worlds=[make_world(i) for i in range(192)];requests=[r for w in worlds for r in make_requests(w)];counts=validate_dataset(worlds,requests)
out=fresh(a.output);lines(out/'worlds.jsonl',worlds);lines(out/'requests.jsonl',requests)
manifest={'schema':1,'counts':counts,'files':{n:file_sha(out/n) for n in ['worlds.jsonl','requests.jsonl']},'generator_sha256':file_sha(Path(__file__).with_name('worlds.py')),'dataset_id':digest({'worlds':worlds,'requests':requests}),'scope':'Original low-resolution targets and complementary references; no real-person media, third-party music or model generation.'}
save(out/'manifest.json',manifest);print(manifest['dataset_id'])
