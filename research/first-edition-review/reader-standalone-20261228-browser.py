"""Loopback browser checks against the actual reader build, using its pinned Playwright CLI probes."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

site=import_module('reader-standalone-20261228-site')
prior=site.prior
http=site.http
git=site.git
SELF=Path(__file__).resolve()
ACTIONS=('messages','notices','memory','sources','family','chunk','library','existing','requests','lessons')
TABLE='docs/.vitepress/notice-versions.json'


def pick(root,tip,src):
    key=src.relative_to(ROOT).as_posix()
    raw=git(root,'show',tip+':'+key)
    assert raw==src.read_bytes(),key
    return raw.decode('utf8')


def runner(work,cli,action):
    root,mark,stage=site.locate(work,finished=False)
    manifest=mark['manifest']
    tip=mark['source']
    actual=stage/'pages'
    assert (work/'bundle-ok.json').exists()
    assert read(work/'bundle-ok.json')['tip']==tip
    proof=work/('browser-'+action+'.json')
    if proof.exists():
        saved=read(proof)
        assert saved['manifest']==manifest and saved['tip']==tip and saved['driver']==digest(SELF)
        print('already checked',action,flush=True)
        return
    assert action in ACTIONS
    folder=work/'output/playwright'/action
    folder.mkdir(exist_ok=True,parents=True)
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=folder.as_posix())
    report={}
    script=None
    if action=='requests':
        network=import_module('reader-paired-20261228-requests')
        pick(root,tip,network.JS)
        network.inspect(work,cli,(mark,stage))
        visits=read(work/'asset-trace.json')
        assert visits['manifest']==manifest
        for run in visits['runs']:
            events={e['action']:e for e in run['stages']}
            assert not events['article']['index'] and not events['article']['parts']
            assert events['open']['index']==1 and events['query']['parts']>0
            assert events['repeat']['requests']==0
    elif action=='lessons':
        visual=site.visual
        # Reuse the established exercise and navigation scenarios with the new physical site.
        for src in (HERE/'routes-ui.js',import_module('catalog-edition-20261227-practice').JS):
            pick(root,tip,src)
        lookup=visual.locate
        try:
            visual.locate=lambda w:(mark,stage) if w==work else None
            visual.reading(work,cli)
        finally:
            visual.locate=lookup
        visits=read(work/'visual-reading.json')
        assert visits['manifest']==manifest and not visits['answers']['errors']
        assert len(visits['answers']['visits'])==34 and len(visits['routes']['results'])==2
    elif action=='notices':
        script=HERE/'package-companions-20261228-site.js'
        versions=read(root/TABLE)
        assert digest(root/TABLE)==digest(ROOT/TABLE)
        sample=versions[1]
        archive=Path(sample['path']).name
        old=folder/'renamed.zip'
        original=git(root,'show',site.driver.source.rec.READER+':docs/public/'+sample['path'])
        assert sha256(original).hexdigest()==sample['previous']
        old.write_bytes(original)
        now=stage/'release'/archive
        assert digest(now)==sample['current']
        other=folder/archive
        other.write_bytes(b'Different bytes, identical name.\n')
        chart={name:h for h,name in [line.split('  ',1) for line in
               (actual/'labs/archive-checksums.txt').read_text('utf8').splitlines()]}
        records=json.loads(pick(root,tip,HERE/'reader-paths-20261214.json'))
        config.update(versions=versions,original=records['archives'][versions[0]['path']]['original'],
            examples=dict(older=old.as_posix(),current=now.as_posix(),unknown=other.as_posix(),unknownHash=digest(other)),
            special=chart['labs/neural-networks/neural-networks-v1.zip'])
    elif action=='messages':
        script=HERE/'message-visibility-20261228-site.js'
        config['runs']=read(root/'research/first-edition-review/message-visibility-20261228.json')['runs']
    elif action in ('library','memory'):
        script=HERE/'reader-paired-20261228-landing.js'
    elif action=='existing':
        script=HERE/'visual-scoring-site-20261228-landing.js'
    elif action=='sources':
        report,config['probes']=prior.inspect(actual,root/site.CATALOG)
        script=prior.sources.JS
    elif action=='family':
        script=HERE/'family-december-20261228-site.js'
    elif action=='chunk':
        script=HERE/'chunk-order-20261228-site.js'
        config['rows']=read(root/'research/manifests/rag-chunk-order-20261228.json')['same_settings']
    if script:
        text=pick(root,tip,script)
        if action=='messages':
            for short,path in site.TARGETS.items():
                assert text.count("go('"+short)==1
                text=text.replace("go('"+short,"go('"+path)
        elif action=='memory':
            for a,b in [('retrieval-answer-evaluation','task-state-and-memory'),('两张表差 10 题','模型还能读到上一轮吗'),
                        ('检索，还是发生在回答','一个任务跨几轮'),('#paired-hits','#screen-and-messages'),
                        ('.paired-hits','.message-proof'),('只有 10 道题变了吗','模型还能读到上一轮吗')]:
                assert a in text,a
                text=text.replace(a,b)
        assert text.count('__CONFIG__')==1
        generated=work/('browser-'+action+'.js')
        generated.write_text(text.replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
        with http.serve(work,actual):
            visits=http.cli_run.exercise(str(cli),generated)
        assert not visits['errors'],visits['errors'][:3]
        if action=='messages':
            assert len(visits['screens'])==4 and len(visits['cases'])==48
            expected={(w,px,r['mode'],r['note'],hidden,r['sha256'],r['bytes'])
                      for w in [320,1280] for px in [17,22] for r in config['runs'] for hidden in (False,True)}
            assert {(v['width'],v['px'],v['mode'],v['note'],v['hidden'],v['sha256'],v['bytes'])
                    for v in visits['cases'] if v['overflow']==0}==expected
            assert min(v['font'] for v in visits['cases'] if v['px']==22)>max(v['font'] for v in visits['cases'] if v['px']==17)
        if action=='notices':
            assert [v['width'] for v in visits['controls']]==[320,1280]
            for v in visits['controls']:
                assert len(v['checks'])==13
                v['download']=digest(folder/(str(v['width'])+'.md'))
                assert v['download']==digest(root/'THIRD_PARTY_NOTICES.md')
        if action in ('memory','existing','library'):
            label={'memory':'模型还能读到上一轮吗','existing':'0.16','library':'只有 10 道题变了吗'}[action]
            assert [v['width'] for v in visits['controls']]==[320,1280]
            for v in visits['controls']:
                assert v['removed'] and label in v['atLink'] and label in v['caption'],v
                assert 110<v['heading']<=128 and abs(v['returned']-v['heading'])<5,v
                assert abs(v['restored']-v['initial'])<7,v
                if action!='existing':
                    assert v['namesExercise'] and label in v['buttonTitle'],v
        if action=='sources':
            assert len(visits['cases'])==2*len(config['probes'])
            for item in visits['cases']:
                assert len(item['counts'])==(4 if item['entries']>8 else 0)
        if action=='family':
            assert len(visits['pages'])==12 and len(visits['counts'])==36 and len(visits['weights'])==16
        if action=='chunk':
            assert len(visits['pages'])==4 and len(visits['states'])==48
    photos={p.name:digest(p) for p in folder.glob('*.png')}
    write(proof,dict(action=action,manifest=manifest,tip=tip,driver=digest(SELF),report=report,visits=visits,
           screens=photos,script=digest(script) if script else None))
    print('passed',action,{k:len(v) for k,v in visits.items() if isinstance(v,list)},flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    directory=site.driver.directory(sys.argv[1])
    cli=Path(sys.argv[2]).resolve(strict=True)
    for name in sys.argv[3:] or ACTIONS:
        runner(directory,cli,name)
