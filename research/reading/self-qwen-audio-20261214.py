"""Map the displayed audio revision to its token boundaries and a verified FLAC."""
import json
from pathlib import Path
import ast
import subprocess
import re

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, digest, read, blob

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
                       'self-chat-history-20261214.jsonl', 'self-llama3-20261214.jsonl',
                       'self-minicpmo-20261214-video.jsonl', 'self-minicpmo-20261214.jsonl',
                       'self-minicpmo-lora-20261214.jsonl', 'self-minicpm-20261214.jsonl',
                       'self-minimax-m2-20261214.jsonl', 'self-openelm-20261214.jsonl']



HERE = ROOT/'.references'/STEM
REV = '82ddb89afd0269c1d15ba8c12f54975b4132e18d'
GIT = 'b50fb958438081d36e1a14e93dbbc2f329c7f10e'
NAME = '1272-128104-0000.flac'
HF = 'Qwen/Qwen-Audio-Chat'


def files():
    tree = read(HERE/'head.json')
    assert tree['sha'] == REV and tree['id']==HF
    by_name = {r['rfilename']:r for r in tree['siblings']}
    checked = {}
    for name in ('audio.py','tokenization_qwen.py','modeling_qwen.py','config.json','mel_filters.npz',
                 'LICENSE','requirements.txt','qwen.tiktoken','tokenizer_config.json'):
        r = by_name[name]
        buf = (HERE/name).read_bytes()
        assert len(buf)==r['size']
        if 'lfs' in r:
            assert digest(buf)==r['lfs']['sha256']
        else:
            assert blob(buf)==r['blobId']
        checked[name] = dict(bytes=len(buf),sha256=digest(buf),url=f'https://huggingface.co/{HF}/resolve/{REV}/{name}')
    return checked


def tokens(tokenizer):
    ranks = [int(row.split()[1]) for row in (HERE/'qwen.tiktoken').read_bytes().splitlines()]
    assert ranks == list(range(151643))
    tree = ast.parse(tokenizer)
    def value(key):
        item, = [n.value for n in ast.walk(tree) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])==key]
        return item
    langs = len(ast.literal_eval(value('LANGUAGES')))
    assert len(value('SPECIAL_TOKENS').left.elts)==3 and 'range(205)' in ast.unparse(value('EXTRAS'))
    sequence = value('self.AUDIO_ST').elts
    assert sequence[0].value=='[[[AUDIO:modality]]]'
    assert [ast.unparse(t) for t in sequence[-2:]] == ['audio_start_tag','audio_end_tag']
    expanded = [ast.unparse(t) for t in sequence if isinstance(t,ast.Starred)]
    assert len(expanded)==4 and 'LANGUAGES.keys()' in expanded[0]
    assert 'range(3001)' in expanded[1] and all('range(128)' in s for s in expanded[2:])
    pad = len(ranks)+3+205
    start = pad+len(sequence)-2-len(expanded)+langs+3001+128*2
    assert start==155164 and pad==151851 and start==read(HERE/'config.json')['audio']['audio_start_id']
    return dict(pad=pad, start=start, end=start+1, time_tags=3001, languages=langs)


def clip(trace):
    path = HERE/NAME
    buf = path.read_bytes()
    assert blob(buf)=='3b0c844f12abe55b7988eeb62f8553384b0d764f'
    pcm = subprocess.check_output(['ffmpeg','-v','error','-nostdin','-xerror','-protocol_whitelist','file,pipe',
                                   '-i',str(path),'-ac','1','-ar','16000','-f','s16le','pipe:1'])
    assert len(pcm)//2==93680 and digest(pcm)==trace['pcm']
    return dict(url=f'https://github.com/QwenLM/Qwen-Audio/blob/{GIT}/assets/audio/{NAME}',
                bytes=len(buf),sha256=digest(buf),blob=blob(buf),listened_full=True,seconds=len(pcm)/32000)


def binding(web):
    line, = [s.strip() for s in web.splitlines() if s.strip().startswith('ts_pattern = ')]
    pattern = ast.literal_eval(line.split('=',1)[-1].strip())
    assert pattern == r'<\|\d{1,2}\.\d+\|>'
    assert all(re.fullmatch(pattern,f'<|{i*.01:.2f}|>') for i in range(3001))
    assert re.fullmatch(pattern,'<|99.99|>') and not re.fullmatch(pattern,'<|100.00|>')
    assert 'global last_audio' in web and 'last_audio = q[0]' in web
    assert 'AudioSegment.from_file(last_audio' in web and 'len(all_time_stamps) % 2 ==0' in web
    # A text-level counterexample. Compare request-local binding with the last audio in the list.
    def evaluate(request, origin, duration=5.855):
        seconds = [float(v[2:-2]) for v in re.findall(pattern,request)]
        pairs = list(zip(seconds[::2],seconds[1::2]))
        frames = [(int(s*16000),int(e*16000)) for s,e in pairs if 0<=s<e<=duration]
        return dict(matches=len(seconds), complete=bool(seconds) and len(seconds)%2==0,
                    valid=len(frames)==len(pairs) and len(seconds)==2*len(frames)>0,
                    correct_source=origin=='B', retained_intervals=frames)
    samples = [evaluate(x,k) for x,k in [('<|0.50|><|1.50|>','A'),('<|0.50|><|1.50|>','B'),
                                        ('<|1.50|><|0.50|>','B'),('<|5.50|><|6.50|>','B'),
                                        ('<|1.00|>','B')]]
    assert [c['valid'] for c in samples]==[True,True,False,False,False]
    assert samples[0]['retained_intervals']==[(8000,24000)] and not samples[0]['correct_source']
    return samples


def main():
    c = Corpus()
    api, web = [c.document(repo,p).decode('utf-8-sig') for repo,p in sorted(c.documents)
                if repo==SELF and p.startswith('models/Qwen-Audio/') and p.endswith('.md')]
    assert 'assets/audio/'+NAME in api and 'requests.get(' in api and 'history=None' in api
    assert 'gr.Blocks()' in web and 'streamlit run ' in web
    result = c.review(STEM+'.jsonl',PREVIOUS)
    assert [i['representative'] for i in result['images']]==[578,579,580]
    assert result['progress']['paths']==646 and result['progress']['outside']==1460
    src = (HERE/'tokenization_qwen.py').read_text('utf-8-sig')
    for snippet in ['mel_len = L // 160','audio_token_num = (audio_len_after_cnn - 2) // 2 + 1',
                    'audio_span_tokens.append(audio_token_num+2)', 'audio.shape[0] <= 480000']:
        assert snippet in src
    audio = (HERE/'audio.py').read_text('utf-8-sig')
    for snippet in ['AvgPool1d(2, stride=2)', 'max_len_in_batch = max(real_input_audio_lens)',
                    'x[i][:audio_span-2]', 'torch.concat([bos, audio, eos])']:
        assert snippet in audio
    assert 'hidden_states[i][a : b+1] = audios[idx]' in (HERE/'modeling_qwen.py').read_text('utf-8-sig')
    trace = read(HERE/'cpu.json')
    assert trace['driver']==digest((D/(STEM+'-cpu.py')).read_bytes())
    assert trace['stft_columns']==3001 and trace['mel']==[80,3000]
    assert trace['convolution_proxy']==[3000,1500,293,146] and trace['same_mel_after_30s']
    assert len(set(trace['different_cuts']))==2
    for case in [trace['audio'],*trace['synthetic']]:
        n = min(case['samples'],480000)//160
        assert case['spectrogram_frames']==n and case['conv_frames']==(n+1)//2
        assert case['pooled']==(n+1)//4 and case['with_edges']==(n+1)//4+2
    result.update(script=digest(Path(__file__).read_bytes()),files=files(),clip=clip(trace),audio_ids=tokens(src),
                  cpu=trace, cpu_sha256=digest((HERE/'cpu.json').read_bytes()), selection_cases=binding(web))
    (MAN/(STEM+'.json')).write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(result['audio_ids'],result['progress']['by_repository'][SELF])


if __name__=='__main__':
    main()
