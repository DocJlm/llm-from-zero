"""Exercise local production HTML through Playwright CLI and run the archive it downloaded."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,digest,read,write

BUNDLE=import_module('part17-lab123-bundle')
BASE='http://127.0.0.1:4267/llm-from-zero/zh-cn'
ENTRY=BASE+'/course/17-independent-research/assistant-research-project'
GUIDE=BASE+'/labs/assistant-research'
SHOTS=ROOT/'output/playwright/part17-assistant'
JS=Path(__file__).with_suffix('.js')
ARCHIVES=['123-assistant-research/assistant-research-v1.zip','paragraph-coverage/paragraph-coverage.zip']


def expectations():
    replay=import_module('part17-lab123-audit')
    data=read(BUNDLE.EXTRACT.OUT)
    packets,scores=replay.trace.analyze(data)
    out=dict(steps={},scopes={},paragraphs=dict(r for d in data['documents'].values() for r in d))
    policies=['atomic','adjacent']
    for split,stats in scores.items():
        numbers={}
        for k in policies:
            numbers[k]={key:' / '.join(map(str,v)) if isinstance(v,list) else v.replace('/',' / ')
                        for key,v in stats[k].items() if key not in ('questions','uses')}
        uses={}
        for k,rows in stats['atomic']['uses'].items():
            uses[k]=[[r['question'],*['有' if r['question'] in {x['question'] for x in stats[m]['uses'][k] if x['present']} else '缺'
                                     for m in policies]] for r in rows]
        changes=[]
        for q,metric in stats['atomic']['questions'].items():
            old,new=metric['found'],stats['adjacent']['questions'][q]['found']
            if old!=new:
                diff,=set(old)^set(new)
                n=len(data['evaluation'][q]['required'])
                changes.append(dict(key=q,id=diff,counts=f'{len(old)}/{n} → {len(new)}/{n}'))
        out['scopes'][split]=dict(numbers=numbers,uses=uses,changes=changes)
    for qid,ref in data['evaluation'].items():
        wanted=ref['required']
        out['steps'][qid]={}
        for k in policies:
            ids=[]
            size=0
            states=[]
            for i,row in enumerate([None]+packets[k][qid]['decisions']):
                if i==0:
                    text='移动滑块，查看第一组要占多少段和字节。'
                elif row['status']=='after_budget_cut':
                    text='前面已有一组超限，后续不再尝试装入。'
                else:
                    n,b=row['would_need']
                    count='段数够用' if n<=8 else f'超过上限{n-8}段'
                    amount='字节够用' if b<=1200 else f'超过上限{b-1200}字节'
                    text=(f"第{i}组如果整组放入段数{len(ids)}+{len(row['fresh'])}={n}，{count}"
                          f"字节{size}+{row['fresh_text_utf8']}={b}，{amount}")
                    if row['status']=='budget_exceeded':
                        text+='这一组没有放入。上方仍是已保留的数量。'
                    elif row['status']=='duplicate':
                        text+='这些段都已经在包里，不再次占用额度。'
                    else:
                        ids+=row['fresh']
                        size=b
                covered=len(set(wanted)&set(ids))
                states.append(dict(position=str(i),items=len(ids),bytes=size,cost=text,
                                   coverage=f'{covered} / {len(wanted)}' if wanted else '不适用',decisionCount=i))
            out['steps'][qid][k]=states
    return out


def browser(cli,temp,width,theme):
    work=(temp/str(width)).resolve()
    work.mkdir(exist_ok=True,parents=True)
    SHOTS.mkdir(exist_ok=True,parents=True)
    config=dict(entry=ENTRY,guide=GUIDE,width=width,theme=theme,
                shots=SHOTS.as_posix(),work=work.as_posix(),records=expectations(),
                paths=[Path(a).name for a in ARCHIVES])
    path=work/'run.js'
    path.write_text(JS.read_text(encoding='utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
    cmd=['node',cli,'-s=para123-'+str(width)]
    try:
        subprocess.run(cmd+['open',ENTRY],check=True,capture_output=True,timeout=120)
        snap=subprocess.run(cmd+['--raw','snapshot'],capture_output=True,check=True,timeout=60)
        (work/'initial.txt').write_bytes(snap.stdout)
        proc=subprocess.run(cmd+['--raw','run-code','--filename',str(path)],capture_output=True,timeout=300)
        (work/'result.log').write_bytes(proc.stdout+b'\n'+proc.stderr)
        if proc.returncode or not proc.stdout.strip().startswith(b'{'):
            raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[:1600])
        data=json.loads(proc.stdout)
    finally:
        subprocess.run(cmd+['close'],capture_output=True,timeout=60)
    assert data['errors']==[],data['errors']
    assert (data['totals'],data['seen'],data['changed'],data['positions'])==(12,48,8,336) and data['files']==config['paths']
    files={}
    for name in ARCHIVES:
        file=work/Path(name).name
        public=ROOT/'docs/public/labs'/name
        dist=ROOT/'docs/.vitepress/dist/labs'/name
        assert digest(file)==digest(public)==digest(dist)
        with ZipFile(file) as z:
            assert z.testzip() is None
        files[name]=digest(file)
    assert files[ARCHIVES[0]]==BUNDLE.EXTRACT.V1
    checksum=(ROOT/'docs/.vitepress/dist/labs/paragraph-coverage/SHA256SUMS.txt').read_text().split()
    assert checksum==[files[ARCHIVES[1]],'paragraph-coverage.zip']
    data.update(height=900,capture_height=2400,downloads=files,keyboard_reset=True,checked_costs_and_coverage=True,document_fits=True,
                screenshots={name:digest(SHOTS/name) for name in data.pop('captures')})
    print(width,theme,'OK',flush=True)
    return data


if __name__=='__main__':
    assert __debug__
    work=Path(sys.argv[2])
    views=[browser(sys.argv[1],work,w,theme) for w,theme in [(360,'light'),(1280,'light'),(320,'dark')]]
    assert BUNDLE.EXTRACT.extract(work/'360/assistant-research-v1.zip')==BUNDLE.EXTRACT.OUT.read_bytes()
    actual=BUNDLE.run_archive(work/'360/paragraph-coverage.zip')
    result=dict(build=read(HERE/'part17-lab123-build.json')['commit'],url=ENTRY,guide=GUIDE,
                runner=digest(Path(__file__)),actions=digest(JS),baseline=digest(BUNDLE.DATA),
                views=views,downloaded_exercises=actual)
    write(Path(__file__).with_suffix('.json'),result)
    print('all views, both archives, all 288 selection decisions and coverage verified')
