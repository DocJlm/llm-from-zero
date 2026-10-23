from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as Q
import json,hashlib,itertools,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-primary-v1'
def put(name,v):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
def rec(p):return {'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
# Manually transcribed two Hy columns after actually viewing both full 40-row images.
raw='''SWE-bench Multilingual|68.3|75.8
SWE-bench Verified|74.4|78.0
SWE-bench Pro|46.0|57.9
Terminal-Bench 2.1|58.0|71.7
NL2repo|35.3|45.6
DeepSWE|0.9|28.0
Hy-Backend 2.0 (internal)|12.2|25.0
Hy-SWE Max (internal)|30.0|49.0
Hy-CompanyBench (internal)|8.3|41.7
BrowseComp|67.1|84.2
WideSearch|67.8|76.4
DeepSearchQA|82.8|91.0
MCP atlas (public)|66.1|79.1
Toolathlon|32.1|48.5
Apex-Agent (pass@1)|12.4|25.6
ClawEval (pass^3)|55.0|68.5
WildClawBench (35,text-only)|45.3|53.6
SkillsBench (79,text-only)|29.1|55.3
e-bench (internal)|10.9|50.2
Hy-FinModelBench (internal)|26.6|69.0
ProdBench (internal,pass^3)|10.3|23.0
Hy-SkillsWorld (internal)|26.4|45.8
HLE (with tools,text-only)|35.4|53.2
Hy-Euler pro (with tools,internal)|2.3|24.2
GPQA Diamond|87.2|90.4
HLE (no tools,text-only)|30.0|37.0
FrontierScience-Research|19.0|21.3
FrontierScience-Olympiad|70.0|74.8
USAMO 2026|37.3|72.0
MathArena Apex|12.6|38.7
ArxivMath|46.1|52.2
HorizonMath (pass@12)|1.8|7.1
Hy-Math (internal)|26.1|60.9
PHYBench|71.4|77.4
CMT-Benchmark|19.4|37.8
IMOAnswerBench|84.3|90.0
SuperChem|47.0|54.9
CL-bench|22.8|23.8
CL-bench life|15.7|17.0
AA-LCR|66.3|73.4'''
rows=[]
for line in raw.splitlines():
 name,a,b=line.split('|');delta=Q(b)-Q(a);assert delta>0
 rows.append({'benchmark':name,'preview_in_formal_table':a,'formal':b,'difference_in_reported_score_units':str(delta),'causal_or_statistical_significance_claimed':False})
assert len(rows)==40
original='''GPQA-Diamond|87.2|80.9
HLE (no tools,text-only; foreign full set)|30.0|17.5
PHYBench|71.4|50.9
FrontierSci-Olympiad|70.0|63.3
IMOAnswerBench|84.3|74.9
ARC-AGI-1|62.4|50.7
Tsinghua Math PhD Qual Spring2026|88.4|66.5
Princeton Phys PhD Qual Jan2026|77.5|56.5
China HS Bio Olympiad CHSBO2025|87.8|82.9
SWE-bench Multilingual|68.3|40.8
SWE-bench Verified|74.4|53.0
SWE-bench Pro|46.0|28.6
Terminal-Bench 2.0|54.4|23.2
Hy-Backend (CC scaffold,internal)|54.7|24.3
Hy-Vibe (internal)|50.5|28.5
Hy-SWE Max (CC scaffold,internal)|30.0|8.3
BrowseComp (context management)|67.1|28.7
WideSearch|70.2|53.9
FinSearchComp T2+T3|62.2|43.3
Seal-0-260320|55.0|33.3
Tau2-bench Telco+Retail|86.1|76.7
Webarena text-only|56.2|40.7
ClawEval-260325 pass^3|55.0|32.4
WildClawBench text-only|45.3|33.7
SkillsBench 72|25.6|10.8
AdvancedIF CIF&CC|79.5|72.4
AA-LCR|66.3|56.0
LongBench v2 <128k|65.4|56.4
CLBench|22.8|17.2
CLBench-life|15.7|8.5'''
early=[dict(zip(['benchmark','preview','Hy2_in_preview_table'],x.split('|'))) for x in original.splitlines()];assert len(early)==30
base=[]
for line in (C/'Hy3-preview/README.md').read_text(encoding='utf8').splitlines():
 if not line.startswith('|'):continue
 cells=[x.strip().replace('**','') for x in line.strip('|').split('|')]
 if len(cells)==7 and re.fullmatch(r'\d+-shot',cells[2]):
  vals=list(map(Q,cells[3:]));base.append({'benchmark':cells[1],'shots':cells[2],'Kimi_K2':str(vals[0]),'DeepSeek_V3':str(vals[1]),'GLM_45':str(vals[2]),'Hy3_preview_base':str(vals[3]),'strict_highest_in_this_row':vals[3]>max(vals[:3])})
assert len(base)==20
metrics=[]
for name,a,b in [('hallucination','12.5','5.4'),('commonsense_error','25.4','12.7'),('multiturn_issue','17.4','7.9'),('MRCR_score','42.9','75.1'),('product_task_completion','72','90'),('intent_accuracy','98.28','98.94'),('game_assistant_hallucination','4.5','2.8')]:
 a,b=Q(a),Q(b);metrics.append({'name':name,'before':str(a),'after':str(b),'percentage_points':str(b-a),'relative_percent':str((b-a)/a*100),'same_source_report_only':True,'raw_samples_and_uncertainty_not_available':True})
put('benchmark-arithmetic-v1.json',{'passed':True,'scope':'Original arithmetic on explicitly transcribed reported numbers, not model evaluation','base_20':base,'preview_release_30':early,'formal_40':rows,'formal_all_40_reported_higher':True,'aggregate_ranking_computed':False,'internal_metric_units':metrics,'expert_rating':{'experts_reported':270,'Hy3':'2.67','GLM5.1':'2.51','scale_max':4,'difference':'0.16','not_win_rate':True,'tasks_and_uncertainty_unknown':True},'known_evaluation_changes':['Terminal2.0 vs2.1','Skills72 vs79','HyBackend vsHyBackend2.0','WideSearch70.2 vsretrospective67.8','preview non-thinking subsets vsformal highest-effort statement'],'sources':[rec(C/'Hy3-preview/README.md'),rec(C/'official/images/hy3-preview-38.png'),rec(C/'Hy3/assets/benchmark-appendix.png'),rec(C/'official/images/hy3-10.png'),rec(C/'official/hy3-content.md')]})
configs={n:json.loads((C/'hf'/n/'config.json').read_bytes()) for n in ['Hy3-preview','Hy3-preview-Base','Hy3','Hy3-FP8']};dims=['hidden_size','num_attention_heads','num_key_value_heads','head_dim','intermediate_size','moe_intermediate_size','num_hidden_layers','num_nextn_predict_layers','first_k_dense_replace','num_experts','num_shared_experts','num_experts_per_tok','vocab_size','max_position_embeddings']
for d in configs.values():assert [d[k] for k in dims]==[configs['Hy3'][k] for k in dims]
d=configs['Hy3'];H=d['hidden_size'];hq=d['num_attention_heads'];hk=d['num_key_value_heads'];dim=d['head_dim'];layers=d['num_hidden_layers'];expert=d['moe_intermediate_size'];vocab=d['vocab_size'];moe=layers-d['first_k_dense_replace'];parts={'attention_projection_weights':layers*(2*H*hq*dim+2*H*hk*dim),'first_dense_FFN_weights':3*H*d['intermediate_size'],'all_expert_FFN_weights':moe*(d['num_experts']+d['num_shared_experts'])*3*H*expert,'embedding_and_untied_lm_head':2*vocab*H,'router_weights':moe*H*d['num_experts']}
active={**parts,'all_expert_FFN_weights':moe*(d['num_experts_per_tok']+d['num_shared_experts'])*3*H*expert}
resources=[]
for length,batch,bytes_per,tp in itertools.product([256,8192,32768,262144],[1,2],[1,2,4],[1,2,4,8]):
 formula=2*batch*layers*length*hk*dim*bytes_per
 independently_summed=sum(batch*length*2*(hk//tp)*dim*bytes_per for _ in range(layers))*tp
 assert formula==independently_summed
 resources.append({'length':length,'batch':batch,'KV_bytes_per_element':bytes_per,'ideal_TP_shards':tp,'KV_bytes':formula,'ideal_KV_bytes_per_shard':formula//tp})
assert len(resources)==96
full=next(x for x in resources if x['length']==262144 and x['batch']==1 and x['KV_bytes_per_element']==2 and x['ideal_TP_shards']==1);assert full['KV_bytes']==80*1024**3
put('architecture-arithmetic-v1.json',{'passed':True,'scope':'Static shapes and conditional memory arithmetic, no tensor allocation or timing','four_configs_same_core_dimensions':True,'dimensions':{k:d[k] for k in dims},'Q_projection_width':hq*dim,'KV_projection_width':hk*dim,'wrong_hidden_div_heads':H//hq,'FFN_widths_distinct':True,'main_80_layer_large_weight_shapes':parts,'main_large_weight_count':sum(parts.values()),'active_large_weight_shape_convention':active,'active_large_weight_count':sum(active.values()),'not_exact_parameter_census':'Norms, router bias, MTP sharing/full implementation and actual checkpoint tensors not examined here; embedding/output counting convention explicit','MTP_additional_nominal_parameters':'3.8B','resources':resources,'resource_cases':len(resources),'full_length_BF16_KV_GiB':80,'ideal_TP8_KV_GiB':10,'includes_MTP_cache_workspace_activation':False,'nominal_main_BF16_weight_decimal_GB':590,'FP8_all_weights_one_byte_assumption_invalid':True,'sources':[rec(C/'hf'/n/'config.json') for n in configs]})
print({'passed':True,'base_rows':len(base),'base_strict_best':sum(x['strict_highest_in_this_row'] for x in base),'preview_rows':len(early),'formal_rows':len(rows),'resource_cases':len(resources),'main_large_weight_count':sum(parts.values()),'active_large_weight_count':sum(active.values()),'full_KV_GiB':80})
