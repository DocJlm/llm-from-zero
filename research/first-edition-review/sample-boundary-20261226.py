"""Check the two reader signals, the site search and the private transport rehearsal."""
from importlib import import_module
from pathlib import Path
import json
import sys
from part17_reader_zip import ROOT, HERE, read, write, digest

SELF=Path(__file__).resolve()
OLD='4fe16d2f79ed200c01f6bf47ea7e74fcd49b55e1'
REV='a3ddeb527ffbfb97f7c742b56e618b651c6d5239'
LESSON='zh-cn/labs/audio-frame-ledger'
PACKAGE='labs/audio-frame-ledger/audio-frame-ledger.zip'
LOOKUP='notices/experiment-packages.txt'
CHECKSUMS='labs/archive-checksums.txt'
prior=import_module('evidence-slots-site-20261215')
pack=import_module('sample-boundary-20261226-pack')


def transcript(current):
    from tempfile import TemporaryDirectory
    from zipfile import ZipFile
    import subprocess
    url='labs/evidence-transcripts/evidence-transcripts.zip'
    path=current/url
    h=digest(path)
    assert digest(ROOT/'docs/public'/url)==h
    assert f'{h}  {url}' in (current/CHECKSUMS).read_text('utf8').splitlines()
    script='labs/114-multimodal-evidence/check_transcript.py'
    names=['LICENSE.md','START.txt','THIRD_PARTY_NOTICES.md',script,'docs/.vitepress/theme/data/evidence-asr.json']
    names += ['research/first-edition-review/part16-lab114-speech/'+k+'-'+kind+'.json'
              for k in ['B5','B6'] for kind in ['report','response']]
    with ZipFile(path) as z, TemporaryDirectory() as folder:
        assert sorted(z.namelist())==sorted('evidence-transcripts/'+n for n in names)
        assert z.testzip() is None
        for name in names:
            if name!='START.txt':
                assert z.read('evidence-transcripts/'+name)==(ROOT/name).read_bytes()
        z.extractall(folder)
        out=Path(folder)/'evidence-transcripts'
        def run(*args):
            raw=subprocess.check_output([sys.executable,'-I','-B','-X','utf8',script,*args],cwd=out)
            return [json.loads(line) for line in raw.splitlines()]
        standard=run()
        assert len(standard)==4 and all(q['word_timestamps'] is None for q in standard)
        checked=[]
        for key,quote,expected in [('B5','6除以9',[[23,27]]),('B6','6改為七',[]),('B6','6改為期',[[3,7]])]:
            row,=run('--clip',key,'--quote',quote)
            assert row['matches']==expected and row['word_timestamps'] is None
            assert row['parent_sample_frames']==[0,302640 if key=='B5' else 219840]
            checked.append(row)
        assert '6除以90億' in checked[0]['surrounding_text'][0]
        assert len([p for p in out.rglob('*') if p.is_file()])==9
    return dict(archive=h,files=9,audio_files=0,default_cases=len(standard),queries=checked,
                purpose='Stored transcript and quotation, no fresh recognition')


def materials(current):
    processor=read(SELF.with_name(SELF.stem+'-processor.json'))
    assert processor['package_script']==digest(Path(pack.__file__))
    assert processor['program']==digest(SELF.with_name(SELF.stem+'-processor.py'))
    assert processor['common_96_frames_max_diff']==0 and processor['frame_97_nonzero_features']==80
    assert [row['slots'] for row in processor['paired']]==[[12,13],[13,12]]
    receipt=pack.verify(current/PACKAGE,pack.payload())
    assert receipt==processor['package'] and digest(pack.PACK)==receipt['zip_sha256']
    path=current/PACKAGE
    assert list(path.parent.iterdir())==[path]
    for name in (LOOKUP,CHECKSUMS):
        assert digest(current/name)==digest(ROOT/'docs/public'/name)
        assert (current/name).read_bytes().count(receipt['zip_sha256'].encode())==1
    return receipt


def browser(out,cli):
    stage,build=prior.stage(out)
    assert build['source']==REV
    receipt=materials(stage/'pages')
    search=read(out/'rehearsal-search.json')
    assert search['current']['manifest']==build['manifest']
    item=search['extra'][0]
    assert item['hits']==1 and item['top'][0].startswith('/llm-from-zero/'+LESSON+'#'),item
    cfg=dict(base=f'http://127.0.0.1:{prior.http.PORT}/llm-from-zero/',out=out.as_posix(),
             query=item['query'],target=item['top'][0],package=PACKAGE)
    driver=out/'edge.js'
    driver.write_text(SELF.with_suffix('.js').read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with prior.http.serve(out,stage/'pages'):
        result=prior.http.cli_run.exercise(str(cli),driver)
    assert not result['errors'],str(result['errors'])[:240]
    result.update(revision=REV,manifest=build['manifest'],query=item['query'],
                  program=digest(SELF.with_suffix('.js')),runner=digest(Path(prior.http.cli_run.__file__)))
    for row in result['visits']:
        assert row['download']==receipt['zip_sha256']
        for layout in row['layouts']:
            layout['sha256']=digest(out/layout['shot'])
    write(out/'boundary-ui.json',result)
    print('Checked',[(r['width'],r['dark'],len(r['presets'])) for r in result['visits']])


def verify(old,out):
    original,baseline=prior.stage(old)
    stage,build=prior.stage(out)
    assert build['source']==REV and baseline['source']==OLD
    assert build['driver']==digest(HERE/'physical-stage-20261214.py')
    previous,current=original/'pages',stage/'pages'
    receipt=materials(current)
    def pages(root):
        return {p.relative_to(root).as_posix() for p in (root/'zh-cn').rglob('*.html')}
    names=pages(previous)
    assert len(names)==556 and names==pages(current)
    changed=[name for name in sorted(names) if prior.main_body(previous/name)!=prior.main_body(current/name)]
    catalog_page='zh-cn/labs/index.html'
    old_description='播放两段讲解，按采样点追踪 25 毫秒窗口、10 毫秒步长及八倍压缩的边界。'.encode()
    new_description='给同一段信号补一个零，看看第 97 帧为什么会多占一个输入位置。'.encode()
    old_index=prior.main_body(previous/catalog_page)
    assert old_index.count(old_description)==1
    assert old_index.replace(old_description,new_description)==prior.main_body(current/catalog_page)
    expected=[LESSON,'zh-cn/labs/index','zh-cn/models/microsoft-phi','zh-cn/papers/phi-speech-inputs',
              'zh-cn/course/16-multimodal/audio-inputs','zh-cn/course/16-multimodal/speech-recognition']
    assert changed==sorted(name+'.html' for name in expected),changed[:8]
    text=prior.main_body(current/(LESSON+'.html'))
    assert b'<audio' not in text and '多出来的零放在哪里'.encode() in text
    assert b'<audio' in prior.main_body(previous/(LESSON+'.html'))
    assert b'edge-a.wav' in text and b'edge-b.wav' in text
    for name in ['speech-main.wav','speech-correction.wav']:
        assert (previous/PACKAGE).with_name(name).is_file() and not (current/PACKAGE).with_name(name).exists()
    logs=(out/'node.log').read_text('utf8').splitlines()
    assert all(key in logs for key in ('# pass 720','# fail 0','# skipped 0','# cancelled 0'))
    pkg=read(out/'package/receipt.json')
    sent=read(out/'transport.json')
    assert pkg==sent['prepared'] and pkg['rehearsal'] and pkg['commit']==REV
    assert not any(r['uploaded'] for r in [pkg,build,sent,read(stage/'manifest.json')])
    assert pkg['manifest_sha256']==build['manifest'] and pkg['git_objects']==build['git_objects']
    assert digest(out/'package'/pkg['package'])==pkg['gzip_sha256']
    assert sent['read_back']==pkg['tree_deployed'] and sent['local_http_responses']==30 and sent['tests']==19
    search=read(out/'rehearsal-search.json')
    assert search['script']==digest(HERE/'compare-rehearsal-search.mjs')
    assert search['before']['commit']==OLD and search['current']['manifest']==build['manifest']
    assert search['before']['manifest']==baseline['manifest']
    assert search['empty']==read(old/'rehearsal-search.json')['empty']
    assert search['queries']==758 and search['targets']==92 and not search['unrouted']
    assert len(search['carried'])==30 and not search['changedTargets']
    assert len(search['extra'])==3 and all(r['hits']==1 and r['top'][0].startswith('/llm-from-zero/'+LESSON+'#')
                                           for r in search['extra']),search['extra']
    assert {r['query'] for r in search['deltas']}=={'单','0','p','模型','模型 模型','的'}
    assert not any(r['first16Changed'] for r in search['deltas'])
    catalog=read(out/'catalog-title-check.json')
    assert catalog['script']==digest(HERE/'catalog-title-check-20261215.mjs')
    assert catalog['entry']==search['current']['index'] and catalog['commit']==REV
    assert sum(v['first'] for v in catalog['totals'].values())==556
    reader=read(out/'boundary-ui.json')
    assert reader['revision']==REV and reader['program']==digest(SELF.with_suffix('.js'))
    assert reader['manifest']==build['manifest'] and reader['runner']==digest(Path(prior.http.cli_run.__file__))
    assert reader['query']==search['extra'][0]['query'] and not reader['errors']
    assert [(r['width'],r['dark']) for r in reader['visits']]==[(320,True),(1440,False)]
    for row in reader['visits']:
        assert row['download']==receipt['zip_sha256'] and len(row['presets'])==8
        assert [s['size'] for s in row['layouts']]==[17,22]
        for item in row['layouts']:
            assert digest(out/item['shot'])==item['sha256'] and item['max']<=1 and item['page']<=1
            assert item['checkedHeight']==960 and len(item['visible'])==5
            assert all(v['shown'] for v in item['visible'])
    def chunks(root):
        return {p.name:p.stat().st_size for p in sorted((root/'assets/chunks').glob('*.js')) if p.stat().st_size>500000}
    audit=read(SELF.with_name(SELF.stem+'-audio.json'))
    assert audit['program']==digest(HERE/'huihui-distribution.py') and audit['commit']==REV
    assert len(audit['direct'])==8 and not audit['matches'] and not audit['skipped']
    report=dict(program=digest(SELF),baseline=OLD,stage=build,changed=changed,pages=len(names),
                transcript=transcript(current),audio_scan=digest(SELF.with_name(SELF.stem+'-audio.json')),
                chunks=[chunks(previous),chunks(current)],processor=digest(SELF.with_name(SELF.stem+'-processor.json')),
                previous_zip_bytes=(previous/PACKAGE).stat().st_size,new_zip_bytes=(current/PACKAGE).stat().st_size,
                node=dict(tests=720,log=digest(out/'node.log')),reader=reader,
                catalog=dict(first=556,totals=catalog['totals'],receipt=digest(out/'catalog-title-check.json')),
                search=search,transport={k:sent[k] for k in ['read_back','lint','local_http_responses','tests','transferred']},
                transport_digest=digest(out/'transport.json'),uploaded=False)
    write(SELF.with_suffix('.json'),report)
    print(len(changed),len(search['deltas']),sent['read_back'])


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=4 or sys.argv[1] not in ('verify','browser'):
        raise SystemExit('browser OUT PLAYWRIGHT_CLI or verify PREVIOUS OUT')
    (browser if sys.argv[1]=='browser' else verify)(*(Path(p).resolve(strict=True) for p in sys.argv[2:]))
