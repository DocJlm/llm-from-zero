"""Compare 1101–1104 interactions with their archived results, allowing only a verified new ZIP."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import subprocess
import sys
import part10_preview as site
from part11_proof import ROOT,HERE,ZIP,sha,read,digest

SELF=Path(__file__).resolve()
STAMP=HERE/'reader-packages-20261229.json'
META=HERE/'reader-packages-20261229-index.json'
PATH=ZIP.removeprefix('docs/public/')
OLD='1f7fe16f19582068f08c07c9802389e566a90c4d86601117555653236a87f68c'


def exercise(folder,cli):
    info=read(STAMP)['archives'][PATH]
    index=read(META)
    assert index['reader']==digest(STAMP) and index['unmasked']==0
    chart=ROOT/'docs/public/labs/archive-checksums.txt'
    sizes=ROOT/'docs/.vitepress/zip-sizes.json'
    assert digest(chart)==index['checksums'] and info['after']+'  '+PATH in chart.read_text('utf8').splitlines()
    assert read(sizes)[info['after']]==dict(download=info['bytes'],unpacked=info['unpacked'],files=info['members'])
    archive=folder/'public'/PATH
    archive.parent.mkdir(parents=True)
    archive.write_bytes(subprocess.check_output(['git','show',':'+ZIP],cwd=ROOT))
    assert digest(archive)==info['after'] and archive.stat().st_size==info['bytes']
    (folder/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    (folder/'.vitepress/theme').mkdir(parents=True)
    (folder/'.vitepress/theme/index.js').write_text(site.ENTRY,'utf8')
    (folder/'.vitepress/config.mjs').write_text(site.CONFIG.replace('第十编','第十一编'),'utf8')
    catalog=read(site.THEME/'data/catalog.json')
    inputs={}
    tests=[]
    for n,letter in enumerate('abcd',1101):
        stem='part11'+letter+'-goals-20261229'
        old_file=HERE/(stem+'-site.json')
        old=read(old_file)
        lab=read(HERE/(stem+'-labs.json'))
        assert old['released'] and not old['errors']
        for name,expected in old['inputs'].items():
            actual=digest(ROOT/name)
            if ROOT/name in (chart,sizes):
                assert actual!=expected and expected==sha(subprocess.check_output(['git','show',read(STAMP)['pin']+':'+name],cwd=ROOT))
            else:
                assert actual==expected,name
            inputs[name]=actual
        assert old['inputs']['docs/public/labs/archive-checksums.txt']==OLD
        assert (lab['archive']['bytes'],lab['archive']['sha256'])==(info['oldBytes'],info['before'])
        slug,=['zh-cn/'+r['slug'] for r in catalog if r['kind']=='course' and r['order']==n]
        path=ROOT/'docs'/(slug+'.md')
        assert digest(path)==lab['pages'][path.relative_to(ROOT).as_posix()]
        out=folder/(slug+'.md')
        out.parent.mkdir(exist_ok=True,parents=True)
        out.write_text(path.read_text('utf8').replace('../.vitepress/theme/','../../docs/.vitepress/theme/'),'utf8')
        tests.append((n,stem,slug,lab,old,digest(old_file)))
    build=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',folder.name],cwd=ROOT,
                         capture_output=True,encoding='utf8',errors='replace',timeout=240)
    if build.returncode:raise RuntimeError((build.stdout+build.stderr)[-900:])
    dist=folder/'.vitepress/dist'
    assert digest(dist/PATH)==info['after']
    results={}
    port=site.http.PORT+11
    with patch.object(site.http,'PORT',port),site.http.serve(folder,dist):
        for n,stem,slug,lab,old,prior in tests:
            assert 'katex-error' not in (dist/(slug+'.html')).read_text('utf8')
            output=folder/'output/playwright'/str(n)
            output.mkdir(parents=True)
            pack=dict(path=ZIP,sha256=info['after'],bytes=info['bytes'])
            config=dict(base=f'http://127.0.0.1:{port}/llm-from-zero/',slugs={n:slug},folder=output.as_posix(),
                        cases=dict(packages={PATH:pack},variants=lab['cases'],scores=None))
            program=folder/(stem+'.js')
            src=HERE/(stem+'-site.js')
            program.write_text(src.read_text('utf8').replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),'utf8')
            hits=site.http.cli_run.exercise(str(cli),program)
            assert not hits['errors'] and hits['states']==old['states'] and hits['visits']==old['visits'],n
            assert len(hits['links'])==len(old['links']) and len(hits['links'])>=2
            for current,earlier in zip(hits['links'],old['links'],strict=True):
                assert current[:3]==earlier[:3] and current[2]==PATH
                assert current[3:]==[info['bytes'],info['after']] and earlier[3:]==[info['oldBytes'],info['before']]
            screens={file.name:digest(file) for file in output.glob('*.png')}
            assert len(screens)==4
            results[str(n)]=dict(prior=prior,script=digest(src),links=hits['links'],visits=hits['visits'],
                                  states=len(hits['states']),matched=True,screens=screens)
            print(n,len(hits['states']),len(hits['links']),flush=True)
    assert all(digest(ROOT/name)==check for name,check in inputs.items())
    return dict(script=digest(SELF),versions=digest(STAMP),inputs=inputs,lessons=results,localPreview=True,uploaded=False)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='review-rl-',dir=ROOT) as name:
        report=exercise(Path(name),Path(sys.argv[1]).resolve(strict=True))
    assert not Path(name).exists()
    if '--record' in sys.argv:
        with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
            json.dump(dict(report,released=True),f,indent=2,ensure_ascii=False)
            f.write('\n')
    print('matched four lessons and released',flush=True)
