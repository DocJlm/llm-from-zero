from pathlib import Path
import argparse
from common import fresh,save,lines,file_sha
from worlds import world,requests,validate_dataset,dataset_id
p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
ws=[world(i) for i in range(192)];rs=[r for w in ws for r in requests(w)];counts=validate_dataset(ws,rs)
out=fresh(a.output);lines(out/'worlds.jsonl',ws);lines(out/'requests.jsonl',rs)
save(out/'manifest.json',{'schema':1,'dataset_id':dataset_id(ws,rs),'counts':counts,'generator_sha256':file_sha(Path(__file__).with_name('worlds.py')),'files':{n:file_sha(out/n) for n in ['worlds.jsonl','requests.jsonl']},'scope':'Original procedural motifs/features,not neural music or real voices;paired textformats share numericcondition tokens'})
print(counts)
