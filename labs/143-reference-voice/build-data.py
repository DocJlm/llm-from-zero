import argparse
from common import fresh,save,lines,file_sha
from worlds import registered,validate,identity
p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();out=fresh(a.output);rows=registered();counts=validate(*rows);names=['targets.jsonl','references.jsonl','requests.jsonl']
for name,data in zip(names,rows):lines(out/name,data)
save(out/'manifest.json',{'schema':1,'counts':counts,'data_id':identity(*rows),'files':{n:file_sha(out/n) for n in names},'source':'Original program controls;not human speech','generator_sha256':file_sha(__file__.replace('build-data.py','worlds.py'))});print(counts)
