"""Verify the original classroom example and the conditions transcribed in linked study notes.
The saved pages are data only; no student or instructor program is executed here.
"""
from hashlib import sha256
import ast
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REPO='datawhalechina/learn-python-the-smart-way-v2'
PIN='9c683d7209e03a55fe6fba55a713c4cbfbd855f3'
COURSE=ROOT/'.references'/REPO
NOTES=ROOT/'.references/p2s-notes-20261227/chapters.json'
OUTPUT=HERE.parent/'manifests/p2s-conditions-20261227.json'


def sha(raw):
    return sha256(raw).hexdigest()


def meta(p):
    return dict(path=p.relative_to(COURSE).as_posix(),sha256=sha(p.read_bytes()))


def inspect():
    f=COURSE/'docs/Notes/note.md'
    g=COURSE/'docs/Schedule/schedule.md'
    h=COURSE/'slides/chapter_4-Conditionals.ipynb'
    assert meta(h)['sha256']=='2a2fa72c603e54c7210959dde08cc016960ea129affc4a3a3fb0e112cb53c819'
    urls=re.findall(r'https://pickle-diamond-3e3\.notion\.site/[^\s)]+',f.read_text('utf8'))
    assert len(urls)==7
    schedule=g.read_text('utf8').splitlines()
    homework=[re.search(r'hydro\.ac/d/datawhale_p2s/homework/([a-f0-9]{24})',r)[1] for r in schedule[6:12]]
    assert len(set(homework))==6 and h.name in schedule[9]
    pages=json.loads(NOTES.read_bytes())
    assert [x['url'] for x in pages]==urls[1:]
    report=[]
    for i,p in enumerate(pages,1):
        t=p['body']
        assert f'CHAPTER {i}' in p['title']
        hits=[x for x in homework if x.lower() in t.lower()]
        assert not hits and not re.search(r'hydro\.ac|vijos\.org',t,re.I)
        report.append(dict(chapter=i,source=p['url'],asOf=p['asOf'],textSha256=sha(t.encode()),
                           imageTags=t.count('<image '),assignmentIds=hits))
    d=json.loads(h.read_bytes())['cells']
    assert len(d)==67 and d[41]['cell_type']=='markdown'
    exercise=''.join(d[41]['source'])
    assert '1-2 个整数' in exercise and '随堂练习' in exercise and '425' not in exercise and '452' not in exercise
    sample,answer=re.findall(r'^> (.*)$',exercise,re.M)
    assert sample.strip()=='500 430' and answer.strip()=='Yes'
    a,b=map(int,sample.split())
    section=pages[3]['body'].split('随堂练习')[1].split('</toggle>')[0]
    assert section.count('> 500 430')==section.count('> Yes')==2
    codes=re.findall(r'```py\n(.*?)\n```',section,re.S)
    functions=[x for x in codes if x.startswith('def IsGraduate(')]
    assert len(functions)==3
    tests=[]
    for code in functions:
        tree=ast.parse(code)
        comp=[n for n in ast.walk(tree.body[0]) if isinstance(n,ast.Compare)]
        assert len(comp)==2
        pairs={}
        for node in comp:
            assert isinstance(node.ops[0],ast.GtE) and len(node.ops)==len(node.comparators)==1
            pairs[node.left.id]=node.comparators[0].value
        tests.append([pairs['cet4'],pairs['cet6']])
    assert tests==[[425,452],[425,425],[425,425]]
    def nested(u,v,thresholds):
        first,second=thresholds
        if u>=first:
            if v>=second:return True
        return False
    def combined(u,v,thresholds):
        first,second=thresholds
        return u>=first and v>=second
    outcomes=[fun(a,b,threshold) for fun,threshold in zip([nested,combined,combined],tests)]
    assert outcomes==[False,True,True]
    # A chosen integer test grid, no claim about actual test data or score policies.
    changed=0
    for x in range(711):
        for y in range(711):
            for thresholds in tests[:2]:assert nested(x,y,thresholds)==combined(x,y,thresholds)
            diff=nested(x,y,tests[0])!=combined(x,y,tests[1])
            assert diff==(x>=425 and 425<=y<452)
            changed+=diff
    assert changed==286*27
    assert 'if " " in cet:' in functions[-1] and 'cet6 = None' in functions[-1]
    def short(line):
        try:
            if ' ' in line:u,v=map(float,line.split())
            else:u,v=float(line),None
            return combined(u,v,tests[-1])
        except (TypeError,ValueError) as e:return type(e).__name__
    checks=[short(s) for s in ('424','424 ','425','500 430','500\t430','500 424')]
    assert checks==[False,'ValueError','TypeError',True,'ValueError',False]
    return dict(repository=REPO,commit=PIN,originals=[meta(p) for p in [f,g,h]],pages=report,
                classCell=41,exerciseSha256=sha(section.encode()),functionSha256=[sha(x.encode()) for x in functions],
                sample=[a,b],expected=answer.strip(),conditions=tests,recomputed=outcomes,
                grid=dict(inputs=711**2,conditionChanges=changed,equivalentRewrites=2*711**2),
                spacingAndMissing=checks,sourceExecuted=False,officialHomeworkRecovered=False,
                script=sha(Path(__file__).read_bytes()))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    report=inspect()
    print(report['grid'],report['spacingAndMissing'])
    data=(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode()
    if OUTPUT.exists():assert OUTPUT.read_bytes()==data
    else:
        with OUTPUT.open('xb') as target:target.write(data)
