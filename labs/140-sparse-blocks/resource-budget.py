"""Analytical estimates only; no fabricated memory or latency measurements."""
import argparse
from common import fresh,save
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);a=ap.parse_args();out=fresh(a.output)
    rows=[]
    for n in [32768,131072,524288,1048576]:
        dense=2*64*128*n*n;idx=4*128*n*n;main=4*64*128*n*16*128
        rows.append({'tokens':n,'GQA_attention_FLOPs':dense,'index_FLOPs':idx,'main_sparse_FLOPs':main,'attention_ratio':dense/(idx+main),'KV_cache_BF16_bytes_per_layer':2*n*4*128*2})
    tiny=[]
    for n in [64,128,256]:
        tiny.append({'batch':2,'tokens':n,'one_main_logits_float64_bytes_per_layer':2*4*n*n*8,'one_index_logits_float64_bytes_per_layer':2*2*n*n*8})
    save(out/'estimates.json',{'kind':'formula_estimates_not_measurements','attention_only_assumptions':{'Hq':64,'Hkv':4,'head_dim':128,'index_dim':128,'block_size':128,'topk':16},'rows':rows,'tiny_dense_mask_reference':tiny,
      'limits':['TinyPyTorch reference materializes full score matrices and masks;not a sparse speed kernel','KVcache estimate storesall historical KV;selection alone doesnot evict cache','Actualmemory includesweights,optimizer,activations,tempbuffers,communication;no measuredhardwareorcostinthisfile']})
    print({'formula_scenarios':4,'tiny_matrix_estimates':3,'measured':False})
if __name__=='__main__':main()
