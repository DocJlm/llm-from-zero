"""Check card resize pixels, postprocessor guard failures, CLI preservation, and visual crops."""
from datetime import datetime,timezone
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/101-image-resolution'
OUT=ROOT/'research/resolution-lab-supplement-v1'
sys.path.insert(0,str(LAB))
import pipeline
from upstream import Backend


def identity(path):
    data=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not OUT.exists();OUT.mkdir()
    shutil.copyfile(__file__,OUT/'source-copy.py')
    checks=[]
    def check(name,ok,detail):
        checks.append(dict(name=name,passed=bool(ok),detail=detail))
        assert ok,name
    backend=Backend(ROOT)
    assets=pipeline.Assets(LAB)
    views=LAB/'results/development-v1/views'
    # Explicit reference sizes/counts from previously frozen Q06/Q07/Q08 and transposition.
    for key in ['card-a','card-b']:
        for label,budget,expected_tokens in [('fixed-budget',50176,55),('dynamic-budget',200704,242)]:
            image=assets.open(key)
            actual=backend.processor.image_processor(images=[image],min_pixels=784,max_pixels=budget,
                do_rescale=False,do_normalize=False,return_tensors='np')
            with Image.open(views/f'{key}-{label}.png') as im:reference=pipeline.patch_rows([im.convert('RGB')])
            check(key+'-'+label+'-real-resize-pixels',np.array_equal(actual['pixel_values'],reference)
                and int(np.prod(actual['image_grid_thw'][0]))//4==expected_tokens,
                dict(values=int(reference.size),grid=actual['image_grid_thw'].tolist(),visual_tokens=expected_tokens,
                    route_image=identity(views/f'{key}-{label}.png')))
    cases=json.loads((LAB/'cases.json').read_text(encoding='utf-8'))
    base=next(c['input'] for c in cases if c['id']=='B01')
    for budget,length in [(50176,150),(200704,524)]:
        spec=dict(base,images=['card-a','card-b'],slots=['card-a','card-b'],max_pixels=budget,context_limit=1024)
        result=pipeline.input_contract(spec,assets,backend)
        check('two-card-context-'+str(budget),result['input_tokens']==length
            and result['total_with_reserve']==length+8,
            dict(expected_from_fixed_template='52-12+(2*55 or2*242)',actual=result))
    class CorruptedProcessor:
        def __init__(self,mode):self.mode=mode;self.corruption=None
        def process(self,*args):
            prompt,processed=backend.process(*args)
            if self.mode=='grid':
                processed['image_grid_thw'][0,1]+=2;self.corruption=processed['image_grid_thw'].tolist()
            elif self.mode=='patch':
                processed['pixel_values']=processed['pixel_values'][:-1];self.corruption=list(processed['pixel_values'].shape)
            elif self.mode=='marker':
                processed['input_ids'][0,20]=7;self.corruption=processed['input_ids'].tolist()
            elif self.mode=='interval':
                ids=processed['input_ids'][0];ids[20],ids[40]=ids[40],ids[20];self.corruption=ids.tolist()
            return prompt,processed
    for mode,code in [('grid','processed_grid_mismatch'),('patch','processed_patch_count_mismatch'),
                      ('marker','processed_marker_mismatch'),('interval','processed_interval_mismatch')]:
        altered=CorruptedProcessor(mode)
        try:pipeline.input_contract(base,assets,altered)
        except pipeline.ContractError as error:actual=error.code
        else:actual='not_rejected'
        check('synthetic_output_corruption_'+mode,actual==code,
              dict(expected=code,actual=actual,altered_output=altered.corruption,
                   scope='Deliberately modified actual processor output; not an upstream failure.'))
    preserved=LAB/'results/development-v1/report.json';before=identity(preserved)
    cmd=[sys.executable,'-X','utf8',str(LAB/'run.py'),'--output','results/development-v1']
    completed=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    check('existing_output_refused_without_change',completed.returncode==2 and identity(preserved)==before,
          dict(exit_code=completed.returncode,stderr=completed.stderr,report_identity=before))
    unknown=LAB/'results/unknown-case-check'
    assert not unknown.exists()
    cmd=[sys.executable,'-X','utf8',str(LAB/'run.py'),'--suite','geometry','--case','DOES-NOT-EXIST',
         '--output','results/unknown-case-check']
    completed=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    check('unknown_case_refused_before_output',completed.returncode==2 and not unknown.exists(),
          dict(exit_code=completed.returncode,stderr=completed.stderr))
    cards=json.loads((LAB/'cards.json').read_text(encoding='utf-8'))
    sheet=Image.new('RGB',(1600,360),'white');draw=ImageDraw.Draw(sheet);crop_records=[]
    for row,card in enumerate(cards):
        key=card['id'];original=assets.open(key)
        detail=next(f for f in card['fields'] if f['role']=='small_detail')
        x1,y1,x2,y2=detail['bbox_xyxy'];source_box=[x1-2,y1-2,x2+2,y2+2]
        for col,label in enumerate(['original','fixed-budget','dynamic-budget','local-tile']):
            if label=='original':image=original;box=source_box
            elif label=='local-tile':
                image=Image.open(views/f'{key}-tile-1.png').convert('RGB')
                dx,dy=(448,0) if key=='card-a' else (0,448)
                box=[source_box[0]-dx,source_box[1]-dy,source_box[2]-dx,source_box[3]-dy]
            else:
                image=Image.open(views/f'{key}-{label}.png').convert('RGB')
                box=[math.floor(source_box[0]*image.width/original.width),math.floor(source_box[1]*image.height/original.height),
                     math.ceil(source_box[2]*image.width/original.width),math.ceil(source_box[3]*image.height/original.height)]
            crop=image.crop(tuple(box));path=OUT/f'{key}-{label}-detail.png';crop.save(path)
            enlarged=crop.resize((crop.width*6,crop.height*6),Image.Resampling.NEAREST)
            draw.text((col*400+10,row*180+10),f'{key}: {label}; native {crop.width}x{crop.height}; display x6',fill='black')
            sheet.paste(enlarged,(col*400+10,row*180+45))
            crop_records.append(dict(image_id=key,route=label,source_bbox=source_box,crop_bbox=box,
                                     file=identity(path),size=list(crop.size),display_scale=6))
    sheet.save(OUT/'detail-comparison.png')
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='passed',checks=checks,
        scope='Supplement after primary47-case run; does not change original frozen cases or expectations.',
        backend=backend.metadata,crops=crop_records,model_weights=False,gpu_used=False,
        source=identity(OUT/'source-copy.py'))
    (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    manifest=dict(files=[identity(p) for p in sorted(OUT.iterdir()) if p.is_file()])
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(checks=len(checks),report=identity(OUT/'report.json')),ensure_ascii=False))


if __name__=='__main__':main()
