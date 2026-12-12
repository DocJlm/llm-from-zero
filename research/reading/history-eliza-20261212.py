"""Recheck the frozen timeline, paper scan and version-specific ELIZA materials offline."""
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / '.references/history-eliza-20261212'
BASE = ROOT / '.references/datawhalechina/base-llm'
STAMP = Path(__file__).with_suffix('.json')
REV = '9831b35511b59bf9ba0bc9f1a468613a1fbbd12a'
ORIGINALS = {
    "sources/ELIZA-1965b.mad": "11fca359d558b451cde8e9938682a3cb24fac880",
    "sources/DOCTOR.txt": "f2ebe446d163e5241407ec648c5de3b8b4bf665c",
    "versions.html": "c5a24c479702bab51b0ee5012d48ab9dab9862d3",
    "code.html": "52d9adbbaee736d21b207933e41cf12887a19dbd"
}
PAPER = 'https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf'
CLIPS = [[9,90,691,742,198],[9,90,1497,742,199],[9,847,529,784,174],[9,847,1390,784,196],[10,136,354,706,146],[10,136,1248,700,162],[10,136,615,760,130],[4,850,1230,820,245]]
MOMENTS = [0,128,272,448,592,765,940,1084,1228,1375,1516,1631]


def digest(data):
    return sha256(data).hexdigest()


def identify(p, oid):
    raw = p.read_bytes()
    assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == oid
    return dict(bytes=len(raw), blob=oid, sha256=digest(raw))


def timeline(dest):
    path = 'docs/chapter1/images/1_1_1.gif'
    lesson = 'docs/chapter1/01_nlp_intro.md'
    upstream = json.loads((ROOT/'research/manifests/datawhalechina--base-llm.json').read_bytes())
    assert upstream['commit'] == 'b46efecd456cde9b3b0a572d289996dd106a1425'
    records = {row['path']:row for row in upstream['files']}
    sources = {n:identify(BASE/n,records[n]['blob_sha']) for n in (lesson,path)}
    assert './images/1_1_1.gif' in (BASE/lesson).read_text('utf8').splitlines()[33]
    cmd = ['ffmpeg','-nostdin','-y','-loglevel','error','-threads','2','-i',str(BASE/path)]
    raw = subprocess.check_output(cmd+['-pix_fmt','rgb24','-fps_mode','passthrough','-threads','2','-f','framehash','-'])
    hashes = [l.split(',')[-1].strip() for l in raw.decode('ascii').splitlines() if not l.startswith('#')]
    assert len(hashes) == 1632 and len(set(hashes)) == 1195
    frames = json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_frames',
                  '-show_entries','frame=pts,duration','-of','json',str(BASE/path)]))['frames']
    assert len(frames) == len(hashes) and frames[0]['pts'] == 0
    assert all(a['pts']+a['duration']==b['pts'] for a,b in zip(frames,frames[1:]))
    assert frames[-1]['pts']+frames[-1]['duration']==5440
    subprocess.run(cmd+['-vf','scale=96:54:flags=area,tile=16x17:padding=1:color=0x555555',
        '-fps_mode','passthrough','-threads','2',str(dest/'grid-%d.png'),
        '-vf',"select='"+'+'.join(f'eq(n,{n})' for n in MOMENTS)+"'",
        '-fps_mode','passthrough','-threads','2',str(dest/'moment-%02d.png')],check=True)
    subprocess.run(['ffmpeg','-y','-nostdin','-loglevel','error','-i',str(dest/'moment-%02d.png'),
        '-vf','scale=720:405:flags=area,tile=2x2:padding=3:color=0x666666',
        '-fps_mode','passthrough','-threads','2',str(dest/'strip-%d.png')],check=True)
    return dict(commit=upstream['commit'], sources=sources, frames=len(frames), distinct_rgb24=len(set(hashes)),
                duration_counts=dict(Counter(str(f['duration']) for f in frames)), time_base='1/100',
                sequence=digest(bytes.fromhex(''.join(hashes))), moments_zero_based=MOMENTS,
                start_centiseconds=[frames[n]['pts'] for n in MOMENTS])


def paper(dest):
    raw = (WORK/'eliza.pdf').read_bytes()
    assert digest(raw)=='3b18ed3ebf7c28670c215709e778c9b339055fb225b0286796bd0767197be041'
    subprocess.run(['pdftoppm','-png','-scale-to','1090',str(WORK/'eliza.pdf'),str(dest/'paper')],check=True)
    for i,(n,x,y,w,h) in enumerate(CLIPS):
        subprocess.run(['pdftoppm','-f',str(n),'-l',str(n),'-scale-to','2180','-png','-singlefile',
                        '-x',str(x),'-y',str(y),'-W',str(w),'-H',str(h),
                        str(WORK/'eliza.pdf'),str(dest/f'detail-{i}')],check=True)
    return dict(pdf=PAPER,sha256=digest(raw),bytes=len(raw),physical_pages=10,print_pages=[36,45],
                detail_windows_at_height_2180=CLIPS)


def versions():
    files = {p:identify(WORK/Path(p).name,h) for p,h in ORIGINALS.items()}
    mad = (WORK/'ELIZA-1965b.mad').read_text('utf8').splitlines()
    assert len(mad)==409 and not any('NEWKEY' in row for row in mad)
    for n,mark in [(216,'LIMIT=1'),(252,'LIMIT=LIMIT+1'),(253,'LIMIT .E. 5'),(267,'$BUT$'),
                   (304,'NEXT .G. PREDNC'),(314,'LIMIT .E. 4'),(315,'POPTOP.(MYLIST)'),
                   (324,'HASH.(BOT.(INPUT),2)+1'),(325,'NEWBOT.'),(351,'YMATCH.'),(374,'ASSMBL.')]:
        assert mark in mad[n-1]
    original = (WORK/'DOCTOR.txt').read_text('utf8').splitlines()
    marks = [n for n,l in enumerate(original,1) if '; duplicate line removed:' in l]
    assert marks == [60,120,190,244,296,369]
    counts = {}
    for restore in [False,True]:
        depth = lowest = 0
        first_below = None
        opens = closes = 0
        for n,l in enumerate(original,1):
            if n in marks and restore:
                l = l.split('; duplicate line removed:')[1]
            for ch in l.split(';')[0]:
                opens += ch=='('
                closes += ch==')'
                depth = opens-closes
                if depth < 0 and first_below is None:
                    first_below = n
                lowest = min(depth,lowest)
        assert (opens,closes,lowest,first_below) == ((454,460,-6,60) if restore else (444,444,0,None))
        counts['reinsert' if restore else 'transcription'] = dict(opens=opens,closes=closes,
            minimum=lowest, first_negative_line=first_below)
    active = '\n'.join(l.split(';')[0] for l in original)
    ranks = {key:int(n) for key,n in re.findall(r'(?m)^\(([A-Z]+)(?: = [^()\n ]+)? (\d+)',active)}
    assert [ranks[k] for k in ['LIKE','MY','IF']] == [10,2,3]
    assert active.count('NEWKEY') == 5 and 'NEWKEY' in original[404]
    assert all(not re.search(r'(?m)^\('+w+r'\b',active)
               for w in 'VISITORS EXHIBIT IT OPENS EARLY BADGE BREAKS'.split())
    return dict(repo='critical-code-studies/ELIZA',commit=REV,files=files,explicit_ranks=ranks,
                newkey_mentions_in_script=active.count('NEWKEY'),duplicate_comment_lines=marks,parentheses=counts)


def inspect(dest):
    report = dict(paper=paper(dest),versions=versions(),timeline=timeline(dest))
    images = {f.name:digest(f.read_bytes()) for f in sorted(dest.glob('*.png'))}
    assert len(images) == 10+8+6+12+3
    assert all(digest((WORK/n).read_bytes())==h for n,h in images.items())
    report['local_render_sha256']=images
    return report


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    with TemporaryDirectory() as dest:
        data=inspect(Path(dest))
    if STAMP.exists():
        assert data==json.loads(STAMP.read_bytes())
    else:
        STAMP.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
    print(data['timeline']['duration_counts'], data['versions']['parentheses'])
