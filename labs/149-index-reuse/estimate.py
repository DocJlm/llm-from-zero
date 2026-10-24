"""Explicit shape/storage accounting; no speed or hardware peak measurement."""
import argparse,itertools
from common import output_dir,write_json
def parameter_count(c):
 h=c.hidden;n=c.streams;attn=h*c.q_rank+c.q_rank*c.heads*(c.nope_dim+c.rope_dim)+h*(c.kv_rank+c.rope_dim)+c.kv_rank*c.heads*(c.nope_dim+c.value_dim)+2*h*c.heads*c.value_dim+c.q_rank+c.kv_rank+c.heads
 idx=c.q_rank*c.index_heads*c.index_dim+h*c.index_dim+2*c.index_dim+h*c.index_heads;hc=(2*n*n*h+2*n+2) if n>1 else 0;head=(n*n*h+n+1) if n>1 else 0
 return 2*c.vocab*h+c.layers*(attn+3*h*c.ffn+2*h+2*hc)+sum(x=='F' for x in c.indexer_types)*idx+h+head
def main(out):
 from model import Config
 out=output_dir(out);variants=[]
 for streams,layout in itertools.product([1,4],[('F',)*6,('F','S','S','F','S','S')]):
  c=Config(streams=streams,indexer_types=layout);p=parameter_count(c);variants.append({'streams':streams,'layout':list(layout),'parameters':p,'FP32_weights_grad_adam_bytes':16*p})
 c=Config();cases=[]
 for b,t,bytes_ in itertools.product([1,2,8],[128,600,1674,2048],[2,4,8]):
  main=b*t*c.layers*(c.kv_rank+c.rope_dim)*bytes_;idx=b*t*c.indexer_types.count('F')*c.index_dim*bytes_;positions=b*t*(3*8+1);selected=b*min(t,c.top_k)*c.layers*8;lastlogits=b*c.vocab*bytes_;cases.append({'batch':b,'physical_slots':t,'element_bytes':bytes_,'main_KV':main,'index_keys':idx,'token_layout':positions,'last_selected_indices':selected,'last_logits':lastlogits,'stored_tensor_total_bytes':main+idx+positions+selected+lastlogits})
 result={'passed':True,'variants':variants,'storage_cases':cases,'DDP_design':[{'cards':n,'global_questions':32,'mode_samples_per_rank':64//n,'questions_per_rank':32//n} for n in [1,2,4,8]],'omits':['training activations','index scores','dense KL teacher attention','expanded K/V and gathered attention','allocator and communication buffers','metadata strings','checkpoint serialization copies'],'measured_peak_memory':None,'measured_speed':None,'GPU_executed':False};write_json(out/'estimates.json',result);print({'variants':variants,'static_storage_cases':len(cases)})
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args();main(a.out)
