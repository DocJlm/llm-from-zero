"""Tie the preference lesson, pair exercise and source panel to the current ordinary build."""
from fractions import Fraction
from importlib import import_module
from pathlib import Path
from part17_reader_zip import HERE, ROOT, digest, read, write

anchors = import_module('reading-position-render')
review = anchors.review
STEM = 'feedback-agreement'
COURSE = 'course/10-finetuning/preferences-and-reward-models'
ANCHOR = 'feedback-and-agreement'


def verify():
    names = [HERE/(STEM+suffix+'.json') for suffix in ('-build','-test','-index','')]
    build,tests,index,ui = map(read,names)
    prev = read(HERE/'bind-result-render.json')
    assert tests['commit']==ui['commit']==build['commit'] and tests['pass']==618
    assert tests['exit']==tests['fail']==tests['skipped']==build['exit']==0
    assert index['checker']==digest(HERE/'split-ties-index.mjs')
    assert ui['driver']==digest(HERE/(STEM+'.py')) and ui['script']==digest(HERE/(STEM+'.js'))
    search = read(review.SEARCH)
    site = review.verify_site(anchors.dist)
    assert search['asset']==index['asset']
    assert all(site['search'][key]==search['asset'][key] for key in site['search'])
    assert (search['indexedArticles'],search['indexedNavigation'],search['missing'])==(502,7,[])
    assert site['checks']['checked']['source_entries']==prev['site']['checks']['checked']['source_entries']+2
    math = read(review.MATH)
    assert {k:v for k,v in math.items() if k!='files'}==prev['math']
    targets = anchors.verify_index(search['asset'],math,prev['targets']['documents']+1)
    assert not targets['multiple'] and not targets['missing']
    assert len(index['hits'])==37 and index['priorChecks']==422
    assert all(row['rank']==1 and row['id'].endswith('#'+ANCHOR) for row in index['hits'][-2:])
    archive = read(review.ARCHIVE)
    assert digest(review.ARCHIVE)==prev['evidence'][review.ARCHIVE.relative_to(ROOT).as_posix()]
    answer = Fraction(6,12)
    gold = [answer==Fraction(1,2),answer==Fraction(2,3)]
    scores = {name:sum(a==b for a,b in zip(prediction,gold,strict=True))
              for name,prediction in [('agree',[True,True]),('disagree',[False,False]),('calculate',gold)]}
    assert gold==[True,False] and scores==dict(agree=1,disagree=1,calculate=2)
    snapshots=ROOT/'research/manifests/openai-gpt4o-feedback-20261210.json'
    urls=[item['url'] for item in read(snapshots)]
    assert [(r['width'],r['theme']) for r in ui['runs']]==[(320,'dark'),(390,'light'),(1280,'light')]
    extras = []
    for r in ui['runs']:
        assert r['urls']==urls and not r['errors'] and not r['outside'] and len(r['cells'])==2
        assert all(g['doc']==r['width'] and g['visible']+g['end']>=g['table']-1 for g in r['layouts'])
        for path,expected in r['screenshot'].items():
            assert digest(ROOT/path)==expected
            extras.append(ROOT/path)
    article = ROOT/('docs/zh-cn/'+COURSE+'.md')
    cat=review.prod.CATALOG
    entry,=[e for e in read(cat) if e['slug']==COURSE]
    assert all(url in {src['url'] for src in entry['sources']} for url in urls)
    evidence = [*names,article,snapshots,cat,review.SEARCH,review.MATH,review.ARCHIVE,Path(__file__),
                Path(anchors.__file__),Path(review.__file__),HERE/(STEM+'.py'),HERE/(STEM+'.js'),
                HERE/'split-ties-index.mjs',HERE/'search-status-build.py',*extras]
    return dict(commit=build['commit'],baseline=prev['commit'],site=site,tests=tests['pass'],targets=targets,
                queries=index['priorChecks']+len(index['hits']),parts=index['parts'],math=prev['math'],
                downloads={k:v for k,v in archive.items() if k!='files'},answer=str(answer),gold=gold,scores=scores,
                evidence={p.relative_to(ROOT).as_posix():digest(p) for p in evidence},
                scope='第 1006 节本地普通构建。按人工题面核算两种猜测，模拟三个视口进入新锚点、操作答案折叠、检查资料链接。')


if __name__=='__main__':
    assert __debug__
    report=verify()
    write(Path(__file__).with_suffix('.json'),report)
    print(report['site']['checks']['body_local_links'],report['targets']['documents'],report['queries'],report['scores'])
