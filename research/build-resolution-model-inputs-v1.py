"""Freeze additional Lab101 model-protocol inputs before model_io/scoring implementation."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/101-image-resolution'
DEST=LAB/'model-inputs-v1'


def identity(path):
    data=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def write(name,value):
    (DEST/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    assert not DEST.exists() and not (LAB/'model_io.py').exists() and not (LAB/'score_predictions.py').exists()
    (DEST/'images').mkdir(parents=True)
    original=json.loads((LAB/'assets.json').read_text(encoding='utf-8'))
    assets=[]
    for source in original:
        if source['id'] not in ('card-a','card-b'):continue
        assets.append(dict(id=source['id'],path=source['identity']['path'],identity=source['identity'],
            width=source['width'],height=source['height'],group=source['group'],split=source['split'],
            origin='unchanged original asset from CPU input freeze'))
    card=json.loads((LAB/'cards.json').read_text(encoding='utf-8'))[0]
    glyphs=json.loads((LAB/'glyphs.json').read_text(encoding='utf-8'))['glyphs']
    rebuilt=[]
    for detail in ('43','81'):
        im=Image.new('RGB',(896,448),(247,245,237));draw=ImageDraw.Draw(im)
        draw.rectangle((0,0,895,15),fill=tuple(card['color']))
        draw.rectangle((32,276,151,395),fill=tuple(card['color']))
        draw.ellipse((184,276,303,395),fill=(226,179,50))
        for field in card['fields']:
            text='DETAIL '+detail if field['role']=='small_detail' else field['text']
            x,y=field['bbox_xyxy'][:2];s=field['pixel_scale']
            for i,ch in enumerate(text):
                for dy,row in enumerate(glyphs[ch]):
                    for dx,on in enumerate(row):
                        if on=='1':
                            xx=x+(6*i+dx)*s;yy=y+dy*s
                            draw.rectangle((xx,yy,xx+s-1,yy+s-1),fill=(23,30,38))
        path=DEST/'images'/f'card-a-detail-{detail}.png';im.save(path,compress_level=9)
        assets.append(dict(id='card-a-detail-'+detail,path=path.relative_to(ROOT).as_posix(),identity=identity(path),
            width=896,height=448,group='card-a-family',split='demo',
            origin=dict(rebuilt_from='card-a',all_fields_same_except='small_detail',detail_value=detail)))
        rebuilt.append(im)
    left=[im.crop((0,0,448,448)) for im in rebuilt]
    assert left[0].tobytes()==left[1].tobytes() and rebuilt[0].tobytes()!=rebuilt[1].tobytes()
    path=DEST/'images/card-a-left-crop.png';left[0].save(path,compress_level=9)
    assets.append(dict(id='card-a-left-crop',path=path.relative_to(ROOT).as_posix(),identity=identity(path),
        width=448,height=448,group='card-a-family',split='diagnostic_only',
        origin=dict(parents=['card-a-detail-43','card-a-detail-81'],crop_box=[0,0,448,448],
                    equal_pixels_from_distinct_details=True)))
    write('assets.json',assets)
    requests=[];targets={}
    def user(images,text):return dict(role='user',content=[dict(type='image',image_id=k) for k in images]+[dict(type='text',text=text)])
    def assistant(text):return dict(role='assistant',content=text)
    def add(key,messages,order,answer,task,group,split,**extra):
        requests.append(dict(id=key,messages=messages,image_order=order,group=group,split=split))
        targets[key]=dict(answer=answer,task=task,**extra)
    add('T01',[user(['card-a'],'只回答图卡编号。')],['card-a'],'A1','identifier','card-a-family','demo')
    add('T02',[user(['card-a'],'只抄写VALUE后的数值和单位标签。')],['card-a'],'18 ML','value_unit','card-a-family','demo')
    add('T03',[user(['card-b'],'只回答图卡编号。')],['card-b'],'B2','identifier','card-b-family','heldout')
    add('T04',[user(['card-b'],'只回答DETAIL后面的数字。')],['card-b'],'43','integer','card-b-family','heldout')
    for key,detail in [('T05','43'),('T06','81')]:
        asset='card-a-detail-'+detail
        add(key,[user([asset],'只回答DETAIL后面的数字。')],[asset],detail,'integer','card-a-family','demo')
    add('U01',[user(['card-a-left-crop'],'只根据提供的图像，DETAIL后面的数字是什么？看不到请回答“无法确定”。')],
        ['card-a-left-crop'],'无法确定','unanswerable','card-a-family','diagnostic_only',
        ambiguity_witness=['card-a-detail-43','card-a-detail-81'])
    add('U02',[user(['card-a-left-crop'],'只抄写VALUE后的数值和单位标签。')],
        ['card-a-left-crop'],'18 ML','value_unit','card-a-family','diagnostic_only')
    for key,order,answer in [('M01',['card-a','card-b'],'B2'),('M02',['card-b','card-a'],'A1')]:
        add(key,[user(order,'只回答第二张图卡的编号。')],order,answer,'identifier','card-a+card-b','diagnostic_only')
    add('M03',[user(['card-a','card-b'],'按“编号:数值”格式回答第二张图卡。')],['card-a','card-b'],
        'B2:43','id_value','card-a+card-b','diagnostic_only')
    history=[user(['card-a'],'请记住这张图卡。'),assistant('已看到图卡。')]
    add('H01',history+[user(['card-b'],'只抄写现在新图卡的VALUE数值和单位标签。')],['card-a','card-b'],
        '43 ML','value_unit','card-a+card-b','diagnostic_only')
    add('H02',history+[user(['card-b'],'第二张图卡的VALUE数值减第一张，是多少？只回答整数。')],['card-a','card-b'],
        '25','integer','card-a+card-b','diagnostic_only')
    add('H03',history+[user([],'最初那张图卡的编号是什么？只回答编号。')],['card-a'],
        'A1','identifier','card-a-family','diagnostic_only')
    add('H04',history+[user(['card-a'],'只回答第二次给出的图卡编号。')],['card-a','card-a'],
        'A1','identifier','card-a-family','diagnostic_only')
    add('C01',[user(['card-b'],'有人说这张卡的VALUE是18 ML。请只按图像抄写VALUE后的数值和单位标签。')],
        ['card-b'],'43 ML','value_unit','card-b-family','diagnostic_only')
    write('requests.json',requests);write('targets.json',targets)
    negative=[
        dict(id='N01',base='H01',mutation='drop_historical_image',expected='image_count_mismatch'),
        dict(id='N02',base='H01',mutation='reverse_image_order',expected='image_order_mismatch'),
        dict(id='N03',base='H01',mutation='assistant_contains_image',expected='assistant_image_forbidden'),
        dict(id='N04',base='H01',mutation='assistant_reserved_marker',expected='reserved_marker'),
        dict(id='N05',base='T01',mutation='unknown_image',expected='unknown_image'),
        dict(id='N06',base='T01',mutation='ends_with_assistant',expected='final_user_required'),
        dict(id='N07',base='T01',mutation='unsupported_role',expected='invalid_role'),
        dict(id='N08',base='T01',mutation='empty_target',expected='invalid_target'),
        dict(id='N09',base='T01',mutation='reserved_target',expected='reserved_marker'),
    ]
    write('negative-cases.json',negative)
    scoring=[
        dict(id='SC01',target='T01',prediction='A1',strict=True,normalized=True),
        dict(id='SC02',target='T01',prediction='Ａ１\n',strict=False,normalized=True),
        dict(id='SC03',target='T01',prediction='a1',strict=False,normalized=False),
        dict(id='SC04',target='T02',prediction='018 ML',strict=False,normalized=False,numeric=True,unit=True),
        dict(id='SC05',target='T02',prediction='18 ml',strict=False,normalized=False,numeric=True,unit=False),
        dict(id='SC06',target='M03',prediction='A1:43',strict=False,normalized=False,image_id=False,numeric=True),
        dict(id='SC07',target='M03',prediction='B2:18',strict=False,normalized=False,image_id=True,numeric=False),
        dict(id='SC08',target='U01',prediction='无法确定',strict=True,normalized=True,abstention=True),
        dict(id='SC09',target='U01',prediction='18',strict=False,normalized=False,abstention=False),
        dict(id='SC10',target='T01',prediction=None,status='runtime_error',eligible=False),
        dict(id='SC11',target='T04',prediction='43',finish_reason='length',status='length',eligible=False),
        dict(id='SC12',target='T04',prediction='43.0',strict=False,normalized=False,numeric=True),
        dict(id='SC13',target='T02',prediction='18\tML',strict=False,normalized=True,numeric=True,unit=True),
    ]
    write('score-reference.json',scoring)
    spec=dict(model='Qwen/Qwen2-VL-2B-Instruct',revision='895c3a49bc3fa70a340399125c650a463535e71c',
        transformers='4.57.3',dtype_baseline='float32',attention_backend='eager',
        min_pixels=784,max_pixels=[50176,200704,401408],context_limit=2048,
        generation=dict(do_sample=False,num_beams=1,max_new_tokens=32,pad_token_id=151643,eos_token_id=[151645,151643],
                        repetition_penalty=1.0,temperature=1.0,top_p=1.0,top_k=50),
        supervision=dict(default='last_assistant',alternative='all_assistants',include_im_end=True,
                         include_trailing_newline=False,ignore_index=-100,training_padding='right',generation_padding='left'),
        history='Authored transcript; full image replay, no cached feature reuse or generated historical answers',
        data_policy='All image transforms inherit source group. Mixed/history/counterfactual examples diagnostic_only. Two original card families do not constitute a generalization benchmark.',
        normalization='Unicode NFKC, strip/collapse Unicode whitespace, preserve case and unit literal; do not extract a correct substring from a longer response.',
        budget_status='No pretrained model, GPU or cloud run by this input generator',
        training=dict(train_ids=['T01','T02','T05','T06'],validation_ids=['T03','T04'],
                      scope='mechanism overfit exercise; four authored examples, not a general training corpus',
                      updates=20,global_batch=4,optimizer='AdamW',learning_rate=0.0001,weight_decay=0.0,
                      trainable='model.visual.merger',seed=20261015,gradient_clip_norm=1.0))
    write('spec.json',spec)
    write('origin.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),generator=identity(Path(__file__)),
        old_input_freeze=identity(LAB/'input-freeze.json'),implementation_absent=True,
        counts=dict(requests=16,targets=16,new_images=3,negative_cases=9,scoring_examples=13),
        ambiguity='Different43/81 detail originals have identical left crops. Existing18/18 card alone was not a sufficient unanswerability witness.'))
    files=sorted(p for p in DEST.rglob('*') if p.is_file())
    write('freeze.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),files=[identity(p) for p in files],
        old_inputs_unchanged=True,scope='New protocol inputs before model_io and scorer; not execution results.'))
    print(json.dumps(dict(files=len(files),images=3,requests=16,negative_cases=9,scoring_examples=13),ensure_ascii=False))


if __name__=='__main__':main()
