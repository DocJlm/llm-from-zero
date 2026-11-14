from run import ledger, profiles

cfg = profiles()
for name,p in cfg.items():
    flat = p['attention_layers']==p['layers']
    for t in (0,1,512,4096,p['limit']):
        r = ledger(p,t)
        assert r['total_bytes']==r['kv_bytes']+r['conv_bytes']+r['ssm_bytes']
        assert r['kv_bytes']==t*ledger(p,1)['kv_bytes']
        assert (r['ssm_bytes']==r['conv_bytes']==0)==flat
        assert r['ssm_bytes']==ledger(p,0)['ssm_bytes']
        assert r['conv_bytes']==ledger(p,0)['conv_bytes']
        assert ledger(p,t,2)==ledger(p,t,1,4)=={k:2*v for k,v in r.items()}
    try:
        ledger(p,p['limit']+1)
    except ValueError:
        pass
    else:
        raise AssertionError('length above context limit accepted')
h, plain = cfg['h-micro'], cfg['micro']
fixed = ledger(h,0)['total_bytes']
saving = ledger(plain,1)['kv_bytes']-ledger(h,1)['kv_bytes']
first_shorter = fixed//saving + 1
assert ledger(h,first_shorter-1)['total_bytes']>=ledger(plain,first_shorter-1)['total_bytes']
assert ledger(h,first_shorter)['total_bytes']<ledger(plain,first_shorter)['total_bytes']
print('Checked four profiles, length and batch scaling; H-Micro first smaller at',first_shorter,'tokens.')
