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
SCRATCH = ROOT / '.references/voxtral-realtime-pages'
SCRATCH.mkdir(parents=True, exist_ok=True)


def browser(code, label):
    run = subprocess.run(['node', CLI, '-s=rtpages', 'run-code', code], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Error' in log or '### Result\n' not in log:
        raise RuntimeError(log[:2200])
    result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
    (HERE / (label+'.json')).write_bytes((json.dumps(result, indent=2, ensure_ascii=False)+'\n').encode())
    return result


options = dict(pages=['models/voxtral-realtime','papers/voxtral-realtime','labs/stream-tail'],
               widget='.stream-tail', clipping='.stream-tail,.stream-choices,.stream-result',
               scratch='.references/voxtral-realtime-pages', downloadLabel='下载字幕末包 CPU 实验包',
               firstCourse='course/16-multimodal/audio-inputs', secondCourse='course/16-multimodal/speech-recognition',
               labCourse='course/16-multimodal/audio-inputs',
               terms=['Voxtral Realtime 怎样等一个词说完','量的是哪段时间','字幕末包实验'])
protocol = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')', 'browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['searches']) == len(web['bookmarks']) == 3 and web['download'] == PUBLIC.name
states = browser((HERE / 'controls.js').read_text('utf8'), 'controls')
ref = {(r['samples'],r['delay_ms'],r['packet'],r['extend']):r for r in json.loads((LAB/'reference.json').read_bytes())}
assert len(states) == len(ref) == 144
for s in states:
    r = ref.pop((s['samples'], s['ms'], s['name'], s['active']))
    ready = r['first_packet_sample']
    first = '结束时仍未凑齐。' if ready is None else f'累计收到 {ready} 点时，首窗就绪。'
    assert s['text'] == [
        f"首窗需要 {r['first_required']} 点。" + first,
        f"本次送入 {r['packets']} 包，补零 {r['appended_silence']} 点，共交出 {r['window_count']} 个窗口。",
        f"录音中还有 {r['unwindowed_original_samples']} 个原始点没有进窗。",
        f"末尾标记进窗 {r['marker_samples_in_windows']} / 64 点"]
    assert abs(s['percent'] - r['marker_samples_in_windows']/64*100) < .001
assert not ref
archive = SCRATCH/'browser.zip'
assert archive.read_bytes() == (DIST/'labs/stream-tail'/PUBLIC.name).read_bytes() == PUBLIC.read_bytes()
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
