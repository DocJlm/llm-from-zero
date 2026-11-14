"""Replay reader navigation and grade every displayed decision against the independent pair counts."""
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SCRATCH=ROOT/'.references/part08-review'
ENTRY='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/08-data-pretraining/data-provenance'


def verify(ui):
    lab=ROOT/'labs/34-data-pipeline'
    details=json.loads((lab/'outputs/formal-20260920/details.json').read_bytes())
    comparisons={(r['left'],r['right']):r for r in details['comparisons']}
    texts={r['id']:r['text'] for r in details['cleaned']}
    families=json.loads((lab/'data/oracle.json').read_bytes())['duplicate_families']
    pairs=[('r07','r08'),('r01','r09'),('r05','r06')]
    assert {(r['width'],r['index']) for r in ui['states']}=={(w,i) for w in [390,1280] for i in range(3)}
    observations=[]
    for row in ui['states']:
        pair=pairs[row['index']]
        a,b=pair
        assert row['texts']==[rid+texts[rid] for rid in pair]
        strips=[''.join(texts[r].split()) for r in pair]
        a_grams,b_grams=[set(zip(s,s[1:],s[2:])) for s in strips]
        for rid,diff,display in zip(pair,[a_grams-b_grams,b_grams-a_grams],row['exclusive'],strict=True):
            assert display.startswith(rid)
            content=display.removeprefix(rid)
            assert ({tuple(x) for x in content.split(' · ')} if content!='无' else set())==diff
        joined=bool(any(a in f and b in f for f in families))
        inter,union=len(a_grams&b_grams),len(a_grams|b_grams)
        assert (inter,union)==(comparisons[pair]['intersection'],comparisons[pair]['union'])
        assert row['score']==f'共有 {inter} 种三字符片段，合并两边的集合共 {union} 种。相似度为 {100*inter/union:.2f}%。'
        assert len(row['decisions'])==100
        for threshold,text in enumerate(row['decisions'],1):
            matched=inter*100>=union*threshold
            verdict=('检出这对重复记录' if joined else '误把不同记录判为重复') if matched else (
                '漏掉这对重复记录' if joined else '保留了两条不同的记录')
            assert text==f"规则{'连边' if matched else '不连边'}。对照写作时的人工标注：{verdict}。"
        observations.append(dict(pair=pair,width=row['width'],intersection=inter,union=union,
                                 thresholds=100,formal_decision=row['decisions'][84],manual_duplicate=joined))
    assert not ui['errors'] and ui['downloads']==['data-pretraining.zip']
    return observations


if __name__=='__main__':
    SCRATCH.mkdir(parents=True,exist_ok=True)
    args=['node',sys.argv[1],'-s=part08-review']
    def visit(file):
        subprocess.run([*args,'open',ENTRY],cwd=ROOT,capture_output=True,check=True,timeout=90)
        code=(HERE/file).read_text('utf8').replace('ARTIFACT_DIR',json.dumps(SCRATCH.as_posix()))
        p=subprocess.run([*args,'run-code',code],cwd=ROOT,capture_output=True,timeout=520)
        content=p.stdout.decode('utf8','replace').replace('\r\n','\n')
        (SCRATCH/(file+'.log')).write_text(content,encoding='utf8')
        if p.returncode or '### Error' in content or '### Result\n' not in content:
            raise RuntimeError(content[:1500])
        return json.JSONDecoder().raw_decode(content.split('### Result\n')[1].lstrip())[0]
    try:
        nav=visit('course-navigation.js')
        pages=nav['pages']
        assert not nav['errors'] and len(pages)==12
        for a,b in zip(pages[:6],pages[6:],strict=True):
            assert a['number']==b['number'] and a['details']==b['details']
        ui=visit('part08-controls.js')
        cases=verify(ui)
        result=dict(pages=pages,cases=cases,decisions=sum(v['thresholds'] for v in cases),download=ui['downloads'][0],errors=[])
        (HERE/'part08-browser.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print(len(pages),result['decisions'],sum(p['details'] for p in pages[:6]))
    finally:
        subprocess.run([*args,'close'],cwd=ROOT,capture_output=True,timeout=45)
