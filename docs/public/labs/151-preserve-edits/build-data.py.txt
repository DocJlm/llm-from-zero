from pathlib import Path
import argparse,json,random,copy
from collections import Counter
from PIL import Image,ImageDraw
from spec import *
from render import render,edit
def jsonl(path,rows):path.write_bytes(b''.join(canonical(x)+b'\n' for x in rows))
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    for folder in ['public/images','private/targets','visuals']:(out/folder).mkdir(parents=True)
    rng=random.Random(151);worlds=[];seen=set();cases=[];images={}
    while len(worlds)<512:
        empty=rng.randrange(4);objects=[{'shape':rng.randrange(3),'color':rng.randrange(3)} if i!=empty else None for i in range(4)]
        scene={'objects':objects,'offsets':[[rng.randrange(-1,2),rng.randrange(-1,2)] for _ in range(4)],'label':rng.choice('ABCD')+rng.choice('0123')}
        wid=digest(canonical(scene))
        if wid in seen:continue
        seen.add(wid);active=rng.choice([i for i in range(4) if i!=empty]);obj=objects[active]
        commands=[{'op':'color','cell':active,'color':(obj['color']+rng.randrange(1,3))%3},
                  {'op':'shape','cell':active,'shape':(obj['shape']+rng.randrange(1,3))%3},
                  {'op':'delete','cell':active},
                  {'op':'add','cell':empty,'shape':rng.randrange(3),'color':rng.randrange(3)},
                  {'op':'label','slot':0,'value':rng.choice([c for c in 'ABCD' if c!=scene['label'][0]])},
                  {'op':'label','slot':1,'value':rng.choice([c for c in '0123' if c!=scene['label'][1]])}]
        scenes=[scene]+[edit(scene,c) for c in commands];scenes.append(edit(scenes[1],commands[1]))
        hashes=[]
        for state in scenes:
            image=render(state);h=image_digest(image.tobytes());hashes.append(h);images[h]=image
        wi=len(worlds);worlds.append({'world_id':wid,'scene':scene,'image_hashes':hashes})
        for j,c in enumerate(commands):cases.append({'world_index':wi,'source_scene':scene,'target_scene':scenes[j+1],'source':hashes[0],'target':hashes[j+1],'command':c,'role':'single','variant':j})
        cases.append({'world_index':wi,'source_scene':scenes[1],'target_scene':scenes[7],'source':hashes[1],'target':hashes[7],'command':commands[1],'role':'chain_second','variant':6})
    parent=list(range(512))
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    owners={}
    for i,w in enumerate(worlds):
        for h in w['image_hashes']:
            if h in owners:parent[root(i)]=root(owners[h])
            else:owners[h]=i
    names={}
    for i,w in enumerate(worlds):names.setdefault(root(i),[]).append(w['world_id'])
    for i,w in enumerate(worlds):
        component=min(names[root(i)]);bucket=int(component[:16],16)%10
        w.update(component=component,split='train' if bucket<8 else 'val' if bucket==8 else 'test')
    wc=Counter(w['split'] for w in worlds);assert set(wc)=={'train','val','test'} and min(wc.values())>=20,wc
    public=[];truth=[];chains=[];saved=set();caseids={}
    for c in cases:
        w=worlds[c['world_index']];command=c['command'];rid=digest(canonical({'source':c['source'],'tokens':tokens(command)}))
        assert rid not in caseids.values(),rid
        caseids[c['world_index'],c['variant']]=rid
        for where,h in [('public/images',c['source']),('private/targets',c['target'])]:
            key=(where,h)
            if key not in saved:images[h].save(out/where/(h+'.png'));saved.add(key)
        source_path='public/images/'+c['source']+'.png';target_path='private/targets/'+c['target']+'.png'
        public.append({'id':rid,'source':source_path,'source_png_sha256':digest((out/source_path).read_bytes()),'source_pixel_sha256':c['source'],'instruction':text(command),'command':command,'tokens':tokens(command),'split':w['split'],'role':c['role']})
        truth.append({'id':rid,'world_id':w['world_id'],'component':w['component'],'split':w['split'],'source_scene':c['source_scene'],'target_scene':c['target_scene'],'target':target_path,'target_pixel_sha256':c['target'],'target_png_sha256':digest((out/target_path).read_bytes()),'allowed_rect':rect(command),'variant':c['variant']})
    for i,w in enumerate(worlds):chains.append({'id':digest(('chain:'+w['world_id']).encode()),'first':caseids[i,0],'second':caseids[i,6],'split':w['split']})
    public.sort(key=lambda x:x['id']);truth.sort(key=lambda x:x['id']);chains.sort(key=lambda x:x['id'])
    jsonl(out/'public/requests.jsonl',public);jsonl(out/'public/chains.jsonl',chains);jsonl(out/'private/truth.jsonl',truth);jsonl(out/'private/worlds.jsonl',worlds)
    atlas=Image.new('RGB',(8*48,90),'white');draw=ImageDraw.Draw(atlas)
    for i,c in enumerate(ALPHABET):
        draw.text((i*48+15,3),c,fill='black')
        for y,row in enumerate(GLYPHS[c]):
            for x,v in enumerate(row):
                if v=='1':draw.rectangle((i*48+8+x*6,22+y*6,i*48+13+x*6,27+y*6),fill='black')
    atlas.save(out/'visuals/glyphs.png')
    selected=[next(w for w in worlds if w['split']==s) for s in ['train','val','test']]
    sheet=Image.new('RGB',(8*132,3*156),'#dddddd');draw=ImageDraw.Draw(sheet)
    labels=['source','color','shape','delete','add','label-0','label-1','color+shape']
    for r,w in enumerate(selected):
        for j,h in enumerate(w['image_hashes']):
            draw.text((j*132+2,r*156+2),w['split']+' '+labels[j],fill='black');sheet.paste(images[h].resize((128,128),Image.Resampling.NEAREST),(j*132+2,r*156+22))
    sheet.save(out/'visuals/samples.png')
    counts={'worlds':512,'components':len(names),'worlds_by_split':dict(sorted(wc.items())),'unique_pixel_images':len(images),'requests':len(public),'single_requests':sum(x['role']=='single' for x in public),'chain_second_requests':512,'request_counts':dict(sorted(Counter(x['split']+':'+x['role'] for x in public).items())),'public_images':sum(p[0]=='public/images' for p in saved),'private_target_images':sum(p[0]=='private/targets' for p in saved)}
    files=[{'path':p.relative_to(out).as_posix(),'bytes':p.stat().st_size,'sha256':digest(p.read_bytes())} for p in sorted(out.rglob('*')) if p.is_file()]
    manifest={'schema':'preserve-edits-data-v1','seed':151,'counts':counts,'pixel_spec':{'size':[64,64],'mode':'RGB','raw_bytes_per_image':12288},'files':files,'png_bytes':sum(x['bytes'] for x in files if x['path'].endswith('.png')),'completion_marker':True}
    (out/'manifest.json').write_bytes(canonical(manifest)+b'\n');print(json.dumps(counts,ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();build(args.out)
