"""Verify the first part's evidence links, content versions and selected numerical answers."""
import json
from hashlib import sha256
from pathlib import Path
import re

HERE=Path(__file__).resolve()
ROOT=HERE.parents[2]


def load(path):
    return json.loads(path.read_bytes())


def verify():
    site=load(HERE.with_name(HERE.stem+'-site.json'))
    for name,expected in site['inputs'].items():
        assert sha256((ROOT/name).read_bytes()).hexdigest()==expected,name
    token=load(HERE.with_name(HERE.stem+'-tokens.json'))
    assert token['export']==site['inputs']['docs/.vitepress/theme/data/token-examples.json']
    assert token['sha256']=='c24618a1b3e6a38167beff1c72cffd126c3a66254347304b50547d12c5f25624'
    assert token['counts']==[[6,18,6],[13,13,4],[12,22,7],[5,5,1],[6,6,1],[3,11,8],[1,2,1],[2,3,1]]
    assert site['fixtureOnly'] and site['released'] and not site['uploaded'] and not site['errors']
    assert len(site['visits'])==32 and len(site['screens'])==4 and len(site['cases'])==24
    for w in [320,1280]:
        for px in [17,22]:
            assert sorted(k for width,k,n,overflow in site['visits'] if (width,n)==(w,px) and overflow<=1)==list(range(101,109))
            assert [(a,b) for width,n,a,b,_,x,h in site['cases'] if (width,n)==(w,px) and x<=1 and h>=44]==[
                ('Python','Python'),('Python','数学'),('数学','数学'),('数学','Python'),('数学','英语'),('数学','。')]

    catalog=load(ROOT/'docs/.vitepress/theme/data/catalog.json')
    expected=[]
    for r in sorted((x for x in catalog if x['kind']=='course' and 101<=x['order']<=108),key=lambda x:x['order']):
        name='docs/zh-cn/'+r['slug']+'.md'
        assert name in site['inputs']
        text=(ROOT/name).read_text('utf8')
        goals=[s[4:] for s in text.split('goals:\n',1)[1].split('\nsources:',1)[0].splitlines()]
        assert goals==r['goals']
        expected.extend((str(r['order'])+'.'+str(i+1),'../../'+name) for i in range(len(goals)))
    review=HERE.with_suffix('.md').read_text('utf8')
    rows=re.findall(r'^\| \[(\d+\.\d+)\]\(([^)]+)\) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$',review,re.M)
    assert len(rows)==31 and [(key,url) for key,url,*_ in rows]==expected
    for key,url,phrase,task,answer in rows:
        text=(HERE.parent/url).read_text('utf8')
        assert phrase in text and len(task)>=9 and len(answer)>14,(key,phrase,task)
    for url in re.findall(r'\]\(([^)]+)\)',review):
        assert url.startswith('https://') or (HERE.parent/url).is_file(),url
    # Evaluate the counterexamples independently from the front-end implementation.
    rules=[lambda x:{1:2,2:4}.get(x,0),lambda x:2*x,lambda x:2*x+(x-1)*(x-2)]
    errors=lambda xs:[sum((f(x)-2*x)**2 for x in xs)/len(xs) for f in rules]
    assert errors([1,2])==[0,0,0] and errors([3,4])==[50,0,20]
    assert [100-((10-tp)+(flagged-tp)) for flagged,tp in [(0,0),(12,8)]]==[90,94]
    groups=[{1,2},{2,3}]
    assert [2+8,2+len(groups[0]),2+len(set.union(*groups)),len({2})]==[10,4,5,1]
    assert 30532122624*2==61064245248
    print('8 lessons,',len(rows),'goals, 8 tokenizer rows, 32 page checks, 24 prefix checks')


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    verify()
