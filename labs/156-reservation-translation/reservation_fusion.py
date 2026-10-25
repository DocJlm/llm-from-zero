"""Learned fusion model and input-only inference. No generator, truth or scorer imports."""
import torch
from torch import nn
from reservation_model import Translator,architecture,state_digest
from reservation_infer import pad
from reservation_io import Vocabulary
from reservation_fusion_io import encode_fusion

INPUT_LIMIT=2048
def fusion_architecture(vocabulary_size,extension_seed=4113):
    return {**architecture('student',vocabulary_size),'kind':'fusion','input_limit':INPUT_LIMIT,'extension_seed':extension_seed}

class FusionTranslator(Translator):
    def __init__(self,config):
        if config!=fusion_architecture(config['vocabulary_size'],config['extension_seed']) or type(config['extension_seed']) is not int:raise ValueError('unsupported fusion architecture')
        super().__init__(architecture('student',config['vocabulary_size']))
        self.common_initial_digest=state_digest(self.state_dict())
        original=self.source_position.weight.detach().clone()
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(config['extension_seed']);extended=nn.Embedding(INPUT_LIMIT,config['d_model']);nn.init.xavier_uniform_(extended.weight)
            with torch.no_grad():extended.weight[:original.shape[0]].copy_(original)
        self.source_position=extended;self.config=dict(config)

def common_state(model):
    state=dict(model.state_dict());state['source_position.weight']=state['source_position.weight'][:192]
    return state

def load_fusion(path):
    bundle=torch.load(path,map_location='cpu',weights_only=True)
    if bundle.get('format')!='reservation-fusion-1':raise ValueError('unknown fusion bundle')
    vocab=Vocabulary(bundle['vocabulary'])
    if len(vocab.tokens)!=bundle['architecture']['vocabulary_size'] or state_digest(bundle['state'])!=bundle['state_digest']:raise ValueError('fusion model vocabulary/digest mismatch')
    model=FusionTranslator(bundle['architecture']);model.load_state_dict(bundle['state'],strict=True);model.eval()
    return model,vocab,bundle

def fusion_translate(model,vocab,inputs,candidates,max_new_tokens=127):
    source=pad(encode_fusion(inputs,candidates,vocab,model.config['input_limit']))
    generated,ended=model.generate(source,max_new_tokens);responses=[]
    for row,ids,done in zip(inputs,generated.tolist(),ended.tolist()):
        text=vocab.decode(ids)
        responses.append({'id':row['id'],'instruction_lang':row['instruction_lang'],'response':text if done else '',
                          'raw_response':text,'generation_status':'eos' if done else 'budget_exhausted',
                          'generated_tokens':next((i for i,t in enumerate(ids[1:],1) if t==2),len(ids)-1)})
    return responses
