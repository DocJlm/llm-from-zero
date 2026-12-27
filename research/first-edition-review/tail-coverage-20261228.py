"""Cross-check the packet grid using right endpoints and independent PCM slices."""
from fractions import Fraction as F
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
PIN='82bd9f65a85d8dc08656374f452df3848c226eb4'
ZIP='docs/public/labs/stream-tail/stream-tail.zip'
PROOF={
    'docs/zh-cn/labs/stream-tail.md':'c2efb01a43d4cc2e9f2edf1ea5a2965e8e52f8fbf99b0aa47bcde4d0a371c4ef',
    'docs/zh-cn/papers/voxtral-realtime.md':'25860736cc6ceee129d563504c0b022e94c1cee8a1927a8c39b79ca85df33b56',
    ZIP:'ba9d407f55919f27313462a8d4e1325646935a8131aa9c801e89daec8a89eba4'
}


def row(n,d,packet,extend):
    first=16*d+1280+40
    pad=0
    if extend:
        k=0
        while first+1280*k<n:k+=1
        pad=first+1280*k-n
    length=n+pad
    ends=list(range(first,length+1,1280))
    arrivals=[]
    if packet=='uneven':
        arrivals=[start+delta for start in range(0,length,1949) for delta in (157,666,1949)
                  if start+delta<length]
    else:
        stride={'20ms':320,'4096bytes':2048}[packet]
        arrivals=list(range(stride,length,stride))
    arrivals.append(length)
    # s16le pulse in four periods. 0x1000 = 4096 and 0xf000 = -4096.
    pcm=bytes(2*(n-64))+(bytes.fromhex('0010')*8+bytes.fromhex('00f0')*8)*4+bytes(2*pad)
    windows=[]
    for i,end in enumerate(ends):
        start=0 if i==0 else ends[i-1]-880
        number=1+sum(a<end for a in arrivals)
        windows.append(dict(start=start,end=end,packet=number,available_at_sample=arrivals[number-1],
                            sha256=sha256(pcm[start*2:end*2]).hexdigest()))
    seen=min(n,ends[-1]) if ends else 0
    return dict(samples=n,delay_ms=d,packet=packet,extend=extend,recording_sha256=sha256(pcm[:n*2]).hexdigest(),
                appended_silence=pad,first_required=first,packets=len(arrivals),window_count=len(ends),
                first_packet_sample=windows[0]['available_at_sample'] if ends else None,
                unwindowed_original_samples=n-seen,
                marker_samples_in_windows=sum(j<seen for j in range(n-64,n))),windows


def grid():
    return [row(*args) for args in product([8999,9000,9001,10279,10280,16001],[240,480,960,2400],
                                            ['20ms','uneven','4096bytes'],[False,True])]


def packet_test():
    for path,expected in PROOF.items():
        raw=(ROOT/path).read_bytes() if (ROOT/path).is_file() else subprocess.check_output(
            ['git','--no-replace-objects','show',PIN+':'+path],cwd=ROOT)
        assert sha256(raw).hexdigest()==expected
    with TemporaryDirectory() as name:
        base=Path(name)/'stream-tail'
        with ZipFile(BytesIO(raw)) as z:
            assert len(z.namelist())==6 and not z.testzip()
            z.extractall(name)
        def launch(*args):
            return subprocess.check_output([sys.executable,'-B','-S','-X','utf8',*args],cwd=base)
        launch('check.py')
        reference=read(base/'reference.json')
        assert reference==read(ROOT/'labs/170-stream-tail/reference.json')
        data=grid()
        assert len(data)==len(reference)==144
        compare=lambda rows:sorted(rows,key=lambda r:(r['samples'],r['delay_ms'],r['packet'],r['extend']))
        assert compare(r for r,w in data)==compare(reference)
        # Import from the pinned archive only, in a short-lived isolated interpreter.
        sample="""import itertools,json,run
g=itertools.product([8999,9000,9001,10279,10280,16001],[240,480,960,2400],['20ms','uneven','4096bytes'],[False,True])
print(json.dumps([run.replay(*args)['windows'] for args in g]))"""
        assert json.loads(launch('-c',sample))==[w for r,w in data]
        for ext in [False,True]:
            item=json.loads(launch('run.py','--samples','9001','--delay','480','--packet','uneven',
                                    *(['--extend'] if ext else [])))
            fields,windows=row(9001,480,'uneven',ext)
            assert item.pop('windows')==windows
            assert item=={k:v for k,v in fields.items() if k not in ('first_packet_sample','window_count')}
    assert not Path(name).exists()
    return dict(total=len(data),windowOccurrences=sum(len(w) for r,w in data),
                digest=sha256(json.dumps(data,sort_keys=True).encode()).hexdigest(),
                arrivals=[r['first_packet_sample'] for r,w in data if r['samples']==16001 and
                          r['delay_ms']==480 and not r['extend']],
                short=[r['marker_samples_in_windows'] for r,w in data if r['delay_ms']==480 and
                       not r['extend'] and r['packet']=='uneven'])


def macros():
    # Sums of displayed columns in hundredths of a percentage point, from tables 7 and 8.
    result={}
    for name,sums,n in [('FLEURS',[14045,11340,10005,8748],13),('Common Voice',[23067,18287,14388,12568],12)]:
        avgs=[F(i,100*n) for i in sums]
        result[name]=dict(hundredths=sums,denominator=n,means=[str(x) for x in avgs],
                          displayed=[round(float(x),2) for x in avgs])
    assert result['FLEURS']['displayed']==[10.80,8.72,7.70,6.73]
    assert result['Common Voice']['displayed']==[19.22,15.24,11.99,10.47]
    result['all13At480']=str(F(18287+4864,1300))
    assert round(float(F(result['all13At480'])),2)==17.81
    return result


def browser(work,cli):
    source=import_module('endpoints-site-20261228')
    record,site=source.locate(work)
    http=source.runner.http
    script=work/'inspect-tail.js'
    info=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',rows=[r for r,_ in grid()])
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(info)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert result['checked']==144 and not result['errors']
    result.update(manifest=record['manifest'],source=PIN,script=digest(JS),driver=digest(SELF))
    return result


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    report=dict(script=digest(SELF),inputs=PROOF,packets=packet_test(),tables=macros())
    print(report['packets'],flush=True)
    if len(sys.argv)==3:
        report['browser']=browser(*[Path(s).resolve(strict=True) for s in sys.argv[1:]])
        print(report['browser'],flush=True)
        dest=SELF.with_suffix('.json')
        if dest.exists():assert read(dest)==report
        else:write(dest,report)
    else:assert len(sys.argv)==1
