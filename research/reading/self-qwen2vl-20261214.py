"""Reconcile two motion files and 21 stills with the frozen Qwen2-VL tutorial."""
import json
from pathlib import Path
import math
import subprocess
from types import SimpleNamespace
from zipfile import ZipFile

import numpy as np

from systems_av_evidence import inspect_av
from systems_media_evidence import original, local, anchors, rows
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
                       'self-minimax-m2-20261214.jsonl', 'self-openelm-20261214.jsonl',
                       'self-qwen-audio-20261214.jsonl', 'self-qwen7b-20261214.jsonl',
                       'self-qwen15-20261214.jsonl']



HERE = ROOT/'.references'/STEM
MOTION = STEM+'-motion.jsonl'


def decode(row,opts):
    return subprocess.check_output(['ffmpeg','-xerror','-nostdin','-loglevel','error','-protocol_whitelist',
                                    'file,pipe','-i',str(local(row)),*opts,'pipe:1'])


def motion(c):
    notes=rows(D/MOTION)
    assert [r['row'] for r in notes]==[606,612,757,760]
    records={}
    for i,j in [(606,760),(612,757)]:
        a,b=c.media[i],c.media[j]
        for r in (a,b):
            original(r)
        assert a['blob_sha']==b['blob_sha'] and a['bytes']==b['bytes']
        info=inspect_av(a)
        assert info['video']['frames']==167
        info['rows']=[i,j]
        info['linked']=[]
        for r in (a,b):
            for ref in r.get('source_references',[]):
                path=ref['path']
                links=list(anchors(c.document(SELF,path),path,r['path']))
                assert links
                info['linked'].extend(links)
        records[str(i)]=info
    vid=records['606']
    assert [x['codec_type'] for x in vid['streams']]==['video','audio']
    assert vid['streams'][0]['avg_frame_rate']=='30/1'
    assert vid['streams'][1]['channels']==2 and vid['streams'][1]['sample_rate']=='44100'
    assert len(records['612']['streams'])==1 and len(records['612']['linked'])==2
    pcm=decode(c.media[606],['-map','0:a:0','-f','f32le'])
    raw=np.frombuffer(pcm,dtype='<f4').reshape(-1,2)
    assert raw.shape==(245760,2) and not np.count_nonzero(raw)
    vid['stereo']=dict(samples_per_channel=len(raw),nonzero=[0,0],format='f32le',sha256=digest(pcm))
    def small(i):
        data=decode(c.media[i],['-map','0:v:0','-fps_mode','passthrough','-vf','scale=160:90:flags=area',
                                '-pix_fmt','rgb24','-f','rawvideo'])
        records[str(i)]['rgb160x90']=digest(data)
        return np.frombuffer(data,np.uint8).reshape(167,90,160,3).astype(np.int16)
    error=np.abs(small(606)-small(612)).mean(axis=(1,2,3))
    assert np.all(error>0) and max(error)<2.3
    return dict(media=records,mae=dict(mean=float(error.mean()),max=float(error.max())),
                frames_viewed_per_file=167,thumbnail_wh=[192,108])


def probe(source):
    meta=read(HERE/'qwen-vl-utils-0.0.8.json')
    wheel,=[r for r in meta['urls'] if r['filename'].endswith('-none-any.whl')]
    archive=HERE/wheel['filename']
    checksum=digest(archive.read_bytes())
    assert checksum==wheel['digests']['sha256']=='2988aa08256f3d7ee6f08d7b27b004e840608b61ed36d0b32d1775be56a1639d'
    with ZipFile(archive) as z:
        raw=z.read('qwen_vl_utils/vision_process.py')
    assert digest(raw)=='6ca111565a3da9c666aded4e9107a98aa47513d5a012dc9442eb64518d6a31c4'
    assert raw.decode().splitlines()==source.splitlines()
    # Only the constants and six inspected functions at L24–162, with a shape recorder.
    # No import of the package, media fetch, resizing of actual images or model execution.
    class Probe:
        def convert(self,mode):
            assert mode=='RGB'
            return self
        def resize(self,wh):
            return wh
    ctx=dict(math=math,Image=SimpleNamespace(Image=Probe))
    exec(compile('\n'.join(raw.decode().splitlines()[23:162]),'vision_process.py:24-162','exec'),ctx)
    def wh(h,w):
        return ctx['fetch_image'](dict(image=Probe(),resized_height=h,resized_width=w))
    train,valid=wh(500,100),wh(100,500)
    assert train==(112,504) and valid==(504,112)
    n=ctx['smart_nframes']({},167,30)
    assert n==12
    # Independently evaluate the helper's rounded linear grid without a tensor library.
    indices=[round(i*166/(n-1)) for i in range(n)]
    assert 'torch.linspace(0, total_frames - 1, nframes).round().long()' in source
    h,w=ctx['smart_resize'](480,852,min_pixels=ctx['VIDEO_MIN_PIXELS'],max_pixels=ctx['VIDEO_MAX_PIXELS'])
    assert (h,w)==(476,840) and ctx['VIDEO_TOTAL_PIXELS']*2/n>=ctx['VIDEO_MAX_PIXELS']
    return dict(url=wheel['url'],sha256=checksum,file_sha256=digest(raw),license=meta['info']['license'],
                train_wh=train,valid_wh=valid,video_wh=[w,h],frames=n,calculated_indices=indices)


def main():
    c=Corpus()
    def get(end):
        p,=[p for repo,p in c.documents if repo==SELF and p.startswith('models/Qwen2-VL/') and p.endswith('/'+end)]
        return c.document(SELF,p).decode('utf-8-sig')
    for name in ('api_server_image.py','api_server_image_and_video.py'):
        assert 'videos=video_inputs' in get(name)
    assert './space_woaudio.mp4' in get('fastapi_request_video.py')
    assert './space_woaudio.mp4' in get('01-Qwen2-VL-2B-Instruct FastApi 部署调用.md')
    assert './space_woaudio.mp4' in c.document(SELF,'models/Qwen3-VL/04-Qwen3-VL-4B-Instruct-vLLM.md').decode()
    assert '1分钟57秒' in get('05-Qwen2-VL-2B-Instruct Lora 微调 SwanLab 可视化记录版.md')
    lesson=get('06-Qwen2-VL-2B-Instruct Lora 微调案例 - LaTexOCR.md')
    assert '8分钟51秒' in lesson and 'qwen-vl-utils==0.0.8' in lesson
    for text in [lesson,get('train.py')]:
        sizes=re.findall(r'"resized_height": (\d+),\s*"resized_width": (\d+)',text)
        assert sizes[:2]==[('500','100'),('100','500')]
        assert 'experiment_name="7B-1kdata"' in text and 'Qwen/Qwen2-VL-2B-Instruct' in text
    dimensions=probe(get('vision_process.py'))
    av=motion(c)
    report=c.review(STEM+'.jsonl',PREVIOUS+[MOTION])
    assert len(report['images'])==21 and sum(len(x['locations']) for x in report['images'])==23
    assert report['progress']['paths']==690 and report['progress']['outside']==1416
    assert report['progress']['by_repository'][SELF]==285
    report.update(script=digest(Path(__file__).read_bytes()),av_helper=digest((D/'systems_av_evidence.py').read_bytes()),
                  motion=av,dimensions=dimensions)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(dimensions,report['progress']['by_repository'][SELF])


if __name__=='__main__':
    main()
