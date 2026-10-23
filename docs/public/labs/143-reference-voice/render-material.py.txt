import argparse
from common import fresh,save,load,file_sha,require,integer
from worlds import read_bundle
from synthesis import render
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--world',type=int,default=0);p.add_argument('--sample');p.add_argument('--output',required=True);a=p.parse_args();require(integer(a.world,0,1023),'Invalid world');examples,refs,data_id=read_bundle(a.data);e=examples[a.world];features=e['features'];label='original-target'
if a.sample:
    s=load(a.sample);require(s['data_id']==data_id and s['world_id']==e['id'],'Sample identity mismatch');features=s['features'];label='generated-controls-rendered-by-program'
out=fresh(a.output);records=[]
for name,values in [('target',features),('reference',e['reference']['features'])]:
    path=out/(name+'.wav');record=render(values,path);record.update({'name':name,'path':path.name,'sha256':file_sha(path),'features':values});records.append(record)
save(out/'material.json',{'world_id':e['id'],'reference_id':e['reference']['id'],'data_id':data_id,'label':label,'files':records,'actually_listened':False});print({'files':2,'label':label})
