import argparse,copy
from pathlib import Path
from common import fresh,save,load,read_lines,file_sha,digest
from worlds import validate_world,validate_request,answer,request,split_map
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--output',required=True);a=ap.parse_args()
    m=load(a.data/'manifest.json')
    for name,h in m['files'].items():
        if Path(name).name!=name or file_sha(a.data/name)!=h:raise ValueError('data digest')
    ws=read_lines(a.data/'worlds.jsonl');answers=read_lines(a.data/'answers.jsonl')
    assert len(ws)==512 and digest(ws)==m['worlds_sha256'] and len({w['world_id'] for w in ws})==512
    for w in ws:validate_world(w)
    assert answers==[answer(w) for w in ws] and load(a.data/'splits.json')==split_map()
    expected=[request(w,v) for w in ws for v in ['compact','offset']];allr=[]
    for split in ['train','dev','test']:
        rs=read_lines(a.data/(split+'-requests.jsonl'));assert rs==[r for r in expected if r['split']==split]
        for r in rs:validate_request(r)
        allr.extend(rs)
    assert len(allr)==1024 and len({(r['world_id'],r['view']) for r in allr})==1024
    bad=[]
    for field,value in [('parent','bad-parent'),('revision',99),('value',True),('index',99),('id','duplicate')]:
        w=copy.deepcopy(ws[0]);w['records'][2][field]=value
        try:validate_world(w)
        except ValueError:bad.append('world-'+field)
        else:raise AssertionError('accepted corruption')
    r0=allr[0]
    for change in ['split','target_value','evidence','positions','bool_token','view','digest','extra_field']:
        r=copy.deepcopy(r0)
        if change=='split':r['split']='test' if r['split']!='test' else 'train'
        elif change=='target_value':r['target_ids'][0]=32+(r['target_ids'][0]-31)%64
        elif change=='evidence':r['target_ids'][2]=32+(r['target_ids'][2]-31)%96
        elif change=='positions':r['record_token_positions'][0]=[0,1]
        elif change=='bool_token':r['prompt_ids'][0]=True
        elif change=='view':r['view']='random'
        elif change=='digest':r['world_sha256']='not-a-sha'
        else:r['unexpected']=0
        try:validate_request(r)
        except ValueError:bad.append('request-'+change)
        else:raise AssertionError('accepted corruption')
    out=fresh(a.output);save(out/'results.json',{'passed':True,'worlds':512,'requests':1024,'answer_evidence_exact':True,'world_split_disjoint':True,'same_world_views_stay_together':True,'corruption_rejections':bad,'dataset_manifest_sha256':file_sha(a.data/'manifest.json'),'max_total_tokens':m['max_total_tokens']})
    print({'passed':True,'worlds':512,'requests':1024,'negative':len(bad)})
if __name__=='__main__':main()
