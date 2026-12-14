"""Inspect a frozen audiovisual example, model configuration and local client counterexamples."""
import json
from pathlib import Path
import ast
from types import SimpleNamespace
import subprocess

import numpy as np
from systems_av_evidence import inspect_av
from systems_media_evidence import original, local, rows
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
                       'self-qwen15-20261214.jsonl', 'self-qwen2vl-20261214-motion.jsonl',
                       'self-qwen2vl-20261214.jsonl', 'self-qwen25-20261214.jsonl',
                       'self-qwen2-20261214.jsonl']



HERE = ROOT/'.references'/STEM
MOTION = STEM+'-motion.jsonl'
MODELS = [('30B-A3B','a1a366ff9f1a9dbdee99ace32deebb29a1bb52cb','23665bace1ee31b9894a9a0b588ab924a83875d8'),
          ('4B','ebb281ec70b05090aa6165b016eac8ec08e71b17','22be8bb79043d39840ca5e70d7a2dab80311602c')]


def configuration(size,revision,oid):
    model=f'Qwen3-VL-{size}-Instruct'
    folder=HERE/model
    head=read(folder/'head.json')
    raw=(folder/'config.json').read_bytes()
    assert head['sha']==revision and head['id']=='Qwen/'+model
    meta,=[x for x in head['siblings'] if x['rfilename']=='config.json']
    assert meta['blobId']==blob(raw)==oid and meta['size']==len(raw)
    assert head['cardData']['license']=='apache-2.0'
    data=json.loads(raw)
    v,t=data['vision_config'],data['text_config']
    assert (v['patch_size'],v['spatial_merge_size'])==(16,2)
    if size=='4B':
        assert 'num_experts' not in t and v['deepstack_visual_indexes']==[5,11,17]
    else:
        assert (t['num_experts'],t['num_experts_per_tok'])==(128,8)
        assert v['deepstack_visual_indexes']==[8,16,24]
    images=[]
    for w,h,expected in [(1248,9376,11427),(256,32,8),(1440,800,1125)]:
        side=v['patch_size']*v['spatial_merge_size']
        assert w%side==h%side==0 and (w//side)*(h//side)==expected
        images.append(dict(wh=[w,h],grid_wh=[w//side,h//side],positions=expected))
    return dict(url=f'https://huggingface.co/Qwen/{model}/blob/{revision}/config.json',
                blob=oid,sha256=digest(raw),card_license=head['cardData']['license'],
                architecture=data['architectures'],indices=v['deepstack_visual_indexes'],
                expert_count=t.get('num_experts'),top=t.get('num_experts_per_tok'),figure_759=images)


def video(c):
    note,=rows(D/MOTION)
    assert note['row']==724 and note['path']==c.media[724]['path']
    row=c.media[724]
    original(row)
    info=inspect_av(row)
    assert info['video']['frames']==121 and info['video']['last']=='5.000000'
    assert [x['codec_type'] for x in info['streams']]==['video','audio']
    stereo=subprocess.check_output(['ffmpeg','-xerror','-nostdin','-loglevel','error','-protocol_whitelist',
                                    'file,pipe','-i',str(local(row)),'-map','0:a:0','-f','f32le','pipe:1'])
    audio=np.frombuffer(stereo,dtype='<f4').reshape(-1,2)
    assert audio.shape==(242688,2) and all(np.count_nonzero(audio,axis=0)>0)
    assert info['audio']['samples']==80896
    info.update(stereo_sha256=digest(stereo),nonzero=np.count_nonzero(audio,axis=0).tolist(),
                viewed=121,thumbnail_wh=[192,108],heard_seconds=80896/16000)
    return info


def clients(simple,video):
    # Only pinned function definitions. No imports from the clients, sockets, media reads or server.
    def functions(raw,sha):
        assert digest(raw)==sha
        tree=ast.parse(raw.decode('utf-8-sig'))
        tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef)]
        log=[]
        ctx={'__builtins__':{'print':log.append,'Exception':Exception,'str':str},
             'API_BASE_URL':'mock://unused','requests':SimpleNamespace()}
        exec(compile(tree,'frozen-functions','exec'),ctx)
        return ctx,log
    app,log=functions(simple,'71dbf4f0d5caf450f959dd989c1e293ef0170cf20ceb91a28a8de4f2505582d8')
    clip,_=functions(video,'a491cc3937d5f5c6d9533af38b38f7a09bde06202923895904ab8a7c75cd4c85')
    body=dict(response='Error: fixture',usage=dict(prompt_tokens=0,completion_tokens=0,total_tokens=0))
    tests={}
    for ctx,fn in [(app,'test_text_chat'),(app,'test_image_chat'),(clip,'test_video_conversation')]:
        def post(url,*,json,headers):
            assert url=='mock://unused/v1/chat/completions'
            payloads.append(json)
            return SimpleNamespace(status_code=status,text='fixture',json=lambda:body)
        ctx['requests'].post=post
        tests[fn]={}
        for status in (200,503):
            payloads=[]
            result=ctx[fn]()
            assert len(payloads)==1 and result==(status==200)
            tests[fn][str(status)]=result
            if ctx is clip:
                media=payloads[0]['messages'][0]['content'][0]
                assert media['video']=='./test_video.mp4' and media['fps']==1.0
    app.update(test_health_check=lambda:True,test_text_chat=lambda:True,test_image_chat=lambda:False)
    log.clear()
    app['main']()
    assert '图像对话: ❌ 失败' in log and 'API服务运行正常' in log[-1]
    return dict(transport='stub',network_calls=0,error_body_accepted=tests,summary_with_image_failure=True)


def main():
    c=Corpus()
    def pick(end):
        name,=[p for repo,p in c.documents if repo==SELF and p.startswith('models/Qwen3-VL/') and p.endswith('/'+end)]
        return c.document(SELF,name)
    for suffix in ('simple','video'):
        src=pick('api_server_qwen3vl_'+suffix+'.py').decode('utf-8-sig')
        assert 'response=f"Error: {str(e)}"' in src and 'usage={"prompt_tokens": 0' in src
    run=clients(pick('test_simple_api.py'),pick('test_video_api.py'))
    config=[configuration(*args) for args in MODELS]
    arch=pick('01-Qwen3-VL-MoE-模型结构解析-Blog.md').decode('utf-8-sig')
    assert '默认60个专家' in arch and 'top-k=4' in arch
    train=pick('train_qwen3_vl.py').decode('utf-8-sig')
    comp=pick('compare_qwen3_vl_infer.py').decode('utf-8-sig')
    assert 'NUM_TEST_SAMPLES = 5' in comp and 'ds["test"].select(range(NUM_TEST_SAMPLES))' in comp
    assert re.search(r'^BASE_MODEL_ID = ".*/Qwen3-VL-4B-Instruct"',comp,re.M)
    assert re.findall(r'^\s*model_id = ".*/(Qwen[^"]+)"',train,re.M)==['Qwen3-VL-4B-Instruct']
    for term in ['data_fraction = 0.002','per_device_train_batch_size=8','gradient_accumulation_steps=1',
                 'num_train_epochs=8','eval_dataset=eval_dataset','"lora_rank": 128']:
        assert term in train
    assert 'eval_strategy=' not in train and '.evaluate(' not in train
    # Illustrative arithmetic, one update per batch. Start each epoch with a fresh batch.
    steps={str(batch):dict(keep_tail=((152+batch-1)//batch)*8,drop_tail=(152//batch)*8)
           for batch in (1,8,16)}
    assert steps['1']==dict(keep_tail=1216,drop_tail=1216)
    assert steps['8']==dict(keep_tail=152,drop_tail=152)
    assert steps['16']==dict(keep_tail=80,drop_tail=72)
    counts=[(13,256,269),(2768,266,3034),(324,240,564)]
    assert all(a+b==total for a,b,total in counts)
    motion=video(c)
    report=c.review(STEM+'.jsonl',PREVIOUS+[MOTION])
    assert len(report['images'])==34 and sum(len(t['locations']) for t in report['images'])==34
    assert report['progress']['paths']==787 and report['progress']['outside']==1319
    assert report['progress']['by_repository'][SELF]==188
    report.update(script=digest(Path(__file__).read_bytes()),av_helper=digest((D/'systems_av_evidence.py').read_bytes()),
                  video=motion,model_metadata=config,clients=run,conditional_steps_by_global_batch=steps,
                  transcribed_usage=counts)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(run,steps,report['progress']['outside'])


if __name__=='__main__':
    main()
