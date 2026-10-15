"""Export selected saved Lab101 records and original images for the chapter UI."""
import hashlib,json,shutil
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/101-image-resolution'
PUBLIC=ROOT/'docs/public/images/resolution';DATA=ROOT/'docs/.vitepress/theme/data/resolution-examples.json'
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def identity(path):
    b=path.read_bytes();return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
    assert not DATA.exists() and not PUBLIC.exists();PUBLIC.mkdir(parents=True)
    images={};sources={};cases={}
    def note(path):sources[str(path.relative_to(ROOT))]=identity(path)
    def asset(key,path):
        note(path);dest=PUBLIC/(key+'.png');shutil.copyfile(path,dest)
        with Image.open(dest) as im:size=list(im.size)
        images[key]=dict(url='/images/resolution/'+dest.name,width=size[0],height=size[1],source=identity(path),published=identity(dest))
        return key
    for card in ['card-a','card-b']:
        asset(card,LAB/'assets'/(card+'.png'))
        for route in ['fixed-budget','dynamic-budget']:
            asset(card+'-'+route,LAB/'results/development-v1/views'/f'{card}-{route}.png')
        asset(card+'-local-tile',LAB/'results/development-v1/views'/f'{card}-tile-1.png')
        for route in ['original','fixed-budget','dynamic-budget','local-tile']:
            asset(card+'-'+route+'-detail',ROOT/'research/resolution-lab-supplement-v1'/f'{card}-{route}-detail.png')
    for key in ['coord-a','coord-b']:asset(key,LAB/'assets'/(key+'.png'))
    for key in ['card-a-detail-43','card-a-detail-81','card-a-left-crop']:
        asset(key,LAB/'model-inputs-v1/images'/(key+'.png'))
    for key in ['P1','P2']:asset(key,LAB/'document-inputs-v1'/(key+'.png'))
    labels={
        'Q01':'224方图与64视觉位置','Q04':'70方图的中点取偶','Q05':'98方图的中点取偶',
        'Q06':'横图：较低整图预算','Q07':'横图：较高整图预算','Q08':'竖图：较高整图预算',
        'Q09':'比例恰为200的细长图','E06':'输出超过请求预算，外层拒绝',
        'I01':'800×1300：六个局部块加全局图','I02':'单块不再加缩略图','I03':'896方图：四块加全局图',
        'I07':'633方图：面积阈值下方','I08':'634方图：面积阈值上方','I09':'关闭缩略图',
        'S01':'单图无padding','S02':'左侧补三个padding','S03':'右侧补三个padding',
        'B01':'双坐标图与12个视觉位置','B02':'两图与消息顺序一起交换','B03':'同图重复两次',
        'B04':'52+8恰好满足60','B05':'上限降为59','B06':'少了历史对应图片','B08':'仅交换消息图序',
        'B09':'自由文字混入内部标记','B11':'请求截断视觉输入',
    }
    frozen=read(LAB/'cases.json');inputs={x['id']:x for x in frozen};note(LAB/'cases.json')
    for key,label in labels.items():
        file=LAB/'results/development-v1/cases'/key/'trace.json';note(file)
        cases[key]=dict(id=key,label=label,kind=inputs[key]['kind'],input=inputs[key]['input'],result=read(file),source=identity(file))
    document=read(LAB/'document-inputs-v1/spec.json');mapping=read(LAB/'results/document-mapping-v1/report.json')
    for file in [LAB/'document-inputs-v1/spec.json',LAB/'results/document-mapping-v1/report.json']:note(file)
    for item in mapping['checks']:
        key=item['id'];inp=next(x for x in document['mappings']+document['claims'] if x['id']==key)
        cases[key]=dict(id=key,label={'R01':'局部像素框','R02':'同一框的千分坐标','R03':'全局缩略图的千分坐标',
            'R04':'第0局部视图完整范围','R05':'不存在的视图','R06':'越出视图边界','R07':'颠倒的框边界','R08':'第二页的同一局部框',
            'C01':'字与字段都正确','C02':'字正确，却填进VALUE列','C03':'字段正确，却把28抄成23','C04':'字正确，却归到另一页'}[key],
            kind='mapping' if key.startswith('R') else 'association',input=inp,result=item['actual'])
    requests={r['id']:r for r in read(LAB/'model-inputs-v1/requests.json')}
    targets=read(LAB/'model-inputs-v1/targets.json')
    for file in [LAB/'model-inputs-v1/requests.json',LAB/'model-inputs-v1/targets.json']:note(file)
    for key,label in [('M01','A在前、B在后'),('M02','B在前、A在后'),('H01','历史A与新图B'),('H03','新轮无图，仍回放历史A'),('H04','同图在两轮重复')]:
        file=LAB/'results/model-inputs-v1/p50176'/key/'prompt.json';note(file)
        ui_id='prompt-'+key
        cases[ui_id]=dict(id=ui_id,label=label,kind='prompt',input=requests[key],result=read(file),reference_answer=targets[key]['answer'],source=identity(file))
    for key in ['T01','H01','H03']:
        base=LAB/'results/model-inputs-v1/p50176'/key;file=base/'training.json';note(file);note(base/'training.npz')
        with np.load(base/'training.npz',allow_pickle=False) as arrays:
            label_arrays={p:arrays['labels_'+p][0].tolist() for p in ['last_assistant','all_assistants']}
        ui_id='labels-'+key
        cases[ui_id]=dict(id=ui_id,label={'T01':'单轮A1答案','H01':'历史助手与最后43 ML','H03':'没有新图的历史追问'}[key],kind='labels',
            input=requests[key],result=read(file),labels=label_arrays,source=identity(file))
    subset={
        'geometry':['Q01','Q04','Q05','Q06','Q07','Q08','Q09','E06','I01','I02','I03','I07','I08','I09'],
        'mapping':[f'R{i:02d}' for i in range(1,9)],'association':[f'C{i:02d}' for i in range(1,5)],
        'positions':['S01','S02','S03'],
        'images':['prompt-M01','prompt-M02','prompt-H01','prompt-H03','prompt-H04','B01','B02','B03','B04','B05','B06','B08','B09','B11'],
        'labels':['labels-T01','labels-H01','labels-H03'],
    }
    data=dict(origin='Lab101 saved CPU/processor results; UI displays records, never model inference',
        cases=cases,modes=subset,images=images,document=document,
        detail=dict(routes=[dict(id='original',label='原图',visual_tokens=512),dict(id='fixed-budget',label='较低整图预算',visual_tokens=55),
            dict(id='dynamic-budget',label='较高整图预算',visual_tokens=242),dict(id='local-tile',label='保留小字的局部图',visual_tokens=256)],
            note='Original512 is grid arithmetic under the highest saved budget; selected local tile256, whole InternVL image uses3views/768positions.'),
        ambiguity=dict(parents=['card-a-detail-43','card-a-detail-81'],observed='card-a-left-crop',questions=[
            dict(id='U01',text='DETAIL后面的数字是什么？',answer='无法确定'),dict(id='U02',text='VALUE后的数值和单位标签是什么？',answer='18 ML')]))
    DATA.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    out=ROOT/'research/resolution-example-export-v1.json';assert not out.exists()
    out.write_text(json.dumps(dict(status='passed',data=identity(DATA),images=list(images.values()),sources=list(sources.values()),
        case_count=len(cases),modes={k:len(v) for k,v in subset.items()},scope='Selected existing records and copied original images; no new model computation.'),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(data=identity(DATA),cases=len(cases),images=len(images)),ensure_ascii=False))
if __name__=='__main__':main()
