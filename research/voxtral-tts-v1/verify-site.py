"""Check production navigation, activities and the reader download against the CPU evidence."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from reader import HERE, LAB, PUBLIC, ROOT, verify

CLI = sys.argv[1]
DIST = Path(sys.argv[2])
SCRATCH = ROOT / '.references/voxtral-tts-pages'
SCRATCH.mkdir(parents=True, exist_ok=True)


def browser(code, label):
    run = subprocess.run(['node', CLI, '-s=ttspages', 'run-code', code], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Error' in log or '### Result\n' not in log:
        raise RuntimeError(log[:2200])
    result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
    (HERE / (label+'.json')).write_bytes((json.dumps(result, indent=2, ensure_ascii=False)+'\n').encode())
    return result


options = dict(pages=['models/voxtral-tts','papers/voxtral-tts','labs/codec-packing'],
               widget='.codec-lab', clipping='.codec-lab,.codec-inputs,.codec-result',
               scratch='.references/voxtral-tts-pages', downloadLabel='下载声音码本 CPU 实验包',
               firstCourse='course/16-multimodal/speech-generation-dialogue', secondCourse='course/16-multimodal/flow-matching',
               labCourse='course/16-multimodal/speech-generation-dialogue',
               terms=['Voxtral TTS 怎样把一句文字读成声音','是谁的选择','声音码本实验'])
protocol = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')', 'browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['searches']) == len(web['bookmarks']) == 3 and web['download'] == PUBLIC.name
states = browser((HERE / 'controls.js').read_text('utf8'), 'controls')
sys.path.insert(0,str(LAB))
from run import FIELD_BITS, RANK_BITS, pack, sample_frames, unpack
expected_states = {(count, mode, val) for count in (0,1,2,7,8,13,25,125) for mode in ('fields','rank')
                   for val in ((-.2,-.02,.01,.02,.2) if count else (None,))}
for row in states:
    count, mode, val = row['count'], row['format'], row['value']
    expected_states.remove((count,mode,val))
    frames = sample_frames(count)
    width = FIELD_BITS if mode=='fields' else RANK_BITS
    if count:
        level = {-.2:8, -.02:10, .01:10, .02:10, .2:12}[val]
        frames[0][1] = level
    raw = (SCRATCH/row['file']).read_bytes()
    assert raw == pack(frames, mode) and unpack(raw, count, mode) == frames
    assert row['filename'] == f'codec-{mode}-{count}.bin'
    assert row['text'] == [f'首个声学值量化为编号 {level}。' if count else '零帧没有声学编号。',
                           f'{count} 帧 × {width} 位，共 {count * width} 位；末尾补 {len(raw)*8-count*width} 位，写出 {len(raw)} 字节。',
                           '开头字节（十六进制）：' + (raw[:12].hex(' ') or '空')]
assert not expected_states and len(states)==72
archive = SCRATCH/'browser.zip'
assert archive.read_bytes() == (DIST/'labs/codec-packing'/PUBLIC.name).read_bytes() == PUBLIC.read_bytes()
assert verify(archive) == json.loads((HERE/'reader.json').read_bytes())['sha256']
shots = {}
visual = HERE/'visual'
visual.mkdir(exist_ok=True)
for filename in web['screenshots']:
    dest = visual/Path(filename).name
    shutil.copyfile(ROOT/filename, dest)
    shots[dest.name] = sha256(dest.read_bytes()).hexdigest()
assert len(shots) == 6
result = dict(layouts=24, searches=3, bookmarks=3, links=6, exercises=9, interactive_states=len(states),
              zip_sha256=sha256(archive.read_bytes()).hexdigest(), screenshots=shots)
(HERE/'acceptance.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
print(result)
