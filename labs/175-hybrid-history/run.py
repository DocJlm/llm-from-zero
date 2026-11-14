"""Count the dense logical payload of selected Granite 4.0 cache tensors."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def profiles():
    return json.loads((HERE/'profiles.json').read_bytes())


def ledger(p, tokens, batch=1, element_bytes=2):
    if not 0 <= tokens <= p['limit'] or batch < 1 or element_bytes not in (2,4):
        raise ValueError('Unsupported length, batch size or element size')
    attention = p['attention_layers']
    recurrent = p['layers']-attention
    kv = attention*2*batch*tokens*p['kv_heads']*p['head_size']
    conv = recurrent*batch*(p['inner']+2*p['groups']*p['state_size'])*p['conv_kernel']
    state = recurrent*batch*p['ssm_heads']*p['ssm_head_size']*p['state_size']
    return {name:value*element_bytes for name,value in
            [('kv_bytes',kv),('conv_bytes',conv),('ssm_bytes',state),('total_bytes',kv+conv+state)]}


if __name__ == '__main__':
    configs = profiles()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--model', choices=configs, default='h-micro')
    ap.add_argument('--tokens', type=int, default=512)
    ap.add_argument('--batch', type=int, default=1)
    ap.add_argument('--element-bytes', type=int, choices=(2,4), default=2)
    args = ap.parse_args()
    try:
        record = ledger(configs[args.model],args.tokens,args.batch,args.element_bytes)
    except ValueError as err:
        ap.error(str(err))
    print(json.dumps(record,indent=2))
