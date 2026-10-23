import argparse,collections
from common import fresh,save,lines,VOCAB,file_sha,digest
from worlds import make_world,validate_world,answer,request,validate_request,split_map,SEED
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);a=ap.parse_args();out=fresh(a.output)
    ws=[make_world(i) for i in range(512)]
    for w in ws:validate_world(w)
    requests=[request(w,v) for w in ws for v in ['compact','offset']]
    for r in requests:validate_request(r)
    lines(out/'worlds.jsonl',ws);lines(out/'answers.jsonl',[answer(w) for w in ws]);save(out/'splits.json',split_map());save(out/'vocab.json',VOCAB)
    for split in ['train','dev','test']:lines(out/(split+'-requests.jsonl'),[r for r in requests if r['split']==split])
    files={p.name:file_sha(p) for p in sorted(out.iterdir()) if p.is_file()}
    save(out/'manifest.json',{'schema':'sparse-data-manifest-v1','seed':SEED,'worlds':512,'requests':len(requests),'split_worlds':dict(collections.Counter(split_map().values())),
      'split_requests':dict(collections.Counter(r['split'] for r in requests)),'max_total_tokens':max(len(r['prompt_ids'])+len(r['target_ids']) for r in requests),'views':'Two prefix offsets preserve chronology and answers;not format OOD','worlds_sha256':digest(ws),'files':files})
    print({'worlds':512,'requests':len(requests),'splits':dict(collections.Counter(split_map().values()))})
if __name__=='__main__':main()
