"""Original worlds and images. Private metadata never enters model tensors."""
from pathlib import Path
import random,hashlib,string
from common import digest,new_dir,write_json,write_rows,inventory
from render import render,glyph_atlas
from codec import answer
LABELS=['ALFA','BETA','GAMA','DELT','NOVA','LUMA','RIVA','SORA']
VARIANTS=['normal','word-edit','digit-edit','repeat','blank','occluded']

def worlds():
    rng=random.Random(150);unique={}
    while len(unique)<512:
        cells=[[label,f'{rng.randrange(100):02d}'] for label in rng.sample(LABELS,6)]
        identity=digest(cells);unique.setdefault(identity,{'world':identity,'cells':cells})
    rows=list(unique.values());rng.shuffle(rows)
    for i,row in enumerate(rows):row['split']='train' if i<320 else 'validation' if i<384 else 'test'
    return rows

def mutate(world,variant):
    cells=[c[:] for c in world['cells']];rng=random.Random(int(digest([world['world'],variant]),16));index=rng.randrange(6)
    op={'kind':variant,'index':index}
    if variant=='word-edit':
        pos=rng.randrange(4);old=cells[index][0];options=[c for c in string.ascii_uppercase if c!=old[pos] and old[:pos]+c+old[pos+1:] not in LABELS];ch=rng.choice(options)
        cells[index][0]=old[:pos]+ch+old[pos+1:];op.update(position=pos,replacement=ch)
    elif variant=='digit-edit':
        pos=rng.randrange(2);old=cells[index][1];ch=rng.choice([c for c in string.digits if c!=old[pos]])
        cells[index][1]=old[:pos]+ch+old[pos+1:];op.update(position=pos,replacement=ch)
    elif variant=='repeat':
        source=rng.choice([n for n in range(6) if n!=index]);cells[index]=cells[source][:];op['source']=source
    elif variant=='blank':cells[index]=[None,None]
    elif variant=='occluded':cells[index]=['?',None]
    else:assert variant=='normal'
    return cells,op

def build(destination):
    root=new_dir(destination);(root/'public/images').mkdir(parents=True);(root/'private').mkdir();(root/'visuals').mkdir()
    ws=worlds();pub={s:[] for s in ['train','validation','test']};private={s:[] for s in pub};images={};samples=[]
    def emit(cells,split,style,meta,control=None):
        im=render(cells,style,control);pixel=hashlib.sha256(im.tobytes()).hexdigest();name='public/images/'+pixel+'.png'
        assert pixel not in images,('duplicate image',meta,images.get(pixel));images[pixel]=meta
        im.save(root/name,compress_level=9)
        for mode in ['READ','CELLS']:
            ident=digest([pixel,mode])
            pub[split].append({'request_id':ident,'image':name,'pixel_sha256':pixel,'mode':mode})
            private[split].append({'request_id':ident,'world':meta.get('world'),'variant':meta['variant'],'style':style,'operation':meta.get('operation'),'control':control,'cells':cells,'answer':answer(cells,mode)})
        return im,name
    for n,world in enumerate(ws):
        for variant in VARIANTS:
            cells,op=mutate(world,variant)
            for style in (['A','B'] if world['split']=='test' else ['A']):
                im,name=emit(cells,world['split'],style,{'world':world['world'],'variant':variant,'operation':op})
                if (n in [0,320,384]) and style=='A' or (n==384 and style=='B'):samples.append((world['split'],variant,style,name,im))
    for i in range(16):
        split='train' if i<8 else 'validation' if i<12 else 'test'
        im,name=emit([[None,None] for _ in range(6)],split,'A',{'variant':'no-text'},control=i)
        if i in [0,8,12]:samples.append((split,'no-text','A',name,im))
    for split in pub:write_rows(root/'public'/f'{split}.jsonl',pub[split]);write_rows(root/'private'/f'{split}.jsonl',private[split])
    write_json(root/'private/worlds.json',ws)
    glyph_atlas().save(root/'visuals/glyphs.png')
    from PIL import Image,ImageDraw
    contact=Image.new('RGB',(680,((len(samples)+1)//2)*124),'#e6e6e6');draw=ImageDraw.Draw(contact)
    for i,(split,variant,style,name,im) in enumerate(samples):
        x=(i%2)*340+8;y=(i//2)*124+6;draw.text((x,y),f'{i}: {split} / {variant} / {style}',fill='black');contact.paste(im.resize((320,96),Image.Resampling.NEAREST),(x,y+18))
    contact.save(root/'visuals/samples.png');write_json(root/'visuals/sample-index.json',[{'split':s,'variant':v,'style':sty,'image':p} for s,v,sty,p,_ in samples])
    records=inventory(root);write_json(root/'manifest.json',{'format':'faithful-cells-data-v1','seed':150,'worlds':512,'images':len(images),'tasks':sum(map(len,pub.values())),'split_tasks':{s:len(v) for s,v in pub.items()},'raw_pixel_bytes':len(images)*160*48,'PNG_bytes':sum(x['bytes'] for x in records if x['path'].startswith('public/images/')),'glyph_order':'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789','files':records})
    return {'images':len(images),'tasks':sum(map(len,pub.values()))}
