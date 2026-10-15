"""Author Lab101 inputs and independent expected values before its implementation."""
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw
import PIL

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/'labs/101-image-resolution'


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def write(name, value):
    (LAB/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def main():
    assert not (LAB/'pipeline.py').exists() and not (LAB/'run.py').exists()
    assert not (LAB/'input-freeze.json').exists()
    (LAB/'assets').mkdir(parents=True, exist_ok=True)
    # Authored 5x7 bitmaps; no external font/image assets.
    glyphs = {
        ' ':['00000']*7,
        '0':['01110','10001','10011','10101','11001','10001','01110'],
        '1':['00100','01100','00100','00100','00100','00100','01110'],
        '2':['01110','10001','00001','00010','00100','01000','11111'],
        '3':['11110','00001','00001','01110','00001','00001','11110'],
        '4':['00010','00110','01010','10010','11111','00010','00010'],
        '8':['01110','10001','10001','01110','10001','10001','01110'],
        'A':['01110','10001','10001','11111','10001','10001','10001'],
        'B':['11110','10001','10001','11110','10001','10001','11110'],
        'D':['11110','10001','10001','10001','10001','10001','11110'],
        'E':['11111','10000','10000','11110','10000','10000','11111'],
        'I':['01110','00100','00100','00100','00100','00100','01110'],
        'L':['10000','10000','10000','10000','10000','10000','11111'],
        'M':['10001','11011','10101','10101','10001','10001','10001'],
        'T':['11111','00100','00100','00100','00100','00100','00100'],
        'U':['10001','10001','10001','10001','10001','10001','01110'],
        'V':['10001','10001','10001','10001','10001','01010','00100'],
    }
    write('glyphs.json', dict(origin='Authored parameterized bitmaps, no external font', width=5,height=7,glyphs=glyphs))
    cards=[dict(id='card-a',width=896,height=448,group='card-a-family',split='demo',
                card_id='A1',value='18',unit='ML',color=[24,109,160],detail_xy=[640,340]),
           dict(id='card-b',width=448,height=896,group='card-b-family',split='heldout',
                card_id='B2',value='43',unit='ML',color=[186,64,42],detail_xy=[280,800])]
    assets=[]
    def save_asset(key,im,**metadata):
        path=LAB/'assets'/f'{key}.png'
        im.save(path,format='PNG',compress_level=9)
        assets.append(dict(id=key,file='assets/'+path.name,width=im.width,height=im.height,mode=im.mode,
                           identity=identity(path),pixel_sha256=hashlib.sha256(im.tobytes()).hexdigest(),**metadata))
    for card in cards:
        im=Image.new('RGB',(card['width'],card['height']),(247,245,237))
        draw=ImageDraw.Draw(im)
        draw.rectangle((0,0,card['width']-1,15),fill=tuple(card['color']))
        draw.rectangle((32,276,151,395),fill=tuple(card['color']))
        draw.ellipse((184,276,303,395),fill=(226,179,50))
        fields=[]
        def label(text,x,y,scale,role):
            w=(len(text)*6-1)*scale; h=7*scale
            assert x>=0 and y>=0 and x+w<=im.width and y+h<=im.height
            for i,ch in enumerate(text):
                for r,row in enumerate(glyphs[ch]):
                    for c,on in enumerate(row):
                        if on=='1':
                            px=x+(i*6+c)*scale;py=y+r*scale
                            draw.rectangle((px,py,px+scale-1,py+scale-1),fill=(23,30,38))
            fields.append(dict(role=role,text=text,bbox_xyxy=[x,y,x+w,y+h],pixel_scale=scale))
        label('ID '+card['card_id'],32,40,7,'identifier')
        label('VALUE',32,120,4,'value_label')
        label(card['value']+' ML',32,172,8,'value_and_unit')
        label('DETAIL '+card['value'],*card['detail_xy'],1,'small_detail')
        card['fields']=fields
        save_asset(card['id'],im,group=card['group'],split=card['split'],ground_truth=card)
    write('cards.json',cards)
    arrays=[]
    for key,h,w,offset in [('coord-a',56,84,0),('coord-b',84,56,7)]:
        arr=np.array([[[((17*y+11*x+53*c+offset)%251) for c in range(3)]
                       for x in range(w)] for y in range(h)],dtype=np.uint8)
        arrays.append(arr)
        save_asset(key,Image.fromarray(arr),group=key+'-family',split='mechanism',
                   ground_truth=dict(formula='(17*y+11*x+53*c+offset)%251',offset=offset,ocr_truth=None))
    for phase in [0,1]:
        im=Image.new('RGB',(8,8))
        im.putdata([((x+phase)%2*255,)*3 for y in range(8) for x in range(8)])
        save_asset('stripe-'+str(phase),im,group='stripe-pair',split='mechanism',ground_truth=dict(phase=phase))
    write('assets.json',assets)
    # Preserve grouping of all future transforms of one original card.
    write('questions.json',[
        dict(id='QA1',images=['card-a'],question='图卡编号是什么？',answer='A1',task='exact_id',group='card-a-family',split='demo'),
        dict(id='QA2',images=['card-a'],question='VALUE后面的数值和单位是什么？',answer='18 ML',task='exact_value',group='card-a-family',split='demo'),
        dict(id='QB1',images=['card-b'],question='图卡编号是什么？',answer='B2',task='exact_id',group='card-b-family',split='heldout'),
        dict(id='QB2',images=['card-b'],question='DETAIL后面的小字数字是什么？',answer='43',task='exact_detail',group='card-b-family',split='heldout'),
        dict(id='QM1',images=['card-a','card-b'],question='第二张图卡的编号是什么？',answer='B2',task='image_order',group='card-a+card-b',split='diagnostic_only'),
        dict(id='QM2',images=['card-b','card-a'],question='第二张图卡的编号是什么？',answer='A1',task='image_order',group='card-a+card-b',split='diagnostic_only'),
    ])
    cases=[];expected={}
    def case(key,kind,inputs,outputs):
        cases.append(dict(id=key,kind=kind,input=inputs));expected[key]=outputs
    for key,h,w,mn,mx,oh,ow in [
        ('Q01',224,224,784,50176,224,224),('Q02',56,84,784,50176,56,84),
        ('Q03',84,56,784,50176,84,56),('Q04',70,70,784,50176,56,56),
        ('Q05',98,98,784,50176,112,112),('Q06',448,896,784,50176,140,308),
        ('Q07',448,896,784,200704,308,616),('Q08',896,448,784,200704,616,308),
        ('Q09',1,200,3136,1003520,28,812)]:
        assert oh%28==ow%28==0 and mn<=oh*ow<=mx
        case(key,'qwen_geometry',dict(height=h,width=w,min_pixels=mn,max_pixels=mx),
             dict(status='ok',height=oh,width=ow,grid_thw=[1,oh//14,ow//14],visual_tokens=oh*ow//784,boundary_tokens=2))
    for key,patch,code in [
        ('E01',dict(height=0),'invalid_dimension'),('E02',dict(width=True),'invalid_dimension'),
        ('E03',dict(height=70.5),'invalid_dimension'),('E04',dict(height=1,width=201),'aspect_ratio_exceeded'),
        ('E05',dict(min_pixels=3136,max_pixels=784),'invalid_pixel_budget'),
        ('E06',dict(height=28,width=5600,min_pixels=784,max_pixels=784),'resize_budget_exceeded')]:
        inputs=dict(height=56,width=84,min_pixels=784,max_pixels=50176);inputs.update(patch)
        case(key,'qwen_geometry',inputs,dict(status='rejected',code=code))
    for key,w,h,cols,rows,thumb in [
        ('I01',800,1300,2,3,True),('I02',448,448,1,1,True),('I03',896,896,2,2,True),
        ('I04',1344,1344,3,3,True),('I05',896,448,2,1,True),('I06',448,896,1,2,True),
        ('I07',633,633,1,1,True),('I08',634,634,2,2,True),('I09',896,448,2,1,False)]:
        count=cols*rows+int(thumb and cols*rows>1)
        boxes=[[x*448,y*448,(x+1)*448,(y+1)*448] for y in range(rows) for x in range(cols)]
        case(key,'internvl_geometry',dict(width=w,height=h,max_tiles=12,thumbnail=thumb),
             dict(status='ok',grid=[cols,rows],canvas=[cols*448,rows*448],local_views=cols*rows,
                  views=count,visual_tokens=count*256,local_boxes=boxes,thumbnail_index=cols*rows if count>cols*rows else None))
    base=dict(images=['coord-a','coord-b'],slots=['coord-a','coord-b'],text='第二张卡片的编号是什么？',
              min_pixels=784,max_pixels=50176,context_limit=512,generation_reserve=8,truncation=False)
    for key,patch,code in [
        ('B01',{},None),('B02',dict(images=['coord-b','coord-a'],slots=['coord-b','coord-a']),None),
        ('B03',dict(images=['coord-a','coord-a'],slots=['coord-a','coord-a']),None),
        ('B04',dict(context_limit=60),None),('B05',dict(context_limit=59),'context_budget_exceeded'),
        ('B06',dict(images=['coord-a']),'image_count_mismatch'),
        ('B07',dict(slots=[]),'image_count_mismatch'),
        ('B08',dict(slots=['coord-b','coord-a']),'image_order_mismatch'),
        ('B09',dict(text='<|placeholder|>'),'reserved_marker'),
        ('B10',dict(images=[],slots=[],text='<|image_pad|>'),'reserved_marker'),
        ('B11',dict(truncation=True),'visual_truncation_forbidden'),
        ('B12',dict(context_limit=True),'invalid_context_budget'),
        ('B13',dict(generation_reserve=0),'invalid_context_budget'),
        ('B14',dict(images=['coord-a','unknown'],slots=['coord-a','unknown']),'unknown_image'),
        ('B15',dict(text=''),'invalid_text'),
        ('B16',dict(unexpected=1),'unexpected_field')]:
        inp=dict(base);inp.update(patch)
        exp=dict(status='rejected',code=code) if code else dict(status='ok',input_tokens=52,visual_tokens=12,
            boundary_tokens=4,total_with_reserve=60,image_ids=inp['images'])
        case(key,'input_contract',inp,exp)
    single=[[0,1,2,2,2,2,2,2,5,6],[0,1,2,2,2,3,3,3,5,6],[0,1,2,3,4,2,3,4,5,6]]
    ids=[7,151652]+[151655]*6+[151653,8]
    for key,side in [('S01','none'),('S02','left'),('S03','right')]:
        pad=0 if side=='none' else 3
        pos=[([1]*pad+r if side=='left' else r+[1]*pad) for r in single]
        mask=([0]*pad+[1]*10) if side=='left' else [1]*10+[0]*pad
        seq=([0]*pad+ids) if side=='left' else ids+[0]*pad
        case(key,'positions',dict(input_ids=seq,attention_mask=mask,grids=[[1,4,6]]),
             dict(status='ok',positions=pos,delta=-3-pad,next_position=7))
    # Independently enumerate coordinates, not the implementation's reshape or torch pixel_shuffle.
    patch_rows=[]
    for arr in arrays:
        h,w,_=arr.shape
        for my in range(h//28):
            for mx in range(w//28):
                for py in range(2):
                    for px in range(2):
                        patch_rows.append([int(arr[28*my+14*py+dy,28*mx+14*px+dx,c])
                            for c in range(3) for t in range(2) for dy in range(14) for dx in range(14)])
    merged=[[[100*(2*y+dy)+10*(2*x+dx)+c for dy in range(2) for dx in range(2) for c in range(2)]
              for x in range(3)] for y in range(2)]
    np.savez_compressed(LAB/'reference-arrays.npz',patches=np.array(patch_rows,dtype=np.uint8),
                         merge_v2=np.array(merged,dtype=np.int64),
                         merge_v1=np.array([[merged[y][x] for y in range(2)] for x in range(3)],dtype=np.int64))
    case('P01','patches',dict(images=['coord-a','coord-b']),dict(status='ok',shape=[48,1176],reference='patches'))
    for version in ['v1','v2']:
        case('M0'+str(1 if version=='v1' else 2),'merge',dict(version=version,height=4,width=6,channels=2),
             dict(status='ok',shape=[3,2,8] if version=='v1' else [2,3,8],reference='merge_'+version))
    case('D01','detail_collision',dict(images=['stripe-0','stripe-1']),
         dict(status='ok',originals_equal=False,downsampled_equal=True,upsampled_equal=True,output_rgb=[128,128,128]))
    write('cases.json',cases);write('expectations.json',expected)
    old=ROOT/'research/resolution-qwen2-processor-probe-v1/report.json'
    prior=json.loads(old.read_text(encoding='utf-8'))['observations']['input_contract']
    assert len(prior['input_ids'][0])==52
    write('token-reference.json',dict(prompt=prior['prompt'],input_ids=prior['input_ids'][0],
        origin=identity(old),scope='Previously observed exact fixed-tokenizer result; not a hand-derived token oracle. Reused only to fix input-length boundary before the new wrapper exists.'))
    write('input-origin.json',dict(status='authored_before_implementation',created_utc=datetime.now(timezone.utc).isoformat(),
        generator=identity(Path(__file__)),python=sys.version,pillow=PIL.__version__,numpy=np.__version__,
        case_count=len(cases),expected_rejections=sum(v['status']=='rejected' for v in expected.values()),
        original_images=len(assets),external_fonts=False,model_weights=False,
        reference_methods=['Explicit geometry results','Independent nested-coordinate enumeration',
                           'Hand specified 3axis index arrays','Prior fixed-tokenizer measurement52tokens, separately identified'],
        pending='Independent reference acceptance before implementation; no Lab101 run yet.'))
    files=sorted(p for p in LAB.rglob('*') if p.is_file())
    write('input-freeze.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),files=[identity(p) for p in files],
        implementation_absent=True,scope='Input assets/specifications/expectations only; not lab execution.'))
    print(json.dumps(dict(cases=len(cases),images=len(assets),frozen_files=len(files),
                         rejections=sum(v['status']=='rejected' for v in expected.values())),ensure_ascii=False))


if __name__=='__main__':
    main()
