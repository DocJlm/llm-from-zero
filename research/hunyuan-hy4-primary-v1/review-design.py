from pathlib import Path
import json,shutil,itertools,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;B=D/'before-final-review';B.mkdir(exist_ok=False)
paths=['research/hunyuan-hy4-primary-v1/experiment-design.md','research/hunyuan-hy4-primary-v1/final-draft-source-lock.json','research/hunyuan-hy4-primary-acceptance-v1.json','research/manifests/hunyuan-hy4-primary-v1.json','research/reading/hunyuan-hy4-primary-v1.md']
for name in paths:
 p=B/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/name,p)
p=D/'experiment-design.md';s=p.read_text(encoding='utf8')
pairs=[
 ('设索引蒸馏系数0与0.1为第二阶段对照，先完成主四组，不把全部因素一次混在一起。','主四组固定索引蒸馏系数0.1；第二阶段再单独比较0与0.1。lambda=0时索引器没有离散top-k的普通梯度，属于冻结随机选择特征的对照，不能写成同样训练过的检索器。'),
 ('每册4条包裹记录、4条箱记录、4条柜记录，共24条。','每册从P0至P5六个编号中独立均匀抽4个作为已定义包裹，另有4条箱记录、4条柜记录，共24条。'),
 ('规范世界身份由两册的两组排列和柜值组成，','规范世界身份由两册各自的已定义包裹集合、两组排列和柜值组成，'),
 ('查从未定义的P4并返回NA。','从该册本世界未定义的两个包裹编号中抽一个查询并返回NA。'),
 ('对未知P4，答案NA，','对题面没有定义的包裹编号，答案NA，')]
for old,new in pairs:assert s.count(old)==1,old;s=s.replace(old,new)
anchor='路径题的题面不预先给出中间箱柜。';assert s.count(anchor)==1
s=s.replace(anchor,'每个包裹编号在总体中都可已知或缺失；逐划分核各编号的已知/未知覆盖，题面不放MISSING/NA提示或独有任务标签。'+anchor)
p.write_text(s,encoding='utf8',newline='\n')
sets=list(itertools.combinations(range(6),4));counts={str(i):{'present':sum(i in x for x in sets),'absent':sum(i not in x for x in sets)} for i in range(6)};assert all(x=={'present':10,'absent':5} for x in counts.values())
record={'passed':True,'scope':'Design review, not generated Lab149 dataset or training','old_design_preserved':str((B/'research/hunyuan-hy4-primary-v1/experiment-design.md').relative_to(R)).replace('\\','/'),'removed_shortcut':'Previously P4 always absent; now four-of-six active names independently chosen per namespace/world, hidden membership inferred from actual records','possible_sets':15,'per_name_membership_in_all_possible_sets':counts,'actual_split_coverage_still_required_at_implementation':True,'primary_index_KL_weight':0.1,'secondary_ablation':0,'zero_weight_indexer_note':'Top-k does not pass ordinary gradients; no trainable relevance signal from answer loss in the specified design','no_implementation_or_quality_results':True,'changed_source_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
with (D/'design-review-v2.json').open('x',encoding='utf8',newline='\n') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
script=(D/'check-candidates.mjs').read_text(encoding='utf8').replace("candidate-check-v1.json","candidate-check-v2.json");(D/'check-candidates-v2.mjs').write_text(script,encoding='utf8',newline='\n')
print({'passed':True,'design_version':2,'possible_membership_sets':15,'all_names_can_be_present_or_absent':True})
