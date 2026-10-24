"""Build all original data; manifest is written last, and output is never reused."""
from pathlib import Path
import argparse,itertools
import numpy as np
from PIL import Image,ImageDraw
from protocol import SPEC,ROOT,prompt,family_split,canonical,digest,file_sha,write_json,write_jsonl,validate_public
from scene import background,centers,render,save_content
def build(out):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    for name in ['frames','backgrounds','public','private','visuals']:(out/name).mkdir()
    requests={s:[] for s in ['train','val','test']};truth={s:[] for s in requests};worlds=[];ids=set();visual_examples=[]
    backgrounds={};frame_owners={}
    for color,bg_kind,marker_color,shape,start_id in itertools.product(range(4),range(4),range(2),range(2),range(4)):
        split=family_split(color,bg_kind,marker_color);world={'color':color,'background':bg_kind,'marker_color':marker_color,'shape':shape,'start_id':start_id,'start':SPEC['starts'][start_id]}
        wid='world-'+digest(canonical(world))[:20];worlds.append({'id':wid,'split':split,**world})
        for horizontal,vertical,turn_frame in itertools.product([-1,1],[-1,1],[4,8]):
            spec={**world,'horizontal':horizontal,'vertical':vertical,'turn_frame':turn_frame};rid='b152-'+digest(canonical(spec))[:20];assert rid not in ids;ids.add(rid)
            marker_x=world['start'][0]+horizontal*turn_frame;bg_key=(bg_kind,marker_color,marker_x)
            if bg_key not in backgrounds:
                bg=background(*bg_key);path,sha=save_content(out,'backgrounds',bg);backgrounds[bg_key]=(bg,path,sha)
            bg,bg_path,bg_sha=backgrounds[bg_key];track=centers(world['start'],horizontal,vertical,turn_frame)
            frame_paths=[];frame_hashes=[];arrays=[]
            for pos in track:
                a=render(bg,pos,color,shape);p,h=save_content(out,'frames',a);frame_paths.append(p);frame_hashes.append(h);arrays.append(a);frame_owners.setdefault(h,set()).add(split)
            mirrored=arrays[0][:,::-1].copy();mp,mh=save_content(out,'frames',mirrored);frame_owners.setdefault(mh,set()).add(split)
            public={'id':rid,'text':prompt(horizontal,vertical),'source':frame_paths[0],'source_sha256':frame_hashes[0],'mirror':mp,'mirror_sha256':mh};validate_public(public);requests[split].append(public)
            private={'id':rid,'world_id':wid,'family':[color,bg_kind,marker_color],**spec,'marker_x':marker_x,'centers':track,'target_frames':frame_paths,'target_sha256':frame_hashes,'background_frame':bg_path,'background_sha256':bg_sha,'frame_duration_ms':100}
            truth[split].append(private)
            if split=='test' and start_id==0 and shape==0 and horizontal==1 and vertical==-1:
                visual_examples.append((rid,color,turn_frame,arrays))
    assert len(worlds)==256 and len(ids)==2048
    cross={h:sorted(s) for h,s in frame_owners.items() if len(s)>1};assert not cross,'cross-split frame or condition equality'
    for split in requests:
        requests[split].sort(key=lambda r:r['id']);truth[split].sort(key=lambda r:r['id']);assert len(requests[split])==SPEC['expected_splits'][split]
        write_jsonl(out/'public'/f'{split}.jsonl',requests[split]);write_jsonl(out/'private'/f'targets-{split}.jsonl',truth[split])
    write_jsonl(out/'private/worlds.jsonl',sorted(worlds,key=lambda r:r['id']))
    # Eight known-rule animations/contact rows; no neural generation or quality claim.
    assert len(visual_examples)==8
    sheet=Image.new('RGB',(13*64+180,8*80),'white');draw=ImageDraw.Draw(sheet)
    for row,(rid,color,k,arrays) in enumerate(visual_examples):
        draw.text((5,row*80+10),f'test / color {color}\nright then up / turn {k}',fill='black')
        for f,a in enumerate(arrays):
            sheet.paste(Image.fromarray(a).resize((64,64),Image.Resampling.NEAREST),(180+f*64,row*80));draw.text((182+f*64,row*80+65),str(f),fill='black')
        imgs=[Image.fromarray(a).resize((192,192),Image.Resampling.NEAREST) for a in arrays]
        imgs[0].save(out/'visuals'/f'{rid}.gif',save_all=True,append_images=imgs[1:],duration=100,loop=0,disposal=2,optimize=False)
    sheet.save(out/'visuals/contact.png')
    write_json(out/'visuals/index.json',{'kind':'original_rule_data_not_model_outputs','examples':[{'id':rid,'color':c,'turn_frame':k,'gif':f'visuals/{rid}.gif'} for rid,c,k,_ in visual_examples]})
    files=[{'path':p.relative_to(out).as_posix(),'bytes':p.stat().st_size,'sha256':file_sha(p)} for p in sorted(out.rglob('*')) if p.is_file()]
    source_names=['data-spec-v1.json','protocol.py','scene.py','build-data.py']
    manifest={'version':SPEC['version'],'complete':True,'worlds':256,'families':32,'clips':2048,'splits':{s:len(requests[s]) for s in requests},'frames_per_clip':13,'RGB_shape':[13,32,32,3],'frame_references':2048*13,'unique_frame_and_condition_PNGs':len(frame_owners),'background_templates':len(backgrounds),'cross_split_frame_or_condition_duplicates':0,'background_templates_intentionally_shared':True,'source_files':[{'path':n,'sha256':file_sha(ROOT/n)} for n in source_names],'files':files}
    write_json(out/'manifest.json',manifest)
    print({k:v for k,v in manifest.items() if k not in ['files','source_files']})
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True);build(parser.parse_args().out)
