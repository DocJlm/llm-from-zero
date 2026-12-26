"""Match real-time browser captures to frozen decoded GIF pixels. No upstream code is run."""
from collections import defaultdict
import base64
from hashlib import sha1, sha256
from importlib import import_module
import json
from pathlib import Path
import sys
from tempfile import mkdtemp
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SCRIPT=Path(__file__)
TABLE=HERE/'systems-corpus-media-audit.jsonl'
LEDGER=HERE/'systems-batch197-sglang-animation-frame-reviews.jsonl'
REVIEW=ROOT/'research/first-edition-review'
sys.path.insert(0,str(REVIEW))
from part17_reader_zip import read,write,digest
driver=import_module('kimi-sparse')


def rgb(image):
    return sha256(image.convert('RGB').tobytes()).hexdigest()


def prepare():
    media=TABLE.read_text('utf8').splitlines()
    ledger=LEDGER.read_text('utf8').splitlines()
    jobs=[]
    for i,(pos,tag,count,ms) in enumerate([(1236,'ring',12,500),(1237,'pool',157,100)]):
        r=json.loads(media[pos-1])
        old=json.loads(ledger[i])
        assert r['reading_status']==old['status']=='partial'
        assert all(r[k]==old[k] for k in ('repository','commit','path'))
        file=ROOT/'.references'/r['repository']/r['path']
        data=file.read_bytes()
        assert len(data)==r['bytes'] and digest(file)==r['sha256']
        assert sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==r['blob_sha']
        groups=defaultdict(list)
        with Image.open(file) as im:
            assert im.info['loop']==0 and im.n_frames==count
            w,h=im.size
            for j in range(count):
                im.seek(j)
                assert im.info['duration']==ms and im.convert('RGBA').getextrema()[-1]==(255,255)
                groups[rgb(im)].append(j)
        jobs.append((dict(id=tag,width=w,height=h,period=count*ms,frame_ms=ms,frames=count,
                          line=pos,sha256=digest(file),distinct=len(groups)),groups,file))
    return jobs


def capture(parent,cli):
    assert not parent.is_relative_to(ROOT)
    out=Path(mkdtemp(prefix='sglang-native-',dir=parent))
    print(out.name,flush=True)
    items=[]
    for spec,_,file in prepare():
        page=out/(spec['id']+'.html')
        page.write_text('<!doctype html><meta charset=utf-8><style>body{margin:0}img{display:block}</style>'
                        '<img src="data:image/gif;base64,'+base64.b64encode(file.read_bytes()).decode()+'">','utf8')
        items.append(dict(spec,url=page.as_uri()))
    config=dict(out=out.as_posix(),jobs=items)
    program=out/'show.js'
    program.write_text(SCRIPT.with_suffix('.js').read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    res=driver.exercise(str(cli),program)
    assert not res['errors']
    write(out/'times.json',res)
    compare(out)


def compare(out):
    samples=read(out/'times.json')
    assert not samples['errors']
    results=[]
    for (spec,classes,_),run in zip(prepare(),samples['cases'],strict=True):
        assert spec['id']==run['id'] and run['elapsed']>=3*spec['period']
        seen=set()
        frames=[]
        for name,before,after in run['shots']:
            with Image.open(out/name) as screen:
                assert screen.size==(spec['width'],spec['height'])
                h=rgb(screen)
            original=classes.get(h,[])
            frames.append([name,before,after,h,original])
            if original:
                seen.add(h)
        n=len(seen)
        matched=sum(bool(r[-1]) for r in frames)
        print(spec['id'],len(frames),matched,n,spec['distinct'],flush=True)
        print('First matches',[(row[0],row[-1][:3]) for row in frames if row[-1]][:5])
        results.append(dict(**spec,elapsed_ms=run['elapsed'],captures=len(frames),exact=matched,
                            observed_distinct=n,absent_groups=[v for h,v in classes.items() if h not in seen],
                            shots=frames))
    report=dict(program=digest(SCRIPT),browser=digest(SCRIPT.with_suffix('.js')),runner=digest(Path(driver.__file__)),
                table=digest(TABLE),prior=digest(LEDGER),times=digest(out/'times.json'),cases=results,
                fields=['filename','before_ms','after_ms','RGB_sha256','matching_source_frames_zero_based'],
                scope='Local browser playback, discrete captures only. No upstream app or live GPU inference.')
    write(out/'matches.json',report)


if __name__=='__main__':
    if not __debug__ or len(sys.argv) not in (2,3):
        raise SystemExit('Expected OUT or PRIVATE_PARENT PLAYWRIGHT_CLI')
    args=[Path(p).resolve(strict=True) for p in sys.argv[1:]]
    if len(args)==2:
        capture(*args)
    else:
        compare(*args)
