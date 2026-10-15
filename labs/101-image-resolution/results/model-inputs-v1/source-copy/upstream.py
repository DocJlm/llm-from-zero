"""Optional offline comparisons to pinned, locally present source; never downloads weights."""
import ast
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
from types import SimpleNamespace
import warnings

import numpy as np


class Backend:
    def __init__(self,repo,model_files=None,with_internvl=False):
        self.repo=Path(repo)
        os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
        import torch
        import transformers
        from transformers import AutoProcessor,Qwen2VLConfig,Qwen2VLProcessor,Qwen2TokenizerFast
        if transformers.__version__!='4.57.3':raise RuntimeError('Expected Transformers4.57.3')
        manifest=json.loads((self.repo/'research/manifests/multimodal-resolution-qwen2-vl-code-v1.json').read_text(encoding='utf-8'))
        self.model=Path(model_files) if model_files else self.repo/'.references/multimodal-resolution/qwen2-vl-code-v1/model'
        for record in manifest['model_files']:
            path=self.model/record['name']
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=record['identity']['sha256']:
                raise RuntimeError('Missing or changed fixed model metadata: '+str(path))
        self.source_checks=[]
        for record in manifest['code_files']:
            if 'installed_identity' not in record:continue
            suffix=record['name'].removeprefix('src/transformers/')
            path=Path(transformers.__file__).parent/suffix
            digest=hashlib.sha256(path.read_bytes()).hexdigest()
            if digest!=record['identity']['sha256']:raise RuntimeError('Changed installed source: '+suffix)
            self.source_checks.append(dict(module=suffix,sha256=digest))
        torch.set_num_threads(1)
        auto=AutoProcessor.from_pretrained(self.model,local_files_only=True,trust_remote_code=False,use_fast=False)
        tokenizer=Qwen2TokenizerFast.from_pretrained(self.model,local_files_only=True)
        self.processor=Qwen2VLProcessor(auto.image_processor,tokenizer,auto.video_processor,chat_template=auto.chat_template)
        self.config=Qwen2VLConfig.from_pretrained(self.model,local_files_only=True)
        self.carrier=SimpleNamespace(config=self.config)
        self.torch=torch
        self.metadata=dict(packages={k:importlib.metadata.version(k) for k in ['torch','torchvision','transformers','numpy','pillow','tokenizers','jinja2']},
            source_checks=self.source_checks,model_revision=manifest['model_revision'],remote_code=False,
            image_processor=type(auto.image_processor).__name__,tokenizer=type(tokenizer).__name__,video_processed=False)
        self.dynamic=None;self.shuffle=None
        if with_internvl:self._load_internvl()

    def _load_internvl(self):
        manifest=json.loads((self.repo/'research/manifests/multimodal-resolution-internvl15-code-v1.json').read_text(encoding='utf-8'))
        records={Path(r['identity']['path']).name:r for r in manifest['records']}
        sources={}
        for name in ['README.md','modeling_internvl_chat.py']:
            record=records[name];path=self.repo/record['identity']['path']
            data=path.read_bytes()
            if hashlib.sha256(data).hexdigest()!=record['identity']['sha256']:raise RuntimeError('Changed fixed InternVL source')
            sources[name]=data.decode('utf-8')
        # Execute only the already reviewed2 preprocessing functions, not Markdown examples or model imports.
        fragment='\n'.join(sources['README.md'].splitlines()[187:239])
        tree=ast.parse(fragment)
        assert [node.name for node in tree.body]==['find_closest_aspect_ratio','dynamic_preprocess']
        scope={};exec(compile(tree,'pinned-internvl-readme188-239','exec'),scope)
        self.dynamic=scope['dynamic_preprocess']
        full=ast.parse(sources['modeling_internvl_chat.py'])
        nodes=[n for n in ast.walk(full) if isinstance(n,ast.FunctionDef) and n.name=='pixel_shuffle']
        assert len(nodes)==1 and nodes[0].lineno==168 and nodes[0].end_lineno==182
        method=ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[]))
        scope={'warnings':warnings};exec(compile(method,'pinned-internvl-model168-182','exec'),scope)
        self.shuffle=scope['pixel_shuffle']
        self.metadata['internvl']=dict(revision=manifest['revision'],functions=['README188-239','model168-182'],
            source_identities=[records[name]['identity'] for name in sources],model_class_imported=False)

    def process(self,images,text,min_pixels,max_pixels):
        content=[{'type':'image'} for _ in images]+[{'type':'text','text':text}]
        prompt=self.processor.apply_chat_template([{'role':'user','content':content}],tokenize=False,
            add_generation_prompt=True,add_vision_id=True)
        output=self.processor(text=[prompt],images=images,return_tensors='np',
            images_kwargs=dict(min_pixels=min_pixels,max_pixels=max_pixels),
            text_kwargs=dict(truncation=False,padding=False,return_mm_token_type_ids=True))
        return prompt,output

    def geometry(self,p):
        from transformers.models.qwen2_vl.image_processing_qwen2_vl import smart_resize
        return list(smart_resize(**p))

    def patches(self,images):
        output=self.processor.image_processor(images=images,do_resize=False,do_normalize=False,do_rescale=False,return_tensors='np')
        return output['pixel_values']

    def positions(self,p):
        from transformers.models.qwen2_vl.modeling_qwen2_vl import Qwen2VLModel
        t=self.torch
        pos,delta=Qwen2VLModel.get_rope_index(self.carrier,t.tensor([p['input_ids']]),
            image_grid_thw=t.tensor(p['grids']),attention_mask=t.tensor([p['attention_mask']]))
        return pos[:,0].tolist(),int(delta[0,0])

    def merge(self,p):
        y,x,c=np.indices((p['height'],p['width'],p['channels']))
        source=self.torch.tensor(100*y+10*x+c).unsqueeze(0)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            result=self.shuffle(SimpleNamespace(ps_version=p['version']),source)
        return result[0].numpy(),[str(w.message) for w in caught]
