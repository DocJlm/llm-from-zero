"""Input-only dispatch for FP32 and decoded PTQ base/fusion models."""
from reservation_infer import load_bundle,translate
from reservation_fusion import load_fusion,fusion_translate
from reservation_quant_read import load_quantized

BACKENDS={'base','fusion','ptq-base','ptq-fusion'}
def load_backend(path,backend):
    if backend not in BACKENDS:raise ValueError('unknown inference backend')
    if backend.startswith('ptq-'):model,vocab,bundle,storage=load_quantized(path)
    else:
        model,vocab,bundle=(load_fusion(path) if backend=='fusion' else load_bundle(path));storage=None
    expected='reservation-fusion-1' if backend.endswith('fusion') else 'reservation-neural-1'
    if bundle['format']!=expected:raise ValueError('backend/model format mismatch')
    return model,vocab,bundle,storage
def infer_backend(model,vocab,inputs,candidates,backend,max_new_tokens):
    if backend.endswith('fusion'):
        if candidates is None:raise ValueError('fusion backend needs candidate records')
        return fusion_translate(model,vocab,inputs,candidates,max_new_tokens)
    if candidates is not None:raise ValueError('base backend does not accept fusion candidates')
    return translate(model,vocab,inputs,max_new_tokens)
