"""Compare local video, tutorial inputs, spoken outputs and printed tensor edges."""
import json
from pathlib import Path
import base64
from decimal import Decimal
import io
import math
import struct
import subprocess
import wave
import re

from systems_av_evidence import av_links, inspect_av
from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, digest, read, rows

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl', 'self-deepseek-ernie-20261214.jsonl',
                       'self-glm-vision-20261214-video.jsonl', 'self-glm-vision-20261214.jsonl',
                       'self-glm-throughput-20261214.jsonl', 'self-glm52-20261214.jsonl',
                       'self-gemma-masks-20261214.jsonl', 'self-gemma34-20261214.jsonl',
                       'self-hunyuan-a13b-20261214.jsonl', 'self-hunyuan3d-20261214-gif.jsonl',
                       'self-hunyuan3d-20261214.jsonl', 'self-internlm-20261214.jsonl',
                       'self-chat-history-20261214.jsonl', 'self-llama3-20261214.jsonl']



HERE = ROOT/'.references'/STEM
URL = 'https://modelscope.cn/models/OpenBMB/MiniCPM-o-2_6'
WAV_MAP = D/'systems-minicpmo-audio-assets.json'


def compare_audio(raw, values):
    assert raw[:4] == b'RIFF' and raw[8:12] == b'WAVE'
    with wave.open(io.BytesIO(raw)) as w:
        assert w.getsampwidth() == 2 and w.getnchannels() == 1 and w.getframerate() == 24000
        n = w.getnframes()
        pcm = w.readframes(n)
    assert len(pcm) == n*2
    record = dict(sha256=digest(raw), bytes=len(raw), samples=n, hz=24000, pcm_sha256=digest(pcm))
    if not values:
        return record
    # Half of the last printed decimal place plus one PCM step for conversion.
    printed = [Decimal(v.strip()) for v in values.split(',') if v.strip() != '...']
    assert len(printed) == 6
    edge = struct.unpack('<6h', pcm[:6]+pcm[-6:])
    error = [abs(s-v*32768) for s,v in zip(edge, printed)]
    limit = [1+Decimal(16384).scaleb(v.as_tuple().exponent) for v in printed]
    record.update(edge_checks=[a <= b for a,b in zip(error, limit)], max_error_units=float(max(error)))
    return record


def summaries(text):
    return re.findall(r"OmniOutput\(text='(.*?)', spk_embeds=None, audio_wav=tensor\(\[(.*?)\]\), "
                      r"sampling_rate=24000\)", text, re.S)


def recordings(markdown, notebook):
    rows_old = read(WAV_MAP)
    assert [r['cell'] for r in rows_old] == [6,7,9,12,14,16]
    extracted = []
    for r in rows_old:
        assert r['auditory_review'] is False
        outputs = notebook[r['cell']]['outputs']
        html = ''.join(outputs[r['output']]['data']['text/html'])
        raw = base64.b64decode(re.search('data:audio/x-wav;base64,([^"]+)', html)[1])
        assert digest(raw) == r['sha256'] and len(raw) == r['bytes']
        out = ''.join(''.join(o.get('text', [])) for o in outputs)
        if r['cell'] == 6:
            first = compare_audio(raw, None)
        else:
            (sentence, numbers), = summaries(out)
            result = compare_audio(raw, numbers)
            assert all(result['edge_checks']) and result['samples'] == r['frames']
            extracted.append((r['cell'],sentence,result))
    links = re.findall(r'\[([a-z_]+\.webm)\]\((https://github.com/user-attachments/assets/[0-9a-f-]+)\)', markdown)
    assert len(links) == len(extracted) == 5
    pairs = []
    for (cell, sentence, nb), (name, url), (answer, values) in zip(extracted, links, summaries(markdown), strict=True):
        attachment = compare_audio((HERE/name).read_bytes(), values)
        assert attachment['pcm_sha256'] != nb['pcm_sha256']
        pairs.append(dict(cell=cell, notebook=nb, path=name, url=url, markdown=attachment, same_text=sentence==answer))
    assert [p['same_text'] for p in pairs] == [False,False,False,True,True]
    assert [all(p['markdown']['edge_checks']) for p in pairs] == [False,True,True,True,False]
    return dict(source=digest(WAV_MAP.read_bytes()), cell6=first, pairs=pairs, listened_cells=[6,7,9,12,14,16],
                listened_attachments=[n for n,u in links])


def other_assets(first):
    tree = {s['Path']:s for s in read(HERE/'tree.json')['Data']['Files']}
    keys = ['assets/demo.wav','assets/input_examples/audio_understanding.mp3','assets/input_examples/cxk_original.wav']
    assert 'assets/qa.wav' not in tree and 'assets/mimick.wav' not in tree
    out = {}
    for k in keys:
        v = tree[k]
        rec = dict(url=URL+'/resolve/'+v['Revision']+'/'+k, sha256=v['Sha256'], bytes=v['Size'])
        if k == keys[-1]:
            assert v['Sha256'] == first['sha256'] and v['Size'] == first['bytes']
            rec['match'] = 'cell6_by_metadata'
        else:
            path = HERE/Path(k).name
            assert digest(path.read_bytes()) == rec['sha256'] and path.stat().st_size == rec['bytes']
            pcm = subprocess.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-protocol_whitelist','file,pipe',
                                           '-i',str(path),'-map','0:a:0','-ac','1','-ar','16000','-f','s16le','pipe:1'])
            rec.update(samples_16k=len(pcm)//2, pcm_16k=digest(pcm), listened=True)
        out[k] = rec
    return out


def video(c, documents):
    note, = rows(D/(STEM+'-video.jsonl'))
    assert note['row'] == 522 and not c.media[522].get('source_references')
    clip = inspect_av(c.media[522])
    names = sorted(documents)
    links = [link for n in names if n.endswith('.md') for link in av_links(n, documents[n], clip['path'])]
    assert [v['line'] for v in links] == [464,223]
    assert clip['video']['frames'] == 418 and clip['audio']['samples'] == 224398
    clip.update(ordinary_links=links, viewed_inclusive=[[i,min(i+59,417)] for i in range(0,418,60)],
                listened_mono=True, same_bytes_as_in_tutorial_run_unknown=True)
    api, site = [documents[n].decode('utf-8-sig') for n in names[:2]]
    for code in (api, site):
        for expression in ['MAX_NUM_FRAMES = 64','round(vr.get_avg_fps() / 1)','range(0, len(vr), sample_fps)',
                           'vr.get_batch(frame_idx).asnumpy()', 'Image.fromarray(']:
            assert expression in code
    assert 'frames + [prompt]' in api and 'frames + [user_text]' in site
    assert 'int(i * gap + gap / 2)' in api and 'np.linspace(gap / 2' in site
    assert '"max_slice_nums": 2' in api and 'params["max_slice_nums"] = 1' in site
    assert 'params["max_inp_length"] = 4352' in site and 'msgs=msgs, context=None' in site
    trace = read(HERE/'decode.json')
    assert trace['script'] == digest((D/(STEM+'-cpu.py')).read_bytes())
    assert trace['clip'] == clip['sha256'] and trace['decord'] == '0.6.0'
    before = trace['original']
    assert before['frames'] == 418 and before['indices'] == list(range(0,418,30))
    assert before['seconds'] == list(range(14)) and before['sample_bytes'] == 14*1440*1080*3
    assert before == trace['video_only'] and before['rgb_mean'][11] < 1
    assert trace['synthetic_count']['65']['omitted'] == [32]
    return dict(file=clip, decode=trace, manifest_sha256=digest((HERE/'decode.json').read_bytes()),
                wheel='decord-0.6.0-py3-none-win_amd64.whl',
                wheel_sha256='02665d7c4f1193a330205a791bc128f7e108eb6ae5b67144437a02f700943bad')


def main():
    c = Corpus()
    docs = {n:c.document(repo,n) for repo,n in c.documents if repo == SELF and
            n.startswith('models/MiniCPM-o/0') and n.split('/')[2][:2] in ('01','02','03')
            and n.endswith(('.md','.py','.ipynb'))}
    assert len(docs) == 5
    v = video(c,docs)
    md, nb = [docs[n] for n in sorted(docs)[3:]]
    audio = recordings(md.decode('utf-8-sig'), json.loads(nb)['cells'])
    comparison = other_assets(audio['cell6'])
    report = c.review(STEM+'.jsonl', PREVIOUS+[STEM+'-video.jsonl'])
    assert len(report['images']) == 21 and len(report['sources']) == 5
    assert sum(len(k['refs']) for t in report['images'] for k in t['locations']) == 26
    assert report['progress']['paths'] == 617 and report['progress']['outside'] == 1489
    correct = (2/3)*math.atan(.5**1.5)
    # Smooth integrand after x = u**2. Independently check with a midpoint sum.
    step = math.sqrt(.5)/20000
    approx = math.fsum(2*u**2/(1+u**6)*step for u in ((j+.5)*step for j in range(20000)))
    assert abs(approx-correct) < 1e-9 and math.log(7/8)/8 < 0 < correct
    report.update(script=digest(Path(__file__).read_bytes()), video=v, saved_audio=audio,
                  references=comparison, integral539=dict(shown=math.log(7/8)/8, exact_numeric=correct, midpoint=approx))
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(report['progress']['outside'], report['integral539'])
    print([(p['cell'], p['markdown']['edge_checks']) for p in audio['pairs']])


if __name__ == '__main__':
    main()
