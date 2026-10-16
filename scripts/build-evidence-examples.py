"""Export reviewed Lab103 materials and retained results, without rerunning experiments."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/103-visual-evidence'
PUBLIC=ROOT/'docs/public/labs/103-evidence'
OUTPUT=ROOT/'docs/.vitepress/theme/data/visual-evidence-examples.json'
used={}


def identity(path):
    raw=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    used[path.relative_to(ROOT).as_posix()]=identity(path)
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    freeze=read(LAB/'inputs-v1/freeze.json')
    for entry in freeze['files']+freeze['bindings']:
        assert identity(ROOT/entry['path'])==entry
    spec=read(LAB/'author-spec-v1.json')
    assets=read(LAB/'inputs-v1/assets.json')
    descriptions={
        'S01-base':'从左到右是红圆、蓝方形、绿三角；均完整可见。',
        'S01-change':'从左到右是蓝圆、蓝方形、绿三角；均完整可见。',
        'S01-side':'外框变绿；内框仍是红圆、蓝方形、绿三角。',
        'S01-witness':'内框没有圆，右侧是蓝方形和绿三角。',
        'S01-mask':'内框左侧为不透明灰块，右侧可见蓝方形和绿三角。',
        'S02-base':'红圆在左，蓝方形在右，两者完整可见。',
        'S02-change':'蓝方形在左，红圆在右，两者完整可见。',
        'S02-side':'外框变绿；红圆仍在蓝方形左侧。',
        'S02-witness':'绿圆在左，蓝方形在右；没有红圆。',
        'S02-mask':'左侧为不透明灰块，右侧可见蓝方形；蓝方形右边区域没有红圆。',
        'S03-base':'上方横排三个完整红圆，下方一个蓝方形。',
        'S03-change':'上方左侧和中间各一个红圆，右侧空白；下方蓝方形。',
        'S03-side':'上方仍为三个完整红圆，下方方形变绿。',
        'S03-mask':'上方左侧和中间两个红圆完整可见，右侧为灰块；下方蓝方形。',
        'S04-base':'两行文字：上行A=12，下行B=21。',
        'S04-change':'两行文字：上行A=21，下行B=21。',
        'S04-side':'外框变绿；上行A=12，下行B=21。',
        'S04-mask':'上行位置被不透明灰块遮住；下行完整可见B=21。',
        'S05-base':'两根蓝柱A、B，共同零基线；刻度从0至60，每格10，A=30，B=50。',
        'S05-change':'两根蓝柱A、B，共同零基线；刻度每格10，A=50，B=30。',
        'S05-side':'两柱变橙色；刻度每格10，A=30，B=50。',
        'S05-witness':'两根蓝柱的高度与原图相同；刻度从0至120，每格20，A=60，B=100。',
        'S05-mask':'纵轴刻度文字被灰块遮住；两根蓝柱和共同基线可见，B比A高。',
        'S06-A':'一张文字卡，标有A=12。',
        'S06-B':'一张文字卡，标有B=21。',
    }
    descriptions['S01-bytes']=descriptions['S01-base']
    for fid in ['S01','S02','S03','S04','S05']:
        descriptions[fid+'-mask-witness']=descriptions[fid+'-mask']
    assert set(descriptions)=={a['id'] for a in assets}
    PUBLIC.mkdir(parents=True,exist_ok=True)
    images={}
    for asset in assets:
        source=LAB/'inputs-v1'/asset['path'];target=PUBLIC/(asset['id']+'.png')
        assert identity(source)==asset['identity']
        raw=source.read_bytes();target.write_bytes(raw)
        used[source.relative_to(ROOT).as_posix()]=identity(source)
        images[asset['id']]=dict(url='/labs/103-evidence/'+target.name,alt=descriptions[asset['id']],original=asset['identity'],published=identity(target),rgb_sha256=asset['decoded_rgb_sha256'],allowed_model_input=asset['allowed_input'])
    path=LAB/'inputs-v1/records.jsonl';used[path.relative_to(ROOT).as_posix()]=identity(path)
    records={row['id']:row for row in map(json.loads,path.read_text(encoding='utf-8').splitlines())}
    families=[dict(id=f['id'],title=f['title'],questions=f['questions'],conditions=list(f['gold'])) for f in spec['families']]
    witnesses=read(LAB/'inputs-v1/witnesses.json')
    alternatives={'S01':('yes','no','遮挡下有圆或无圆；未遮的绿三角仍可判断。'),'S02':('yes','no','遮挡左侧红圆或绿圆；蓝方右侧完整可见，仍可回答没有红圆。'),'S03':(3,2,'原件总数不同；两种遮挡图都完整看见两个红圆。'),'S04':(12,21,'A的值不同；未遮的B仍是21。'),'S05':(30,60,'刻度倍率不同；B比A高的视觉关系仍然可见。')}
    for w in witnesses:
        row=records[w['family']+'-Q1-mask']
        w.update(question=row['question'].splitlines()[-1],answers=list(alternatives[w['family']][:2]),note=alternatives[w['family']][2],gold=row['gold'],reference_kind='authored witness interpretation, not model output')
    legacy_cases=read(ROOT/'research/evidence-pope-probe-v1/author-cases.json')['parser_cases']
    legacy_report=read(ROOT/'research/evidence-pope-probe-v1/results/report.json')
    observed={r['id']:r['actual'] for r in legacy_report['results'] if r['id'].startswith('P')}
    legacy=[dict(**case,actual=observed[case['id']]) for case in legacy_cases]
    contract=read(LAB/'evaluation-cases-v1.json')
    scores=[]
    labels=['标准答案校验','全部回答yes','全部回答no','全部回答unknown','没有预测','五种失败的混合例']
    for i,label in enumerate(labels,1):
        scored=read(LAB/f'results/cpu-contract-v1/A{i:02}-scores.json')
        scores.append(dict(id=f'A{i:02}',label=label,summary=scored['summary'],groups=scored['groups'],edges=scored['edges'],rows=[dict(id=r['id'],state=r['state'],answer=r['answer'],correct=r['correct'],success=r['success'],raw_text=r['prediction']['raw_text'] if r['prediction'] else None,finish_reason=r['prediction']['finish_reason'] if r['prediction'] else None) for r in scored['rows']]))
    processor=read(LAB/'results/processor-v1/report.json')
    check={r['id']:r for r in processor['results']}
    pspec=read(LAB/'processor-spec-v1.json')
    batch=read(LAB/'results/processor-v1/mixed-batch/trace.json')
    decoded=read(LAB/'results/processor-v1/decoder-fixtures/D02.json')['actual']
    batch_rows=[]
    for key,row,new in zip(pspec['matrix']['batch_ids'],batch['rows'],decoded,strict=True):
        batch_rows.append(dict(id=key,length=row['input_tokens'],padding=row['padding'],images=records[key]['image_order'],patch_intervals=[im['patch_interval'] for im in row['image_occurrences']],visual_tokens=row['visual_tokens'],rope_delta=row['rope_delta'],input_width=new['input_width'],new_ids=new['new_ids'],text=new['raw_text'],generated_tokens=new['generated_tokens']))
    selected={}
    for key in ['S01-Q1-base','S01-Q1-bytes','S06-Q1-base','S06-Q1-change','S06-Q1-repeat','S04-Q1-no_image','S04-Q1-base','S05-Q1-base']:
        selected[key]=read(LAB/'results/processor-v1/low'/key/'trace.json')
    caption=[
        dict(id='original',label='三条原描述',rows=[dict(text='有圆、方形和三角形',mentions=['圆','方形','三角形'],unsupported=['三角形']),dict(text='有圆',mentions=['圆'],unsupported=[]),dict(text='这是一张图',mentions=[],unsupported=[])]),
        dict(id='omit',label='删掉空泛描述',rows=[dict(text='有圆、方形和三角形',mentions=['圆','方形','三角形'],unsupported=['三角形']),dict(text='有圆',mentions=['圆'],unsupported=[])]),
        dict(id='repeat',label='重复一次错误对象',rows=[dict(text='有圆、方形、三角形；三角形就在旁边',mentions=['圆','方形','三角形','三角形'],unsupported=['三角形','三角形']),dict(text='有圆',mentions=['圆'],unsupported=[]),dict(text='这是一张图',mentions=[],unsupported=[])]),
        dict(id='empty',label='全部只说“这是一张图”',rows=[dict(text='这是一张图',mentions=[],unsupported=[]) for _ in range(3)])]
    judges=[dict(id='correct',label='短答、读数与比较都对',question='A和B对应的整数相同吗？',reference='不同；A=12，B=21。',answer='不同，因为A=12、B=21。',short=True,reason=True,region=True,boxes=['A','B']),dict(id='reason',label='短答正确，两个读数错',question='A和B对应的整数相同吗？',reference='不同；A=12，B=21。',answer='不同，因为A=10、B=30。',short=True,reason=False,region=True,boxes=['A','B']),dict(id='comparison',label='读数正确，比较结论错',question='A和B对应的整数相同吗？',reference='不同；A=12，B=21。',answer='相同，因为A=12、B=21。',short=False,reason=False,region=True,boxes=['A','B']),dict(id='region',label='B的数字正确，却框到了A',question='B对应的整数是多少？',reference='B=21。',answer='B=21，依据框出的A行。',short=True,reason=False,region=False,boxes=['A'])]
    data=dict(version=1,scope='Reviewed authored teaching materials and retained CPU results; no browser model execution.',families=families,records=records,images=images,witnesses=witnesses,groups=read(LAB/'inputs-v1/groups.json'),edges=read(LAB/'inputs-v1/edges.json'),caption=caption,legacy_parser=legacy,finite_parser_cases=contract['parser'],scores=scores,judges=judges,processor=dict(budgets=pspec['budgets'],matrix=pspec['matrix'],checks=check,batch=dict(width=223,rows=batch_rows),selected=selected,metadata=processor['backend']),sources=list(used.values()))
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(output=identity(OUTPUT),images=len(images),records=len(records),sources=len(used)),ensure_ascii=False))


if __name__=='__main__':
    main()
